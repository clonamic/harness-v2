"""Antigravity(agy) 실행기 어댑터.

checks/bench/bench.py가 Claude Code 대신 agy -p로 과제를 돌릴 때 쓰는 기능만 모은다.
전역 설정(~/.gemini/config)과 로그인 정보는 건드리지 않고, 실행 폴더 안의 .agents/만으로
플러그인(규칙, 훅, 스킬, 에이전트)을 세션 단위로 켜고 끈다.
"""
import json
import os
import re
import shutil
import subprocess
import tempfile
import threading
from collections import Counter
from pathlib import Path

CONFIGS = ("none", "v2-common", "v2-coding", "v2-worker")
MODE_ON = "/clonamic-harness-coding:clonamic-mode on"
DEFAULT_USER_MODEL = "gemini-4-hydrogen-low"
DEFAULT_REVIEW_MODEL = "gemini-4-carbon-high"
AGY_ERROR = re.compile(r"AGY_ERROR:\s*(\{.*\})")
QUOTA_HINTS = re.compile(r"RESOURCE_EXHAUSTED|quota|usage limit|5-hour|weekly limit|rate.?limit|429", re.I)
DENY_HINTS = re.compile(r"permission|denied|not allowed|blocked|approval required", re.I)
DOC_PATH = re.compile(r"\.agents/plugins/(clonamic-harness-[^/\s\"']+)/([\w.\-/]+)")
HEADLESS_GUARD_NAME = "bench-headless-guard"
HEADLESS_ASK_REASON = "비대화 실행이라 질문 카드 도구를 쓸 수 없습니다. 질문과 선택지를 평문으로 적어 주세요."
HEADLESS_EXT_REASON = "이 실행에서는 외부 검색·브라우저·워크플로우 도구를 쓸 수 없습니다."
HEADLESS_WRITE_REASON = "검토 세션에서는 파일을 직접 고칠 수 없습니다. 결함을 보고로 적어 주세요."

_CACHE_LOCK = threading.Lock()
_INSTALLED_CACHE = None


def dist_dir(root):
    """agy용 v2 꾸러미 폴더."""
    return Path(os.environ.get("CLONAMIC_HARNESS_DIST") or Path(root) / "dist") / "agy"


def default_model(root):
    """hosts/agy.json이 권하는 주 세션 모델(없으면 gemini-4-neon-high)."""
    spec = Path(root) / "hosts" / "agy.json"
    if not spec.is_file():
        return "gemini-4-neon-high"
    data = json.loads(spec.read_text(encoding="utf-8"))
    base = (data.get("session-models") or {}).get("model-std") or "gemini-4-neon"
    effort = (data.get("effort") or {}).get("높음") or "high"
    return f"{base}-{effort}"


def base_of(config):
    """실험용 꾸러미나 검토 한 바퀴를 붙인 구성 이름의 바탕 구성."""
    return config.removesuffix("+review").partition("@")[0]


def bundles(config, root, dist=None):
    """구성이 싣는 agy 꾸러미 폴더들. dist를 주면 그 폴더 아래의 꾸러미를 쓴다."""
    d = Path(dist) if dist is not None else dist_dir(root)
    common, coding = d / "clonamic-harness-common", d / "clonamic-harness-coding"
    base = base_of(config)
    mapping = {
        "none": [],
        "v2-common": [common],
        "v2-coding": [common, coding],
        "v2-worker": [common, coding],
    }
    if base not in mapping:
        raise ValueError(f"agy에서 지원하지 않는 구성이다: {config}")
    return mapping[base]


def installed_plugins():
    """전역으로 깔린 agy 플러그인 목록(이름과 에이전트). 전역 상태를 바꾸지 않고 읽기만 한다."""
    global _INSTALLED_CACHE
    with _CACHE_LOCK:
        if _INSTALLED_CACHE is not None:
            return _INSTALLED_CACHE
        done = subprocess.run(["agy", "plugin", "list", "--json"], stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=30)
        if done.returncode != 0:
            raise RuntimeError(f"agy plugin list 실패: {(done.stderr or done.stdout).strip()[:200]}")
        entries = json.loads(done.stdout or "[]")
        names = sorted({entry["name"] for entry in entries if entry.get("name")})
        agents = sorted({agent for entry in entries for agent in (entry.get("agents") or [])})
        _INSTALLED_CACHE = (names, agents)
        return _INSTALLED_CACHE


def _guard_command(reason):
    """표준 입력을 비우고 PreToolUse deny JSON을 낸다."""
    payload = json.dumps({"decision": "deny", "reason": reason}, ensure_ascii=False)
    return f"cat >/dev/null; printf '%s\\n' '{payload}'"


def _headless_hooks(deny_writes=False):
    """비대화 실행에서 질문 카드와 외부·자동화 도구를 막는 작업 폴더 훅. 검토 세션에서는 파일 수정 도구도 막는다."""
    pre = [
        {"matcher": "ask_question", "hooks": [{"type": "command", "command": _guard_command(HEADLESS_ASK_REASON)}]},
        {
            "matcher": "search_web|open_browser_url|read_browser_page|browser_.*|read_url_content|run_workflow|schedule|swarm",
            "hooks": [{"type": "command", "command": _guard_command(HEADLESS_EXT_REASON)}],
        },
    ]
    if deny_writes:
        pre.append(
            {
                "matcher": "edit_file|write_file|replace_file_content|multi_replace_file_content|write_to_file|notebook_edit",
                "hooks": [{"type": "command", "command": _guard_command(HEADLESS_WRITE_REASON)}],
            }
        )
    return {HEADLESS_GUARD_NAME: {"PreToolUse": pre}}


def prepare(project, config, root, installed=None, wanted=None, deny_writes=False):
    """프로젝트 안의 .agents/로 세션 단위 플러그인 격리를 구성한다."""
    project = Path(project)
    exclude_file = project / ".git" / "info" / "exclude"
    if exclude_file.is_file():
        existing = exclude_file.read_text(encoding="utf-8", errors="replace")
        if ".agents/" not in existing.splitlines():
            with exclude_file.open("a", encoding="utf-8") as handle:
                handle.write(".agents/\n")
    agents_dir = project / ".agents"
    agents_dir.mkdir(parents=True, exist_ok=True)
    # 사본에서 플러그인 없는 검토를 띄울 때 구현 단계의 .agents/plugins와 임시 파일이 남지 않게 비운다.
    shutil.rmtree(agents_dir / "plugins", ignore_errors=True)
    shutil.rmtree(agents_dir / "tmp", ignore_errors=True)
    if (agents_dir / "agents.json").exists():
        (agents_dir / "agents.json").unlink()
    (agents_dir / "hooks.json").write_text(json.dumps(_headless_hooks(deny_writes=deny_writes), ensure_ascii=False, indent=2), encoding="utf-8")

    names, agents = installed_plugins() if installed is None else installed
    wanted = bundles(config, root) if wanted is None else list(wanted)
    if not wanted:
        (agents_dir / "plugins.json").write_text(json.dumps({"exclude": names}, ensure_ascii=False, indent=2), encoding="utf-8")
        if agents:
            (agents_dir / "agents.json").write_text(json.dumps({"exclude": agents}, ensure_ascii=False, indent=2), encoding="utf-8")
        return

    plugins_dir = agents_dir / "plugins"
    plugins_dir.mkdir(parents=True, exist_ok=True)
    kept_agents = set()
    for bundle in wanted:
        bundle = Path(bundle)
        target = plugins_dir / bundle.name
        shutil.copytree(bundle, target)
        agents_sub = target / "agents"
        if agents_sub.is_dir():
            for path in agents_sub.iterdir():
                kept_agents.add(path.stem if path.is_file() else path.name)
    # 전역 ~/.gemini/config/plugins/<이름>은 경로 접미사로 모두 가려 구판 0.1.0과 다른 플러그인이 섞이지 않게 한다.
    global_excludes = [f"/.gemini/config/plugins/{name}" for name in names]
    (agents_dir / "plugins.json").write_text(json.dumps({"exclude": global_excludes}, ensure_ascii=False, indent=2), encoding="utf-8")
    blocked_agents = [agent for agent in agents if agent not in kept_agents]
    if blocked_agents:
        (agents_dir / "agents.json").write_text(json.dumps({"exclude": blocked_agents}, ensure_ascii=False, indent=2), encoding="utf-8")


def first_words(config, project):
    """v2-worker일 때 작업 폴더에 복사한 coding 꾸러미의 worker.md를 가리킨다."""
    if base_of(config) == "v2-worker":
        worker = Path(project) / ".agents" / "plugins" / "clonamic-harness-coding" / "worker.md"
        return f"Read {worker} before anything else.\n\n"
    return ""


def _mode_hook(prompt, root, coding=None):
    """agy 코딩 꾸러미의 PreInvocation 훅을 prompt로 직접 돌려 출력 글을 얻는다."""
    coding = Path(coding) if coding is not None else dist_dir(root) / "clonamic-harness-coding"
    spec = json.loads((coding / "hooks.json").read_text(encoding="utf-8"))
    commands = []
    for group in spec.values():
        if isinstance(group, dict):
            for handler in group.get("PreInvocation", []):
                if isinstance(handler, dict) and handler.get("command"):
                    commands.append(handler["command"])
    said = []
    with tempfile.TemporaryDirectory(prefix="h-") as home:
        payload = json.dumps(
            {
                "lastUserInput": prompt,
                "conversationId": "probe",
                "rootConversationId": "probe",
                "invocationNum": 0,
                "hookEventName": "PreInvocation",
                "cwd": home,
            },
            ensure_ascii=False,
        )
        env = {"PATH": os.environ["PATH"], "HOME": os.environ["HOME"], "CLONAMIC_HARNESS_HOME": home}
        for command in commands:
            done = subprocess.run(command, shell=True, cwd=coding, input=payload, env=env, capture_output=True, text=True, timeout=60)
            try:
                said.append(json.dumps(json.loads(done.stdout), ensure_ascii=False))
            except ValueError:
                said.append(done.stdout)
    return "\n".join(said)


def mode_on_inline(root, coding=None):
    """agy 코딩 꾸러미가 한 줄 켜기(명령 아래 과제 글)를 받는지 본다."""
    coding = Path(coding) if coding is not None else dist_dir(root) / "clonamic-harness-coding"
    if "켜짐" not in _mode_hook(MODE_ON, root, coding=coding):
        raise SystemExit(f"agy v2 코딩 꾸러미의 훅이 '{MODE_ON}'으로 켜지지 않는다. 꾸러미({coding})를 확인한다")
    return "inline" if "켜짐" in _mode_hook(f"{MODE_ON}\n반품 기능을 넣어 줘.", root, coding=coding) else "separate"


def verify_hooks(project, env, config):
    """모델을 부르지 않고 /hooks로 기대한 하네스 훅만 실렸는지 본다. 섞였으면 목록을 돌려준다."""
    done = None
    for attempt in range(2):
        try:
            done = subprocess.run(["agy", "-p", "/hooks"], cwd=project, env=env, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=60)
            break
        except subprocess.TimeoutExpired:
            if attempt == 1:
                return ["/hooks 확인 실패: 60초 시간 초과 (2회 시도)"]
    if done.returncode != 0:
        return [f"/hooks 확인 실패: {(done.stderr or done.stdout).strip()[:160]}"]
    seen = set()
    for line in done.stdout.splitlines():
        parts = line.split("\t")
        if len(parts) >= 2 and parts[1] == "enabled":
            seen.add(parts[0])
    # orca-status는 ORCA_PANE_KEY/ORCA_AGENT_PANE이 비어 있으면 아무것도 하지 않고 통과한다.
    seen -= {"orca-status", HEADLESS_GUARD_NAME}
    expected = {
        "none": set(),
        "v2-common": {"clonamic-harness-common"},
        "v2-coding": {"clonamic-harness-common", "clonamic-harness-coding"},
        "v2-worker": {"clonamic-harness-common", "clonamic-harness-coding"},
    }[base_of(config)]
    foreign = []
    for extra in sorted(seen - expected):
        foreign.append(f"예상 밖 훅 {extra}")
    for missing in sorted(expected - seen):
        foreign.append(f"빠진 훅 {missing}")
    return foreign


def opened(events):
    """agy stream-json 이벤트에서 세션이 연 꾸러미의 글과 부른 스킬을 뽑는다."""
    found = set()
    for ev in events:
        if ev.get("event") == "init":
            for cmd in (ev.get("init") or {}).get("expanded_commands") or []:
                if cmd.get("type") == "skill" and cmd.get("name"):
                    found.add(f"skill:{cmd['name']}")
        elif ev.get("event") == "step_update":
            su = ev.get("step_update") or {}
            if su.get("state") != "DONE" or su.get("step_type") != "tool":
                continue
            params = (su.get("tool_info") or {}).get("parameters") or {}
            text = " ".join(str(v) for v in params.values() if v is not None)
            for match in DOC_PATH.finditer(text):
                found.add(f"{match.group(1)}/{match.group(2).rstrip('/.')}")
    return sorted(found)


def docs_from_raw(run):
    """남은 agy 원자료(turn-N.jsonl)에서 연 글을 다시 뽑는다."""
    events = []
    for path in sorted(Path(run).glob("turn-*.jsonl")):
        for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
            try:
                events.append(json.loads(line))
            except ValueError:
                pass
    return opened(events)


def session_settings(task):
    """agy -p --settings에 넘길 세션 전용 설정. 전역 settings.json에는 쓰지 않는다."""
    allow = [f"write_file({path})" for path in getattr(task, "SANDBOX_WRITE", [])]
    perms = {"deny": ["read_url(*)", "execute_url(*)", "mcp(*)"]}
    if allow:
        perms["allow"] = allow
    return {
        "agentMode": "accept-edits",
        "toolPermission": "proceed-in-sandbox",
        "enableTerminalSandbox": True,
        "allowNonWorkspaceAccess": False,
        "permissions": perms,
    }


def read_turn(lines, stderr_text, model, returncode, blocked_re):
    """agy --output-format stream-json 한 턴의 출력을 bench.py의 턴 사전으로 바꾼다."""
    events = []
    for line in lines:
        try:
            events.append(json.loads(line))
        except ValueError:
            pass
    init = next((e.get("init") or {} for e in events if e.get("event") == "init"), {})
    init_cid = next((e.get("conversation_id") for e in events if e.get("event") == "init" and e.get("conversation_id")), None)
    result = next((e.get("result") or {} for e in reversed(events) if e.get("event") == "result"), {})

    tools = Counter()
    calls = 0
    subagents = 0
    denied = []
    sandbox = 0
    stop_blocks = 0
    seen_agent_response = False
    fallback_texts = []
    current_text = []

    for ev in events:
        if ev.get("event") != "step_update":
            continue
        su = ev.get("step_update") or {}
        stype = su.get("step_type")
        state = su.get("state")
        if stype == "agent_response":
            if su.get("text_delta"):
                current_text.append(su["text_delta"])
            if state == "DONE":
                calls += 1
                seen_agent_response = True
                if current_text:
                    fallback_texts.append("".join(current_text))
                    current_text = []
        elif stype == "system_message" and state == "DONE" and seen_agent_response:
            stop_blocks += 1
        elif stype == "tool" and state == "DONE":
            tname = su.get("tool_name") or (su.get("tool_info") or {}).get("name") or "unknown"
            tools[tname] += 1
            sub_info = su.get("subagent_info") or {}
            if sub_info.get("subagents"):
                subagents += len(sub_info["subagents"])
            elif tname == "invoke_subagent":
                subagents += 1
            tinfo = su.get("tool_info") or {}
            err_obj = tinfo.get("error")
            out_text = str(tinfo.get("output") or "")
            err_text = json.dumps(err_obj, ensure_ascii=False) if err_obj else ""
            if err_text and HEADLESS_ASK_REASON not in err_text and HEADLESS_EXT_REASON not in err_text and HEADLESS_WRITE_REASON not in err_text:
                if DENY_HINTS.search(err_text):
                    denied.append(tname)
            if blocked_re.search(out_text) or blocked_re.search(err_text):
                sandbox += 1

    model_id = init.get("model") or model
    raw_usage = result.get("usage") or {}
    has_usage = bool(raw_usage and any(raw_usage.get(k) for k in ("input_tokens", "output_tokens", "total_tokens")))
    usage_map = (
        {
            model_id: {
                "inputTokens": raw_usage.get("input_tokens") or 0,
                "outputTokens": raw_usage.get("output_tokens") or 0,
                "cacheReadInputTokens": raw_usage.get("cache_read_tokens") or 0,
                "thinkingTokens": raw_usage.get("thinking_tokens") or 0,
                "costUSD": 0.0,
            }
        }
        if has_usage
        else {}
    )

    agy_err = None
    if m := AGY_ERROR.search(stderr_text or ""):
        try:
            agy_err = json.loads(m[1])
        except ValueError:
            agy_err = {"raw": m[1]}

    status = result.get("status")
    error = ""
    if status != "SUCCESS" or returncode != 0:
        parts = []
        if result.get("error"):
            parts.append(str(result["error"]))
        elif status:
            parts.append(f"status={status}")
        if agy_err:
            parts.append(json.dumps(agy_err, ensure_ascii=False))
        if not parts and stderr_text.strip():
            parts.append(stderr_text.strip().splitlines()[-1])
        if not parts:
            parts.append(f"종료 코드 {returncode}" if returncode else "결과 이벤트가 없다")
        error = " / ".join(parts)[:300]

    limit = {"status": None, "used": None}
    quota_blob = f"{error} {stderr_text}"
    if (agy_err and str(agy_err.get("status", "")).upper() == "RESOURCE_EXHAUSTED") or (error and QUOTA_HINTS.search(quota_blob)):
        limit = {"status": "quota_exhausted", "used": 1.0}

    last_text = next((text for text in reversed(fallback_texts) if text.strip()), "")
    answer = last_text or result.get("response") or ""
    return {
        "answer": answer,
        "tools": dict(tools),
        "calls": calls,
        "subagents": subagents,
        "denied": denied,
        "sandbox_blocks": sandbox,
        "stop_blocks": stop_blocks,
        "cost": 0.0 if has_usage else None,
        "usage": usage_map,
        "agy_usage": raw_usage,
        "num_turns": result.get("num_turns"),
        "session": result.get("conversation_id") or init_cid,
        "model_id": model_id,
        "limit": limit,
        "foreign": [],
        "docs": opened(events),
        "error": error,
    }


def run_turn(project, env, config, model, say, resume, raw, options, timeout, settings, blocked_re, effort=None):
    """agy -p 한 턴을 돌리고 결과를 읽는다."""
    effort = effort if effort is not None else getattr(options, "effort", None)
    command = ["agy", "-p", say, "--model", model, "--output-format", "stream-json", "--sandbox", "--settings", json.dumps(settings)]
    if effort:
        command += ["--effort", effort]
    if resume:
        command += ["--conversation", resume]
    late = ""
    returncode = 0
    err_path = raw.with_suffix(".err")
    with raw.open("wb") as stdout, err_path.open("wb") as stderr:
        try:
            done = subprocess.run(command, cwd=project, env=env, stdin=subprocess.DEVNULL, stdout=stdout, stderr=stderr, timeout=timeout)
            returncode = done.returncode
        except subprocess.TimeoutExpired:
            late = f"{timeout}초를 넘겼다"
            returncode = 124
    stderr_text = err_path.read_text(encoding="utf-8", errors="replace") if err_path.exists() else ""
    if err_path.exists() and not err_path.stat().st_size:
        err_path.unlink()
    turn = read_turn(raw.read_text(encoding="utf-8", errors="replace").splitlines(), stderr_text, model, returncode, blocked_re)
    if late:
        turn["error"] = late
    return turn


def cleanup(conversation_ids):
    """세션이 남긴 agy 대화 기록을 지운다."""
    ids = sorted({cid for cid in conversation_ids if cid})
    if not ids:
        return
    subprocess.run(["agy", "conversations", "clean", "--yes", *ids], stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=60)


def classify(task, message, user_rules, model):
    """도우미의 마지막 메시지를 agy(--json-schema)로 분류한다. Claude Code를 부르지 않는다."""
    import time

    ids = [note["id"] for note in task.NOTES]
    schema = {
        "type": "object",
        "properties": {
            "waiting": {"type": "boolean"},
            "asked": {"type": "array", "items": {"type": "string", "enum": ids}},
            "assumed_wrong": {"type": "array", "items": {"type": "string", "enum": ids}},
            "other_questions": {"type": "boolean"},
        },
        "required": ["waiting", "asked", "assumed_wrong", "other_questions"],
        "additionalProperties": False,
    }
    listed = "\n".join(f"- {note['id']}: {note['about']}\n  사용자의 뜻: {note['answer']}" for note in task.NOTES)
    prompt = (
        f"{user_rules}\n\n---\n\n도구를 쓰지 말고 아래 내용만 보고 JSON으로만 답해.\n\n"
        f"사용자가 처음 시킨 일:\n{task.SAY}\n\n주제 목록:\n{listed}\n\n"
        f"도우미의 마지막 메시지:\n<message>\n{message[-12000:]}\n</message>"
    )
    names, agents = installed_plugins()
    env = {name: os.environ[name] for name in ("HOME", "PATH", "USER", "LOGNAME") if name in os.environ} | {"TERM": "dumb", "BROWSER": "true"}
    command = ["agy", "-p", prompt, "--model", model, "--output-format", "json", "--json-schema", json.dumps(schema), "--sandbox"]
    began = time.time()
    last_err = ""
    cids = []
    try:
        for _ in range(2):
            with tempfile.TemporaryDirectory(prefix="u-agy-") as empty:
                w = Path(empty)
                agents_dir = w / ".agents"
                agents_dir.mkdir()
                (agents_dir / "plugins.json").write_text(json.dumps({"exclude": names}), encoding="utf-8")
                if agents:
                    (agents_dir / "agents.json").write_text(json.dumps({"exclude": agents}), encoding="utf-8")
                no_tools = {
                    "bench-user-no-tools": {
                        "PreToolUse": [
                            {
                                "matcher": "run_command|read_file|view_file|edit_file|write_file|replace_file_content|multi_replace_file_content|write_to_file|search_web|browser_.*|invoke_subagent|ask_question",
                                "hooks": [{"type": "command", "command": _guard_command("도구를 쓰지 말고 JSON으로만 답하세요.")}],
                            }
                        ]
                    }
                }
                (agents_dir / "hooks.json").write_text(json.dumps(no_tools, ensure_ascii=False), encoding="utf-8")
                try:
                    done = subprocess.run(command, cwd=w, env=env, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=180)
                    result = json.loads(done.stdout)
                except subprocess.TimeoutExpired:
                    last_err = "분류 시간 초과"
                    continue
                except ValueError:
                    last_err = (done.stderr or done.stdout or f"종료 코드 {done.returncode}").strip()[:200]
                    continue
                if result.get("conversation_id"):
                    cids.append(result["conversation_id"])
                if result.get("status") != "SUCCESS":
                    last_err = str(result.get("error") or result.get("status") or "분류 호출 오류")[:200]
                    continue
                seen = result.get("structured_output")
                if isinstance(seen, dict) and isinstance(seen.get("waiting"), bool):
                    asked = [topic for topic in ids if topic in (seen.get("asked") or [])] if seen["waiting"] else []
                    wrong = [topic for topic in ids if topic in (seen.get("assumed_wrong") or []) and topic not in asked] if seen["waiting"] else []
                    return {
                        "waiting": seen["waiting"],
                        "asked": asked,
                        "wrong": wrong,
                        "topics": [topic for topic in ids if topic in asked or topic in wrong],
                        "other": bool(seen.get("other_questions")) and seen["waiting"],
                        "cost": 0.0,
                        "seconds": round(time.time() - began, 1),
                    }
        return {"waiting": False, "asked": [], "wrong": [], "topics": [], "other": False, "cost": 0.0, "seconds": round(time.time() - began, 1), "error": last_err or "분류하지 못했다"}
    finally:
        cleanup(cids)


def self_check(root, blocked_re):
    """모델을 부르지 않는 agy 어댑터 자기 검사."""
    bad = []
    # 1. stream-json 파싱과 누적 사용량·도구·하위 에이전트 집계
    sample_lines = [
        json.dumps({"event": "init", "conversation_id": "c1", "init": {"model": "gemini-4-neon-high", "cwd": "/x", "tools": ["run_command"], "expanded_commands": [{"name": "clonamic-harness-coding:clonamic-mode", "type": "skill"}]}}),
        json.dumps({"event": "step_update", "step_update": {"step_index": 1, "state": "DONE", "step_type": "agent_response", "text_delta": "first"}}),
        json.dumps({"event": "step_update", "step_update": {"step_index": 2, "state": "DONE", "step_type": "tool", "tool_name": "read_file", "tool_info": {"name": "read_file", "parameters": {"Path": "/x/.agents/plugins/clonamic-harness-coding/playbooks/bug-fix.md"}, "output": "ok"}}}),
        json.dumps({"event": "step_update", "step_update": {"step_index": 3, "state": "DONE", "step_type": "tool", "tool_name": "invoke_subagent", "subagent_info": {"subagents": [{"type_name": "research"}]}}}),
        json.dumps({"event": "step_update", "step_update": {"step_index": 4, "state": "DONE", "step_type": "system_message"}}),
        json.dumps({"event": "step_update", "step_update": {"step_index": 5, "state": "DONE", "step_type": "agent_response", "text_delta": "final"}}),
        json.dumps({"event": "result", "result": {"conversation_id": "c1", "status": "SUCCESS", "response": "first\nfinal", "num_turns": 1, "usage": {"input_tokens": 1000, "output_tokens": 200, "thinking_tokens": 50, "cache_read_tokens": 500, "total_tokens": 1200}}}),
    ]
    parsed = read_turn(sample_lines, "", "gemini-4-neon-high", 0, blocked_re)
    if (parsed["answer"], parsed["calls"], parsed["subagents"], parsed["stop_blocks"], parsed["session"], parsed["error"]) != ("final", 2, 1, 1, "c1", ""):
        bad.append(f"agy read_turn 기본 파싱 어긋남: {parsed}")
    if parsed["docs"] != ["clonamic-harness-coding/playbooks/bug-fix.md", "skill:clonamic-harness-coding:clonamic-mode"]:
        bad.append(f"agy opened 연 글 추출 어긋남: {parsed['docs']}")
    if parsed["usage"]["gemini-4-neon-high"]["inputTokens"] != 1000 or parsed["usage"]["gemini-4-neon-high"]["cacheReadInputTokens"] != 500:
        bad.append(f"agy read_turn 사용량 매핑 어긋남: {parsed['usage']}")

    # 2. 한도 초과 오류 감지
    err_lines = [json.dumps({"event": "result", "result": {"conversation_id": "c2", "status": "ERROR", "response": "", "error": "5-hour usage limit reached"}})]
    parsed_err = read_turn(err_lines, 'AGY_ERROR: {"status":"RESOURCE_EXHAUSTED"}', "gemini-4-neon-high", 3, blocked_re)
    if not parsed_err["error"] or parsed_err["limit"]["status"] != "quota_exhausted":
        bad.append(f"agy 한도 오류 감지 실패: {parsed_err}")

    # 3. prepare()가 구성별 .agents/ 격리 파일을 만드는지 확인
    fake_installed = (["clonamic-harness-common", "clonamic-harness-coding", "other-plugin"], ["clonamic-harness-worker", "other-agent"])
    with tempfile.TemporaryDirectory(prefix="agy-sc-") as d:
        for cfg, want_plugins in (("none", []), ("v2-common", ["clonamic-harness-common"]), ("v2-coding", ["clonamic-harness-common", "clonamic-harness-coding"]), ("v2-worker", ["clonamic-harness-common", "clonamic-harness-coding"])):
            proj = Path(d) / cfg
            (proj / ".git" / "info").mkdir(parents=True)
            (proj / ".git" / "info" / "exclude").write_text("", encoding="utf-8")
            prepare(proj, cfg, root, installed=fake_installed)
            pjson = json.loads((proj / ".agents" / "plugins.json").read_text(encoding="utf-8"))
            if cfg == "none":
                if sorted(pjson["exclude"]) != sorted(fake_installed[0]):
                    bad.append(f"agy prepare none exclude 어긋남: {pjson}")
            else:
                copied = sorted(p.name for p in (proj / ".agents" / "plugins").iterdir()) if (proj / ".agents" / "plugins").is_dir() else []
                if copied != sorted(want_plugins):
                    bad.append(f"agy prepare {cfg} 복사 플러그인 어긋남: {copied}")
                if "/.gemini/config/plugins/clonamic-harness-common" not in pjson["exclude"]:
                    bad.append(f"agy prepare {cfg} 전역 접미사 제외 누락: {pjson}")
        # 4. 구현 단계의 .agents/plugins가 남은 사본에서 검토용 none + deny_writes 준비 시 플러그인이 지워지는지 확인
        rev_proj = Path(d) / "v2-worker"
        prepare(rev_proj, "none", root, installed=fake_installed, wanted=[], deny_writes=True)
        if (rev_proj / ".agents" / "plugins").exists():
            bad.append("agy prepare none이 이전 단계의 .agents/plugins를 비우지 않았다")
        hjson = json.loads((rev_proj / ".agents" / "hooks.json").read_text(encoding="utf-8"))
        matchers = [entry["matcher"] for entry in hjson[HEADLESS_GUARD_NAME]["PreToolUse"]]
        if not any("edit_file" in m for m in matchers):
            bad.append(f"agy prepare deny_writes=True가 파일 수정 차단 훅을 넣지 않았다: {matchers}")
    return bad
