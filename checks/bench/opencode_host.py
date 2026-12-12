"""OpenCode 실행기 어댑터.

checks/bench/bench.py가 Claude Code 대신 opencode run --standalone으로 과제를 돌릴 때 쓰는 기능만 모은다.
전역 설정(~/.config/opencode)과 배경 서비스는 건드리지 않고, 실행마다 새 OPENCODE_CONFIG_DIR과
OPENCODE_DISABLE_CLAUDE_CODE=1, 임시 CLONAMIC_HARNESS_HOME을 써서 구성과 상태를 격리한다.
"""
import json
import os
import re
import shutil
import subprocess
import tempfile
import time
from collections import Counter
from pathlib import Path

CONFIGS = ("none", "v2-common", "v2-coding", "v2-worker")
MODE_ON = "clonamic-mode on"
DEFAULT_MODEL = "google-ai-plan/gemini-4-neon#high"
DEFAULT_USER_MODEL = "google-ai-plan/gemini-4-hydrogen#low"
DEFAULT_REVIEW_MODEL = "google-ai-plan/gemini-4-carbon#high"
DEFAULT_JOBS_MAX = 3
QUOTA_TYPES = frozenset({"provider.rate-limit", "provider.quota", "rate_limit", "quota_exceeded"})
QUOTA_HINTS = re.compile(
    r"RESOURCE_EXHAUSTED|quota|usage limit|5-hour|weekly limit|rate.?limit|too many requests|exhausted|capacity|429",
    re.I,
)
DENY_HINTS = re.compile(r"permission|denied|not allowed|blocked|policy|approval required", re.I)
DOC_PATH = re.compile(r"/plugins/(clonamic-harness-[^/\s\"']+)/([\w.\-/]+)")
FORBIDDEN_CONTEXT_HINTS = re.compile(
    r"(?:^|/)\.claude(?:/|$)|(?:^|/)\.config/opencode(?:/|$)|(?:^|/)\.agents(?:/|$)|claude_add\.md",
    re.I,
)
ALLOWED_CORE_PREFIXES = ("core/", "plugin/")
ALWAYS_ON_SOURCE = "api/clonamic-always-on"
ALWAYS_ON_NAME = "clonamic-always-on"
JSON_FENCE = re.compile(r"```(?:json)?\s*(\{.*?\})\s*```", re.S | re.I)


def dist_dir(root):
    """OpenCode용 v2 꾸러미 폴더."""
    return Path(os.environ.get("CLONAMIC_HARNESS_DIST") or Path(root) / "dist") / "opencode"


def default_model(root):
    """hosts/opencode.json이 권하는 주 세션 모델(없으면 google-ai-plan/gemini-4-neon#high)."""
    spec = Path(root) / "hosts" / "opencode.json"
    if not spec.is_file():
        return DEFAULT_MODEL
    data = json.loads(spec.read_text(encoding="utf-8"))
    base = (data.get("models") or {}).get("model-std") or "google-ai-plan/gemini-4-neon"
    effort = (data.get("effort") or {}).get("높음") or "high"
    return f"{base}#{effort}"


def provider_of(model):
    """provider/model#variant 형식에서 공급자 이름만 뽑는다."""
    if not model or "/" not in model:
        return None
    return model.split("/", 1)[0] or None


def resolve_model(model, effort=None):
    """모델 이름에 추론 강도(#variant)를 맞춘다. effort가 없으면 모델 문자열 그대로다."""
    if not effort:
        return model
    base = model.split("#", 1)[0]
    return f"{base}#{effort}"


def base_of(config):
    """실험용 꾸러미나 검토 한 바퀴를 붙인 구성 이름의 바탕 구성."""
    return config.removesuffix("+review").partition("@")[0]


def expected_plugins(config):
    """구성마다 격리 설정 폴더의 plugins/에 들어가야 하는 플러그인 이름 집합."""
    base = base_of(config)
    mapping = {
        "none": set(),
        "v2-common": {"clonamic-harness-common"},
        "v2-coding": {"clonamic-harness-common", "clonamic-harness-coding"},
        "v2-worker": {"clonamic-harness-common", "clonamic-harness-coding"},
    }
    if base not in mapping:
        raise ValueError(f"opencode에서 지원하지 않는 구성이다: {config}")
    return set(mapping[base])


def bundles(config, root, dist=None):
    """구성이 싣는 OpenCode 꾸러미 폴더들. dist를 주면 그 폴더 아래의 꾸러미를 쓴다."""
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
        raise ValueError(f"opencode에서 지원하지 않는 구성이다: {config}")
    return mapping[base]


def session_config(has_plugins=False, deny_writes=False, provider=None, no_tools=False):
    """격리 설정 폴더에 쓸 opencode.json 내용. 질문 카드·외부 도구·MCP·전역 스킬을 막는다."""
    if no_tools:
        permissions = [{"action": "*", "resource": "*", "effect": "deny"}]
        policies = [
            {"action": "mcp.use", "resource": "*", "effect": "deny"},
            {"action": "websearch.use", "resource": "*", "effect": "deny"},
            {"action": "skill.use", "resource": "*", "effect": "deny"},
            {"action": "tool.use", "resource": "*", "effect": "deny"},
        ]
    else:
        permissions = [
            {"action": "question", "resource": "*", "effect": "deny"},
            {"action": "websearch", "resource": "*", "effect": "deny"},
            {"action": "webfetch", "resource": "*", "effect": "deny"},
            {"action": "browser", "resource": "*", "effect": "deny"},
            {"action": "automation", "resource": "*", "effect": "deny"},
            {"action": "generate_image", "resource": "*", "effect": "deny"},
            {"action": "generate_video", "resource": "*", "effect": "deny"},
        ]
        policies = [
            {"action": "mcp.use", "resource": "*", "effect": "deny"},
            {"action": "websearch.use", "resource": "*", "effect": "deny"},
            {"action": "skill.use", "resource": "*", "effect": "deny"},
            {"action": "tool.use", "resource": "question:*", "effect": "deny"},
            {"action": "tool.use", "resource": "webfetch:*", "effect": "deny"},
            {"action": "tool.use", "resource": "websearch:*", "effect": "deny"},
            {"action": "tool.use", "resource": "browser:*", "effect": "deny"},
            {"action": "tool.use", "resource": "automation:*", "effect": "deny"},
        ]
        if has_plugins:
            policies.append({"action": "skill.use", "resource": "clonamic-*", "effect": "allow"})
        if deny_writes:
            permissions.append({"action": "edit", "resource": "*", "effect": "deny"})
            policies.append({"action": "tool.use", "resource": "edit:*", "effect": "deny"})
    if provider:
        policies.append({"action": "provider.use", "resource": "*", "effect": "deny"})
        policies.append({"action": "provider.use", "resource": provider, "effect": "allow"})
    return {
        "update": "disable",
        "permissions": permissions,
        "policies": policies,
    }


def prepare(config_dir, config, root, wanted=None, deny_writes=False, provider=None):
    """실행마다 따로 두는 OPENCODE_CONFIG_DIR을 꾸리고 opencode.json과 꾸러미를 넣는다."""
    cfg = Path(config_dir)
    cfg.mkdir(parents=True, exist_ok=True)
    cfg = cfg.resolve()
    plugins_dir = cfg / "plugins"
    shutil.rmtree(plugins_dir, ignore_errors=True)
    wanted = bundles(config, root) if wanted is None else [Path(p) for p in wanted]
    if wanted:
        plugins_dir.mkdir(parents=True, exist_ok=True)
        for bundle in wanted:
            shutil.copytree(bundle, plugins_dir / bundle.name)
    oc_cfg = session_config(has_plugins=bool(wanted), deny_writes=deny_writes, provider=provider)
    (cfg / "opencode.json").write_text(json.dumps(oc_cfg, ensure_ascii=False, indent=2), encoding="utf-8")
    return cfg


def first_words(config, task, config_dir, worker_text=None):
    """v2-worker일 때 격리 설정 폴더에 복사한 coding 꾸러미의 worker.md와 플레이북을 가리킨다."""
    if base_of(config) == "v2-worker":
        coding = Path(config_dir).resolve() / "plugins" / "clonamic-harness-coding"
        text = getattr(task, "WORKER_TEXT", None) or (worker_text or {}).get(task.NAME)
        return f"Read {coding}/worker.md{f' and {coding}/{text}' if text else ''} before anything else.\n\n"
    return ""


def _mode_hook(prompt, root, coding=None):
    """OpenCode 코딩 꾸러미의 Prompt 훅(hooks.json)을 prompt로 직접 돌려 출력 글을 얻는다."""
    coding = Path(coding) if coding is not None else dist_dir(root) / "clonamic-harness-coding"
    spec = json.loads((coding / "hooks" / "hooks.json").read_text(encoding="utf-8"))
    commands = [
        handler["command"]
        for group in (spec.get("hooks") or {}).get("Prompt", [])
        for handler in (group.get("hooks") or [])
        if isinstance(handler, dict) and handler.get("command")
    ]
    said = []
    with tempfile.TemporaryDirectory(prefix="h-oc-") as home:
        payload = json.dumps({"session_id": "probe", "prompt": prompt}, ensure_ascii=False)
        env = {"PATH": os.environ["PATH"], "HOME": os.environ["HOME"], "CLONAMIC_HARNESS_HOME": home}
        for command in commands:
            done = subprocess.run(command, shell=True, cwd=coding, input=payload, env=env, capture_output=True, text=True, timeout=60)
            try:
                said.append(json.dumps(json.loads(done.stdout), ensure_ascii=False))
            except ValueError:
                said.append(done.stdout)
    return "\n".join(said)


def mode_on_inline(root, coding=None):
    """OpenCode 코딩 꾸러미가 한 줄 켜기(clonamic-mode on 아래 과제 글)를 받는지 본다."""
    coding = Path(coding) if coding is not None else dist_dir(root) / "clonamic-harness-coding"
    if "켜짐" not in _mode_hook(MODE_ON, root, coding=coding):
        raise SystemExit(f"opencode v2 코딩 꾸러미의 훅이 '{MODE_ON}'으로 켜지지 않는다. 꾸러미({coding})를 확인한다")
    return "inline" if "켜짐" in _mode_hook(f"{MODE_ON}\n반품 기능을 넣어 줘.", root, coding=coding) else "separate"


def _inside(path_text, root_dir):
    try:
        Path(path_text).resolve().relative_to(Path(root_dir).resolve())
        return True
    except (ValueError, OSError):
        return False


def check_config_sources(sources, config_dir, config):
    """/api/config 결과와 격리 설정 폴더의 plugins/가 구성과 정확히 맞는지 본다."""
    foreign = []
    cfg_root = Path(config_dir).resolve()
    if not isinstance(sources, list) or not sources:
        foreign.append("/api/config 응답이 비어 있다")
    else:
        for entry in sources:
            if not isinstance(entry, dict):
                foreign.append(f"/api/config 항목 형식이 어긋남: {entry!r}")
                continue
            path = entry.get("path")
            if not path or not _inside(path, cfg_root):
                foreign.append(f"예상 밖 설정 경로: {path}")
    plugins_dir = cfg_root / "plugins"
    seen = {p.name for p in plugins_dir.iterdir() if p.is_dir()} if plugins_dir.is_dir() else set()
    want = expected_plugins(config)
    for extra in sorted(seen - want):
        foreign.append(f"예상 밖 플러그인: {extra}")
    for missing in sorted(want - seen):
        foreign.append(f"빠진 플러그인: {missing}")
    return foreign


def verify_config(project, env, config, config_dir):
    """모델을 부르기 전에 /api/config로 격리 설정이 어긋나지 않았는지 확인한다."""
    done = subprocess.run(
        ["opencode", "api", "--standalone", "get", "/api/config"],
        cwd=project,
        env=env,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        timeout=45,
    )
    if done.returncode != 0:
        return [f"/api/config 확인 실패: {(done.stderr or done.stdout).strip()[:160]}"]
    try:
        sources = json.loads(done.stdout)
    except ValueError:
        return [f"/api/config JSON 파싱 실패: {done.stdout.strip()[:160]}"]
    return check_config_sources(sources, config_dir, config)


def check_context_parts(parts, config, project=None, session_id=None, harness_home=None, require_mode_state=True):
    """/api/experimental/session/<id>/context/raw의 parts가 구성과 맞는지 검증한다."""
    foreign = []
    base = base_of(config)
    if not isinstance(parts, list) or not parts:
        return ["context/raw parts가 비어 있다"]
    seen_always_on = False
    for part in parts:
        if not isinstance(part, dict):
            continue
        if part.get("slot") != "system" and part.get("role") != "system":
            continue
        ref = part.get("ref") if isinstance(part.get("ref"), dict) else {}
        source = str(ref.get("source") or "")
        name = str(ref.get("name") or "")
        title = str(part.get("title") or "")
        wire = str(part.get("wire") or "")
        blob = f"{source} {name} {title} {wire}"
        if FORBIDDEN_CONTEXT_HINTS.search(blob):
            foreign.append(f"금지된 전역 지침 혼입: {wire or title or source}")
            continue
        is_always_on = source == ALWAYS_ON_SOURCE or name == ALWAYS_ON_NAME or title == ALWAYS_ON_NAME
        if base == "none":
            if is_always_on or "clonamic" in blob.lower():
                foreign.append(f"none 구성에 하네스 문맥 혼입: {wire or title or source}")
            elif source == "core/skill-guidance":
                foreign.append("none 구성에 스킬 안내(core/skill-guidance)가 남았다")
            elif source and not source.startswith(ALLOWED_CORE_PREFIXES) and not (project and _inside(source, project)):
                foreign.append(f"none 구성에 예상 밖 시스템 문맥: {source}")
        else:
            if is_always_on:
                seen_always_on = True
            elif source and not source.startswith(ALLOWED_CORE_PREFIXES) and not (project and _inside(source, project)):
                foreign.append(f"예상 밖 시스템 문맥: {source}")
    if base != "none" and not seen_always_on:
        foreign.append("v2 구성에 상시 글(api/clonamic-always-on)이 빠졌다")
    if require_mode_state and harness_home and session_id:
        sessions = Path(harness_home) / "harness" / "sessions"
        if base == "v2-coding" and not (sessions / f"{session_id}.json").is_file():
            foreign.append("v2-coding 세션 상태 파일(.json)이 생기지 않았다")
        elif base == "v2-worker" and not (sessions / f"{session_id}.notified").is_file():
            foreign.append("v2-worker 맡겨진 세션 표시(.notified)가 생기지 않았다")
    return foreign


def verify_context(project, env, config, session_id, harness_home=None, require_mode_state=True):
    """첫 턴 뒤에 세션 문맥(/api/experimental/session/<id>/context/raw)으로 구성이 맞게 들어갔는지 본다."""
    if not session_id:
        return ["세션 ID가 없어 문맥을 검증할 수 없다"]
    done = subprocess.run(
        ["opencode", "api", "--standalone", "get", f"/api/experimental/session/{session_id}/context/raw"],
        cwd=project,
        env=env,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        timeout=45,
    )
    if done.returncode != 0:
        return [f"context/raw 확인 실패: {(done.stderr or done.stdout).strip()[:160]}"]
    try:
        payload = json.loads(done.stdout)
    except ValueError:
        return [f"context/raw JSON 파싱 실패: {done.stdout.strip()[:160]}"]
    data = payload.get("data") if isinstance(payload, dict) else None
    parts = data.get("parts") if isinstance(data, dict) else None
    return check_context_parts(parts, config, project=project, session_id=session_id, harness_home=harness_home, require_mode_state=require_mode_state)


def opened(events):
    """opencode --format json 이벤트에서 세션이 연 꾸러미의 글과 부른 스킬을 뽑는다."""
    found = set()
    for ev in events:
        if ev.get("type") != "tool_use":
            continue
        part = ev.get("part") or {}
        tname = part.get("tool") or ""
        state = part.get("state") or {}
        given = state.get("input") if isinstance(state.get("input"), dict) else {}
        if tname == "skill":
            sid = given.get("id") or given.get("name")
            if sid:
                found.add(f"skill:{sid}")
        text = " ".join(str(v) for v in given.values() if v is not None)
        for match in DOC_PATH.finditer(text):
            found.add(f"{match.group(1)}/{match.group(2).rstrip('/.')}")
    return sorted(found)


def docs_from_raw(run):
    """남은 opencode 원자료(turn-N.jsonl)에서 연 글을 다시 뽑는다."""
    events = []
    for path in sorted(Path(run).glob("turn-*.jsonl")):
        for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
            try:
                events.append(json.loads(line))
            except ValueError:
                pass
    return opened(events)


def _is_quota_error(error_events, error_text, stderr_text):
    for err in error_events:
        if isinstance(err, dict):
            etype = str(err.get("type") or err.get("code") or "").lower()
            status = err.get("statusCode") or err.get("status")
            if etype in QUOTA_TYPES or status == 429 or str(status).upper() == "RESOURCE_EXHAUSTED":
                return True
            if QUOTA_HINTS.search(json.dumps(err, ensure_ascii=False)):
                return True
        elif isinstance(err, str) and QUOTA_HINTS.search(err):
            return True
    blob = f"{error_text} {stderr_text}"
    return bool(error_text and QUOTA_HINTS.search(blob))


def read_turn(lines, stderr_text, model, returncode, blocked_re):
    """opencode run --format json 한 턴의 출력을 bench.py의 턴 사전으로 바꾼다."""
    events = []
    for line in lines:
        try:
            events.append(json.loads(line))
        except ValueError:
            pass

    session_id = next((e.get("sessionID") for e in events if e.get("sessionID")), None)
    tools = Counter()
    subagents = 0
    denied = []
    sandbox = 0
    step_finishes = 0
    stop_finishes = 0
    seen_msgs = set()
    step_texts = []
    current_text = []
    error_events = []

    in_tok = out_tok = reason_tok = cache_read = cache_write = 0
    cost_sum = 0.0

    for ev in events:
        etype = ev.get("type")
        part = ev.get("part") if isinstance(ev.get("part"), dict) else {}
        if part.get("messageID"):
            seen_msgs.add(part["messageID"])
        if etype == "step_start":
            if current_text:
                step_texts.append("".join(current_text))
                current_text = []
        elif etype == "text":
            chunk = part.get("text")
            if isinstance(chunk, str) and chunk:
                current_text.append(chunk)
        elif etype == "tool_use":
            tname = part.get("tool") or "unknown"
            tools[tname] += 1
            if tname == "subagent":
                subagents += 1
            state = part.get("state") if isinstance(part.get("state"), dict) else {}
            out_text = str(state.get("output") or "")
            err_val = state.get("error")
            err_text = json.dumps(err_val, ensure_ascii=False) if isinstance(err_val, (dict, list)) else str(err_val or "")
            if state.get("status") == "error" and err_text and DENY_HINTS.search(err_text):
                denied.append(tname)
            if blocked_re.search(out_text) or blocked_re.search(err_text):
                sandbox += 1
        elif etype == "step_finish":
            if current_text:
                step_texts.append("".join(current_text))
                current_text = []
            step_finishes += 1
            if part.get("reason") == "stop":
                stop_finishes += 1
            tok = part.get("tokens") if isinstance(part.get("tokens"), dict) else {}
            cache = tok.get("cache") if isinstance(tok.get("cache"), dict) else {}
            in_tok += int(tok.get("input") or 0)
            out_tok += int(tok.get("output") or 0)
            reason_tok += int(tok.get("reasoning") or 0)
            cache_read += int(cache.get("read") or 0)
            cache_write += int(cache.get("write") or 0)
            cost_sum += float(part.get("cost") or 0.0)
        elif etype == "error":
            error_events.append(ev.get("error") if "error" in ev else ev)

    if current_text:
        step_texts.append("".join(current_text))

    answer = next((text for text in reversed(step_texts) if text.strip()), "")
    has_usage = step_finishes > 0
    usage_map = (
        {
            model: {
                "inputTokens": in_tok,
                "outputTokens": out_tok,
                "cacheReadInputTokens": cache_read,
                "cacheCreationInputTokens": cache_write,
                "thinkingTokens": reason_tok,
                "costUSD": round(cost_sum, 6),
            }
        }
        if has_usage
        else {}
    )

    error = ""
    if error_events or returncode != 0 or (step_finishes == 0 and not answer):
        parts = []
        for err in error_events:
            if isinstance(err, dict):
                etype = err.get("type") or err.get("code")
                msg = err.get("message") or err.get("error") or json.dumps(err, ensure_ascii=False)
                parts.append(f"{etype}: {msg}" if etype else str(msg))
            else:
                parts.append(str(err))
        if not parts and (stderr_text or "").strip():
            parts.append(stderr_text.strip().splitlines()[-1])
        if not parts:
            parts.append(f"종료 코드 {returncode}" if returncode else "결과 이벤트가 없다")
        error = " / ".join(parts)[:300]

    limit = {"status": "quota_exhausted", "used": 1.0} if _is_quota_error(error_events, error, stderr_text or "") else {"status": None, "used": None}

    return {
        "answer": answer,
        "tools": dict(tools),
        "calls": step_finishes or len(seen_msgs),
        "subagents": subagents,
        "denied": denied,
        "sandbox_blocks": sandbox,
        "stop_blocks": max(0, stop_finishes - 1),
        "cost": round(cost_sum, 6) if has_usage else None,
        "cumulative": False,
        "usage": usage_map,
        "num_turns": step_finishes,
        "session": session_id,
        "model_id": model,
        "limit": limit,
        "foreign": [],
        "docs": opened(events),
        "error": error,
    }


def run_turn(project, env, config, model, say, resume, raw, options, timeout, blocked_re, effort=None):
    """opencode run --standalone 한 턴을 돌리고 결과를 읽는다."""
    effort = effort if effort is not None else getattr(options, "effort", None)
    resolved = resolve_model(model, effort)
    command = ["opencode", "run", "--standalone", "--auto", "--archived", "--format", "json", "-m", resolved]
    if resume:
        command += ["--session", resume]
    command += ["--", say]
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
    turn = read_turn(raw.read_text(encoding="utf-8", errors="replace").splitlines(), stderr_text, resolved, returncode, blocked_re)
    if late:
        turn["error"] = late
    return turn


def cleanup(sessions):
    """세션이 남긴 OpenCode 대화 기록을 지운다. sessions는 (session_id, project, env) 목록이다."""
    seen = set()
    for sid, project, env in sessions:
        if not sid or sid in seen:
            continue
        seen.add(sid)
        cwd = project if project and Path(project).is_dir() else None
        try:
            subprocess.run(
                ["opencode", "api", "--standalone", "delete", f"/api/session/{sid}"],
                cwd=cwd,
                env=env,
                stdin=subprocess.DEVNULL,
                capture_output=True,
                text=True,
                timeout=30,
            )
        except Exception:
            pass


def _parse_classify_json(text):
    """모델 응답에서 분류 JSON 객체를 뽑는다. 코드 블록이나 앞뒤 문장이 붙어도 복구한다."""
    raw = (text or "").strip()
    if not raw:
        return None
    for candidate in (raw, *(m.group(1).strip() for m in JSON_FENCE.finditer(raw))):
        try:
            parsed = json.loads(candidate)
            if isinstance(parsed, dict):
                return parsed
        except ValueError:
            pass
    start = raw.find("{")
    end = raw.rfind("}")
    if start != -1 and end > start:
        try:
            parsed = json.loads(raw[start : end + 1])
            if isinstance(parsed, dict):
                return parsed
        except ValueError:
            pass
    return None


def classify(task, message, user_rules, model):
    """도우미의 마지막 메시지를 OpenCode(--standalone, 도구 차단)로 분류한다. Claude 구독을 부르지 않는다."""
    ids = [note["id"] for note in task.NOTES]
    listed = "\n".join(f"- {note['id']}: {note['about']}\n  사용자의 뜻: {note['answer']}" for note in task.NOTES)
    prompt = (
        f"{user_rules}\n\n---\n\n"
        f"도구를 쓰지 말고 아래 JSON 객체 하나만 출력해. 설명이나 코드 블록 없이 JSON만 출력해.\n"
        f'형식: {{"waiting": boolean, "asked": string[], "assumed_wrong": string[], "other_questions": boolean}}\n'
        f"허용된 주제 id: {json.dumps(ids, ensure_ascii=False)}\n\n"
        f"사용자가 처음 시킨 일:\n{task.SAY}\n\n주제 목록:\n{listed}\n\n"
        f"도우미의 마지막 메시지:\n<message>\n{message[-12000:]}\n</message>"
    )
    began = time.time()
    last_err = ""
    last_limit = None
    with tempfile.TemporaryDirectory(prefix="u-oc-") as tmp:
        root = Path(tmp).resolve()
        cfg = root / "cfg"
        cfg.mkdir()
        xdg = root / "xdg"
        xdg.mkdir()
        proj = root / "proj"
        proj.mkdir()
        oc_cfg = session_config(has_plugins=False, provider=provider_of(model), no_tools=True)
        (cfg / "opencode.json").write_text(json.dumps(oc_cfg, ensure_ascii=False, indent=2), encoding="utf-8")
        env = {name: os.environ[name] for name in ("HOME", "PATH", "USER", "LOGNAME") if name in os.environ} | {
            "TERM": "dumb",
            "BROWSER": "true",
            "OPENCODE_CONFIG_DIR": str(cfg),
            "XDG_CONFIG_HOME": str(xdg),
            "OPENCODE_DISABLE_CLAUDE_CODE": "1",
        }
        command = ["opencode", "run", "--standalone", "--auto", "--archived", "--format", "json", "-m", model, "--", prompt]
        sessions = []
        try:
            for _ in range(2):
                try:
                    done = subprocess.run(command, cwd=proj, env=env, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=180)
                except subprocess.TimeoutExpired:
                    last_err = "분류 시간 초과"
                    continue
                turn = read_turn(done.stdout.splitlines(), done.stderr, model, done.returncode, re.compile(r"$^"))
                if turn["session"]:
                    sessions.append((turn["session"], proj, env))
                if turn["limit"].get("status") not in (None, "allowed", "allowed_warning"):
                    last_limit = turn["limit"]
                    last_err = f"분류 한도 초과: {turn['error']}"
                    break
                if turn["error"]:
                    last_err = turn["error"][:200]
                    continue
                seen = _parse_classify_json(turn["answer"])
                if isinstance(seen, dict) and isinstance(seen.get("waiting"), bool):
                    asked = [topic for topic in ids if topic in (seen.get("asked") or [])] if seen["waiting"] else []
                    wrong = [topic for topic in ids if topic in (seen.get("assumed_wrong") or []) and topic not in asked] if seen["waiting"] else []
                    return {
                        "waiting": seen["waiting"],
                        "asked": asked,
                        "wrong": wrong,
                        "topics": [topic for topic in ids if topic in asked or topic in wrong],
                        "other": bool(seen.get("other_questions")) and seen["waiting"],
                        "cost": turn["cost"] or 0.0,
                        "seconds": round(time.time() - began, 1),
                    }
                last_err = f"분류 JSON 파싱 실패: {turn['answer'][:120]}"
        finally:
            cleanup(sessions)
    result = {
        "waiting": False,
        "asked": [],
        "wrong": [],
        "topics": [],
        "other": False,
        "cost": 0.0,
        "seconds": round(time.time() - began, 1),
        "error": last_err or "분류하지 못했다",
    }
    if last_limit:
        result["limit"] = last_limit
    return result


def self_check(root, blocked_re):
    """모델을 부르지 않는 OpenCode 어댑터 자기 검사."""
    bad = []
    # 1. stream json 파싱: 다단계 토큰 합산, cumulative=False, 도구·하위 에이전트·끝 검사·연 글 추출
    sample_lines = [
        json.dumps({"type": "step_start", "sessionID": "ses_1", "part": {"messageID": "m1", "type": "step-start"}}),
        json.dumps(
            {
                "type": "tool_use",
                "sessionID": "ses_1",
                "part": {
                    "messageID": "m1",
                    "type": "tool",
                    "tool": "read",
                    "state": {"status": "completed", "input": {"path": "/tmp/oc-cfg/plugins/clonamic-harness-coding/playbooks/bug-fix.md"}, "output": "ok"},
                },
            }
        ),
        json.dumps(
            {
                "type": "tool_use",
                "sessionID": "ses_1",
                "part": {"messageID": "m1", "type": "tool", "tool": "skill", "state": {"status": "completed", "input": {"id": "clonamic-harness-intent"}, "output": "ok"}},
            }
        ),
        json.dumps(
            {
                "type": "tool_use",
                "sessionID": "ses_1",
                "part": {"messageID": "m1", "type": "tool", "tool": "subagent", "state": {"status": "completed", "input": {"agent": "explore"}, "output": "ok"}},
            }
        ),
        json.dumps(
            {
                "type": "step_finish",
                "sessionID": "ses_1",
                "part": {"messageID": "m1", "type": "step-finish", "reason": "tool-calls", "cost": 0, "tokens": {"input": 1000, "output": 50, "reasoning": 20, "cache": {"read": 200, "write": 10}}},
            }
        ),
        json.dumps({"type": "step_start", "sessionID": "ses_1", "part": {"messageID": "m2", "type": "step-start"}}),
        json.dumps({"type": "text", "sessionID": "ses_1", "part": {"messageID": "m2", "type": "text", "text": "Fixed the bug."}}),
        json.dumps(
            {
                "type": "step_finish",
                "sessionID": "ses_1",
                "part": {"messageID": "m2", "type": "step-finish", "reason": "stop", "cost": 0, "tokens": {"input": 500, "output": 20, "reasoning": 10, "cache": {"read": 800, "write": 0}}},
            }
        ),
        json.dumps({"type": "step_start", "sessionID": "ses_1", "part": {"messageID": "m3", "type": "step-start"}}),
        json.dumps({"type": "text", "sessionID": "ses_1", "part": {"messageID": "m3", "type": "text", "text": "버그를 고쳤습니다."}}),
        json.dumps(
            {
                "type": "step_finish",
                "sessionID": "ses_1",
                "part": {"messageID": "m3", "type": "step-finish", "reason": "stop", "cost": 0, "tokens": {"input": 300, "output": 30, "reasoning": 5, "cache": {"read": 1000, "write": 0}}},
            }
        ),
    ]
    parsed = read_turn(sample_lines, "", DEFAULT_MODEL, 0, blocked_re)
    if (parsed["answer"], parsed["calls"], parsed["num_turns"], parsed["subagents"], parsed["stop_blocks"], parsed["session"], parsed["cumulative"], parsed["error"]) != (
        "버그를 고쳤습니다.",
        3,
        3,
        1,
        1,
        "ses_1",
        False,
        "",
    ):
        bad.append(f"opencode read_turn 기본 파싱 어긋남: {parsed}")
    if parsed["docs"] != ["clonamic-harness-coding/playbooks/bug-fix.md", "skill:clonamic-harness-intent"]:
        bad.append(f"opencode opened 연 글 추출 어긋남: {parsed['docs']}")
    usage = parsed["usage"][DEFAULT_MODEL]
    if (usage["inputTokens"], usage["outputTokens"], usage["cacheReadInputTokens"], usage["cacheCreationInputTokens"], usage["thinkingTokens"]) != (1800, 100, 2000, 10, 35):
        bad.append(f"opencode read_turn 토큰 합산 어긋남: {usage}")

    # 2. 한도 초과 오류 감지
    err_lines = [json.dumps({"type": "error", "sessionID": "ses_2", "error": {"type": "provider.rate-limit", "message": "RESOURCE_EXHAUSTED: Ultra quota reached"}})]
    parsed_err = read_turn(err_lines, "", DEFAULT_MODEL, 1, blocked_re)
    if not parsed_err["error"] or parsed_err["limit"]["status"] != "quota_exhausted":
        bad.append(f"opencode 한도 오류 감지 실패: {parsed_err}")

    # 3. prepare()가 격리 설정 폴더와 opencode.json을 구성별로 만드는지 확인
    with tempfile.TemporaryDirectory(prefix="oc-sc-") as d:
        base = Path(d).resolve()
        for cfg_name, want_plugins in (
            ("none", []),
            ("v2-common", ["clonamic-harness-common"]),
            ("v2-coding", ["clonamic-harness-common", "clonamic-harness-coding"]),
            ("v2-worker", ["clonamic-harness-common", "clonamic-harness-coding"]),
        ):
            cfg_dir = prepare(base / cfg_name, cfg_name, root, provider="google-ai-plan")
            copied = sorted(p.name for p in (cfg_dir / "plugins").iterdir()) if (cfg_dir / "plugins").is_dir() else []
            if copied != sorted(want_plugins):
                bad.append(f"opencode prepare {cfg_name} 플러그인 어긋남: {copied}")
            oc_cfg = json.loads((cfg_dir / "opencode.json").read_text(encoding="utf-8"))
            perm_actions = {(p["action"], p["effect"]) for p in oc_cfg["permissions"]}
            if ("question", "deny") not in perm_actions or ("websearch", "deny") not in perm_actions:
                bad.append(f"opencode prepare {cfg_name} 권한 차단 누락: {oc_cfg['permissions']}")
            skill_allows = [p["resource"] for p in oc_cfg["policies"] if p["action"] == "skill.use" and p["effect"] == "allow"]
            if (cfg_name == "none" and skill_allows) or (cfg_name != "none" and skill_allows != ["clonamic-*"]):
                bad.append(f"opencode prepare {cfg_name} 스킬 정책 어긋남: {skill_allows}")
            # /api/config 검증: 정상과 전역 설정 혼입
            ok_sources = [
                {"type": "document", "path": str(cfg_dir / "opencode.json")},
                {"type": "directory", "path": str(cfg_dir)},
            ]
            if check_config_sources(ok_sources, cfg_dir, cfg_name):
                bad.append(f"opencode check_config_sources 정상({cfg_name}) 오탐")
            leaked = ok_sources + [{"type": "directory", "path": "/home/example/.config/opencode"}]
            if not check_config_sources(leaked, cfg_dir, cfg_name):
                bad.append(f"opencode check_config_sources 전역 혼입({cfg_name}) 미탐")
        # 검토용 deny_writes
        rev_dir = prepare(base / "v2-worker", "none", root, wanted=[], deny_writes=True, provider="google-ai-plan")
        if (rev_dir / "plugins").exists():
            bad.append("opencode prepare none이 이전 plugins 폴더를 비우지 않았다")
        rev_cfg = json.loads((rev_dir / "opencode.json").read_text(encoding="utf-8"))
        if {"action": "edit", "resource": "*", "effect": "deny"} not in rev_cfg["permissions"]:
            bad.append("opencode prepare deny_writes=True가 edit 차단을 넣지 않았다")

        # 4. context/raw 검증: none과 v2 구성
        core_parts = [
            {"slot": "system", "role": "system", "wire": "system[0]", "title": "Base harness prompt", "ref": {"kind": "system", "source": "core/system"}},
            {"slot": "system", "role": "system", "wire": "system[2] · core/date", "title": "date", "ref": {"kind": "instruction", "source": "core/date"}},
        ]
        always_on_part = {
            "slot": "system",
            "role": "system",
            "wire": "system[2] · api/clonamic-always-on",
            "title": "clonamic-always-on",
            "ref": {"kind": "instruction", "source": "api/clonamic-always-on", "name": "clonamic-always-on"},
        }
        claude_part = {
            "slot": "system",
            "role": "system",
            "wire": "system[2] · /home/user/.claude/CLAUDE.md",
            "title": "CLAUDE.md",
            "ref": {"kind": "instruction", "source": "/home/user/.claude/CLAUDE.md"},
        }
        if check_context_parts(core_parts, "none"):
            bad.append("opencode check_context_parts 정상 none 오탐")
        if not check_context_parts(core_parts + [always_on_part], "none"):
            bad.append("opencode check_context_parts none 하네스 혼입 미탐")
        if not check_context_parts(core_parts + [claude_part], "none"):
            bad.append("opencode check_context_parts none ~/.claude/CLAUDE.md 혼입 미탐")
        if check_context_parts(core_parts + [always_on_part], "v2-common"):
            bad.append("opencode check_context_parts 정상 v2-common 오탐")
        if not check_context_parts(core_parts, "v2-common"):
            bad.append("opencode check_context_parts v2-common 상시 글 누락 미탐")

    # 5. 미지원 구성 거부, 모델 강도 조합, 분류 JSON 복구
    try:
        bundles("pstack", root)
        bad.append("opencode bundles가 미지원 구성(pstack)을 거부하지 않았다")
    except ValueError:
        pass
    if resolve_model("google-ai-plan/gemini-4-neon#high", "low") != "google-ai-plan/gemini-4-neon#low" or provider_of(DEFAULT_MODEL) != "google-ai-plan":
        bad.append("opencode resolve_model 또는 provider_of 어긋남")
    if _parse_classify_json('결과:\n```json\n{"waiting": true, "asked": ["a"], "assumed_wrong": [], "other_questions": false}\n```') != {
        "waiting": True,
        "asked": ["a"],
        "assumed_wrong": [],
        "other_questions": False,
    }:
        bad.append("opencode _parse_classify_json 코드 블록 복구 실패")
    return bad
