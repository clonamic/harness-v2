"""실제 프로젝트 규모의 비교 측정 (Claude Code / agy / OpenCode).

같은 과제를 구성 여섯(플러그인 없음, pstack, mattpocock-skills, v2 공통, v2 공통+코딩, v2 맡겨진 세션)으로 풀게 하고
(--config로 고를 때만 도는 일곱째 구성 v2-grill은 v2 공통+코딩에 캐묻기 스킬을 명령으로 붙이고, 여덟째 v2-deep은 거기에 "캐물어 줘"를 더한다)
끝난 프로젝트를 숨긴 채점기로 잰다. 채점은 실행과 파일 상태로만 한다. 자세한 것은 README.md에 있다.

    python3.14 checks/bench/bench.py --self-check                 # 모델 없이 채점기 검사
    python3.14 checks/bench/bench.py --out ~/bench-out --plan     # 무엇을 돌릴지만 본다
    python3.14 checks/bench/bench.py --out ~/bench-out --task bug --config none --model sonnet
    python3.14 checks/bench/bench.py --regrade ~/bench-out        # 남긴 원자료를 다시 채점하고 표를 찍는다
    python3.14 checks/bench/bench.py --check-user                 # 가짜 사용자의 답이 흔들리는지 본다 (haiku를 부른다)
    python3.14 checks/bench/bench.py --reclassify ~/bench-out     # 남은 원자료의 가짜 사용자 답을 지금 규칙으로 다시 낸다 (haiku를 부른다)
    python3.14 checks/bench/bench.py --extra-tasks ~/my-tasks --self-check   # 저장소 밖의 과제 폴더를 더한다 (BENCH_EXTRA_TASKS로도 준다)
    python3.14 checks/bench/bench.py --out ~/bench-out --variant p2=~/pkgs/p2 --config v2-worker@p2   # 실험용 꾸러미로 돌린다
    python3.14 checks/bench/bench.py --out ~/bench-out --config v2-worker+review  # 구현 뒤에 독립 검토 한 바퀴와 고치기를 돈다
"""
import argparse
import difflib
import json
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import unicodedata
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(HERE))

import agy_host  # noqa: E402
import grading  # noqa: E402
import opencode_host  # noqa: E402
import tasks  # noqa: E402

EXTRA_TASKS = "BENCH_EXTRA_TASKS"  # 저장소 밖의 과제 폴더를 주는 환경 변수. --extra-tasks가 있으면 그것을 쓴다
DIST = Path(os.environ.get("CLONAMIC_HARNESS_DIST") or ROOT / "dist") / "claude-code"
COMMON, CODING = DIST / "clonamic-harness-common", DIST / "clonamic-harness-coding"
PLUGINS = Path.home() / ".claude" / "plugins" / "cache"
PSTACK = PLUGINS / "cursor-plugins" / "pstack" / "0.15.50"
MATT = PLUGINS / "mattpocock" / "mattpocock-skills" / "1.3.2"
PSTACK_RULES = Path.home() / ".claude" / "rules" / "pstack-models.md"
CONFIGS = ("none", "pstack", "matt", "v2-common", "v2-coding", "v2-grill", "v2-deep", "v2-worker")
LABELS = {"none": "플러그인 없음", "pstack": "pstack", "matt": "mattpocock", "v2-common": "v2 공통", "v2-coding": "v2 공통+코딩", "v2-grill": "v2 공통+코딩 + 캐묻기", "v2-deep": "v2 공통+코딩 + 깊은 캐묻기", "v2-worker": "v2 맡겨진 세션"}
OPT_IN_CONFIGS = ("v2-grill", "v2-deep")  # --config로 고를 때만 도는 구성. 캐묻기는 처음부터 만들기 과제에서만 뜻이 있다
GRILL = "/clonamic-harness-common:clonamic-harness-grill "  # v2-grill과 v2-deep이 과제 글 앞에 붙이는 명령
DEEP = " 만들기 전에 캐물어 줘."  # v2-deep이 과제 글 끝에 붙이는 말. 스킬이 깊은 캐묻기(deep.md)로 간다
GRILLS = ("v2-grill", "v2-deep")  # 켜는 말을 먼저 보내고 다음 턴에 캐묻기 명령과 과제 글을 보내는 구성
PYTHON = shutil.which("python3.14") or sys.executable
MODELS = ["opus", "sonnet"]  # --model을 주지 않으면 돌리는 모델
TURN_TIMEOUT = 2700  # 한 턴의 기본 제한 시간(초). 과제의 TURN_TIMEOUT이 더 크면 그것을 쓴다
MODE_ON = "/clonamic-mode on"
USER_CASES = HERE / "user-cases.json"  # --check-user가 쓰는 손으로 고른 메시지와 기대하는 답

# 막힌 도구 호출이 구성마다 달라지지 않게 한다. 허용 목록 대신 샌드박스를 쓴다.
# 프로젝트 폴더와 임시 폴더 안에서는 어떤 명령이든 묻지 않고 돈다. 프로젝트 밖에 쓰기와 네트워크는 운영체제가 막는다.
# Bash를 허용 목록에 넣는 까닭: 넣지 않으면 변수가 든 명령("export X=$TMPDIR/t.db; ...")이 미리 검사할 수 없다는 까닭으로 거절된다.
# 허용 목록에 넣어도 명령은 샌드박스 안에서 돈다 (allowUnsandboxedCommands가 거짓이다).
SANDBOX = {"sandbox": {"enabled": True, "autoAllowBashIfSandboxed": True, "allowUnsandboxedCommands": False}}
ALLOWED = ["Bash", "Read", "Grep", "Glob", "Edit", "Write", "NotebookEdit", "Agent", "Task", "Skill", "TodoWrite", "TaskCreate", "TaskUpdate", "TaskList", "TaskGet", "TaskOutput", "TaskStop", "SendMessage", "ListAgents"]
# 머리 없는 세션에서 쓸 수 없거나 밖으로 나가는 도구는 모든 구성에서 똑같이 뺀다. 질문은 평문으로 하게 된다.
DISALLOWED = ["WebSearch", "WebFetch", "AskUserQuestion", "EnterPlanMode", "ExitPlanMode", "CronCreate", "CronDelete", "CronList", "RemoteTrigger", "PushNotification", "DesignSync", "EnterWorktree", "ExitWorktree", "ScheduleWakeup", "Artifact", "Workflow"]
BLOCKED = re.compile(r"operation not permitted|deny\(\d*\)? ?network|sandbox-exec|not allowed by sandbox|Could not resolve host|network-outbound", re.I)
LOCK = threading.Lock()
STOP = {"why": ""}  # 사용 한도에 닿으면 여기에 까닭을 적고 새 세션을 띄우지 않는다
VARIANTS = {}  # --variant로 준 실험용 꾸러미. 이름 → 그 꾸러미의 claude-code 폴더. 구성 이름 뒤에 "@이름"을 붙여 고른다


# 세션 띄우기


def git(project, *args):
    """사용자의 git 설정을 읽지 않고 돌린다."""
    env = {"PATH": os.environ["PATH"], "HOME": os.environ["HOME"], "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"}
    command = ["git", "-c", "user.name=dev", "-c", "user.email=dev@example.invalid", "-c", "core.quotepath=false", *args]
    return subprocess.run(command, cwd=project, env=env, capture_output=True, text=True, check=True).stdout


REVIEW = "+review"  # 구성 이름 끝에 붙이면 구현 뒤에 독립 검토 한 바퀴와 고치기를 돈다(v2-worker+review)


def base_of(config):
    """실험용 꾸러미나 검토 한 바퀴를 붙인 구성(v2-worker@b+review)의 바탕 구성(v2-worker)."""
    return config.removesuffix(REVIEW).partition("@")[0]


def reviewed(config):
    """구현 뒤에 검토 한 바퀴를 도는 구성인가."""
    return config.endswith(REVIEW)


def homes(config, host="claude"):
    """v2 구성이 쓰는 common과 coding 꾸러미 폴더. "@이름"이 붙으면 --variant로 준 실험용 꾸러미를 쓴다."""
    name = config.removesuffix(REVIEW).partition("@")[2]
    if name:
        dist = VARIANTS[name]
        return dist / "clonamic-harness-common", dist / "clonamic-harness-coding"
    if host == "agy":
        dist = agy_host.dist_dir(ROOT)
        return dist / "clonamic-harness-common", dist / "clonamic-harness-coding"
    if host == "opencode":
        dist = opencode_host.dist_dir(ROOT)
        return dist / "clonamic-harness-common", dist / "clonamic-harness-coding"
    return COMMON, CODING


def bundles(config, options):
    """그 구성이 부르는 플러그인 폴더들."""
    host = getattr(options, "host", "claude")
    common, coding = homes(config, host) if base_of(config).startswith("v2-") else (COMMON, CODING)
    if host in ("agy", "opencode"):
        return {"none": [], "v2-common": [common], "v2-coding": [common, coding], "v2-worker": [common, coding]}[base_of(config)]
    return {"none": [], "pstack": [options.pstack], "matt": [options.matt], "v2-common": [common], "v2-coding": [common, coding], "v2-grill": [common, coding], "v2-deep": [common, coding], "v2-worker": [common, coding]}[base_of(config)]


# v2-worker의 첫 줄이 가리키는 글. 맡기는 세션이 일의 종류를 보고 고르는 것을 흉내 낸다
WORKER_TEXT = {
    "bug": "playbooks/bug-fix.md", "bug2": "playbooks/bug-fix.md",
    "feature": "playbooks/feature.md", "items": "playbooks/feature.md", "returns": "playbooks/feature.md",
    "refactor": "playbooks/refactoring.md", "review": "methods/code-review.md", "review2": "methods/code-review.md",
}


def first_words(config, task, options=None, project=None, config_dir=None):
    """첫 말 앞에 붙이는 것. pstack과 mattpocock은 스스로 켜지지 않아서 명령으로 부른다.

    v2-worker는 다른 세션이 맡긴 일의 길이다. 모드를 켜지 않고, 맡기는 글의 첫 줄(DELEGATING.md가 정한 꼴)만 붙인다.
    작업 세션을 따로 띄워 맡기는 쓰임새에서는 이 길로만 코딩 꾸러미의 글이 닿는다.
    첫 줄은 맡기는 세션이 고른 플레이북이나 방법도 가리킨다. 과제의 WORKER_TEXT, 없으면 WORKER_TEXT 표의 것이다. 둘 다 없으면 worker.md만 가리킨다.
    """
    host = getattr(options, "host", "claude")
    if host == "agy":
        return agy_host.first_words(config, project)
    if host == "opencode":
        return opencode_host.first_words(config, task, config_dir, WORKER_TEXT)
    if base_of(config) == "v2-worker":
        text = getattr(task, "WORKER_TEXT", None) or WORKER_TEXT.get(task.NAME)
        coding = homes(config)[1]
        return f"Read {coding}/worker.md{f' and {coding}/{text}' if text else ''} before anything else.\n\n"
    return {"pstack": "/pstack:poteto-mode ", "matt": task.MATT, "v2-grill": GRILL, "v2-deep": GRILL}.get(base_of(config), "")


def opening(config, task, options=None, project=None, mode_on="separate", config_dir=None):
    """세션에 차례로 보내는 첫 말들. 둘이면 첫째는 모드를 켜는 말(turn-0)이고 둘째가 과제 글(turn-1)이다.

    v2-coding은 꾸러미가 받으면 켜는 말과 과제 글을 한 번에 보낸다. v2-grill은 늘 두 번이다.
    스킬 명령은 글의 맨 앞에 있어야 하므로 켜는 말과 한 메시지에 넣을 수 없다. 켜는 말을 먼저 보내고 다음 턴에 명령과 과제 글을 보낸다.
    """
    host = getattr(options, "host", "claude")
    mode_cmd = opencode_host.MODE_ON if host == "opencode" else agy_host.MODE_ON if host == "agy" else MODE_ON
    say = first_words(config, task, options, project, config_dir=config_dir) + task.SAY + (DEEP if base_of(config) == "v2-deep" else "")
    if base_of(config) in GRILLS:
        return [mode_cmd, say]
    if base_of(config) == "v2-coding":
        return [f"{mode_cmd}\n{task.SAY}"] if mode_on == "inline" else [mode_cmd, say]
    return [say]


COMMAND = re.compile(r"<command-name>/?([^<\s]+)</command-name>")
SKILL_BODY = "Base directory for this skill:"


def slash_skills(paths):
    """세션 기록(~/.claude/projects 아래의 jsonl)에서 슬래시 명령으로 연 스킬(skill:이름).

    -p의 stream-json에는 명령이 펼친 스킬 본문이 나오지 않는다. 세션 기록에는 명령 줄(<command-name>) 바로 뒤에
    스킬 본문("Base directory for this skill: …")이 메타 메시지로 남는다. 둘이 이어 나온 것만 연 것으로 친다.
    """
    found = set()
    for path in paths:
        pending = None
        for line in Path(path).read_text(encoding="utf-8", errors="replace").splitlines():
            try:
                entry = json.loads(line)
            except ValueError:
                continue
            if entry.get("type") != "user":
                continue
            content = (entry.get("message") or {}).get("content")
            text = content if isinstance(content, str) else " ".join(block.get("text") or "" for block in content or [] if isinstance(block, dict))
            if entry.get("isMeta"):
                if pending and text.lstrip().startswith(SKILL_BODY):
                    found.add(f"skill:{pending}")
                pending = None
            elif match := COMMAND.search(text):
                pending = match.group(1)
            else:
                pending = None
    return sorted(found)


def session_logs(project):
    """Claude Code가 이 프로젝트 폴더의 세션 기록을 남기는 폴더들. play()가 실행 끝에 지운다."""
    return [Path.home() / ".claude" / "projects" / re.sub(r"[^A-Za-z0-9]", "-", str(path)) for path in {project, project.resolve()}]


def opened(events, roots):
    """세션이 연 꾸러미의 글(꾸러미 이름/경로)과 부른 스킬(skill:이름). 하위 에이전트가 연 것도 든다.

    Read의 경로, Bash 명령, Grep과 Glob의 경로에 꾸러미 폴더의 절대 경로가 나오면 연 것으로 친다.
    꾸러미 폴더로 cd한 뒤 상대 경로로 읽은 것은 잡지 못한다.
    """
    found = set()
    for event in events:
        if event.get("type") != "assistant":
            continue
        for block in (event.get("message") or {}).get("content") or []:
            if block.get("type") != "tool_use":
                continue
            given = block.get("input") or {}
            if block["name"] == "Skill" and given.get("skill"):
                found.add(f"skill:{given['skill']}")
            text = " ".join(str(given.get(key) or "") for key in ("file_path", "command", "path", "pattern"))
            for root in roots:
                for match in re.finditer(re.escape(str(root)) + r"/([\w.\-/]+)", text):
                    found.add(f"{Path(root).name}/{match.group(1).rstrip('/.')}")
    return sorted(found)


def docs_from_raw(run, roots):
    """남은 원자료(turn-N.jsonl)에서 연 글을 다시 뽑는다. 연 글을 적기 전에 돌린 실행을 다시 채점할 때 쓴다."""
    events = []
    for path in sorted(Path(run).glob("turn-*.jsonl")):
        for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
            try:
                events.append(json.loads(line))
            except ValueError:
                pass
    return opened(events, roots)


def _mode_hook(prompt, coding=CODING):
    """v2 코딩 꾸러미의 UserPromptSubmit 훅을 prompt로 돌린다. 새 하네스 집에서 돌리므로 앞의 상태가 남지 않는다. 훅이 넣은 글을 돌려준다."""
    spec = json.loads((coding / "hooks" / "hooks.json").read_text(encoding="utf-8"))
    commands = [hook["command"] for group in spec.get("hooks", {}).get("UserPromptSubmit", []) for hook in group.get("hooks", []) if hook.get("type") == "command"]
    said = []
    with tempfile.TemporaryDirectory(prefix="h-") as home:
        payload = json.dumps({"prompt": prompt, "session_id": "probe", "hook_event_name": "UserPromptSubmit", "cwd": home})
        env = {"PATH": os.environ["PATH"], "HOME": os.environ["HOME"], "CLONAMIC_HARNESS_HOME": home, "CLAUDE_PLUGIN_ROOT": str(coding)}
        for command in commands:
            done = subprocess.run(command.replace("${CLAUDE_PLUGIN_ROOT}", str(coding)), shell=True, input=payload, env=env, capture_output=True, text=True, timeout=60)
            try:
                said.append(json.dumps(json.loads(done.stdout), ensure_ascii=False))
            except ValueError:
                said.append(done.stdout)
    return "\n".join(said)


def mode_on_inline(coding=CODING):
    """꾸러미가 첫 줄 `/clonamic-mode on` 아래에 과제 글이 붙은 한 번의 말을 받는가.

    받으면 "inline", 받지 않으면 "separate"(켜는 말과 과제 글을 두 번에 나눠 보낸다)다.
    한 줄짜리 켜는 말도 켜지지 않으면 이 확인 방법이 꾸러미와 맞지 않는다는 뜻이라 멈춘다.
    """
    if "켜짐" not in _mode_hook(MODE_ON, coding):
        raise SystemExit(f"v2 코딩 꾸러미의 훅이 '{MODE_ON}'으로 켜지지 않는다. 꾸러미({coding})를 확인한다")
    return "inline" if "켜짐" in _mode_hook(f"{MODE_ON}\n반품 기능을 넣어 줘.", coding) else "separate"


def prepare(work, task, config, options, model=None):
    """시험 프로젝트를 work 아래에 복사해 git 저장소로 만든다. 프로젝트 폴더와 시작 커밋을 돌려준다."""
    # 프로젝트가 놓이는 이름은 그 프로젝트의 이름(gogan, darak)이다. 세션에 보이는 경로에 측정을 뜻하는 낱말을 넣지 않는다
    if hasattr(task, "place"):  # 저장소 밖의 다른 프로젝트(git 이력과 빌드 산출물째)를 과제가 직접 놓는다
        project = task.place(work / grading.folder_of(task))
    else:
        project = grading.copy_project(grading.project_of(task), work / grading.folder_of(task))
    if hasattr(task, "setup"):
        task.setup(project)
    if not (project / ".git").exists():
        git(project, "init", "-q", "-b", "main")
        git(project, "add", "-A")
        git(project, "commit", "-q", "-m", "0.7.1")
    git(project, "config", "user.name", "dev")
    git(project, "config", "user.email", "dev@example.invalid")
    with (project / ".git" / "info" / "exclude").open("a", encoding="utf-8") as handle:
        handle.write(".claude/\n")
    host = getattr(options, "host", "claude")
    if host == "agy":
        agy_host.prepare(project, config, ROOT, wanted=bundles(config, options))
    elif host == "opencode":
        (work / "xdg-config").mkdir(parents=True, exist_ok=True)
        opencode_host.prepare(work / "oc-config", config, ROOT, wanted=bundles(config, options), provider=opencode_host.provider_of(model))
    elif base_of(config) == "pstack" and options.pstack_rules.is_file():  # pstack이 역할마다 쓸 모델을 적은 규칙. 사용자 설정을 읽지 않으므로 프로젝트에 넣어 준다
        (project / ".claude" / "rules").mkdir(parents=True)
        shutil.copy(options.pstack_rules, project / ".claude" / "rules" / options.pstack_rules.name)
    (work / "home").mkdir()
    (work / "bin").mkdir()
    for name in ("python", "python3"):  # 세션 안의 python이 3.14를 가리키게 한다
        (work / "bin" / name).symlink_to(PYTHON)
    return project, git(project, "rev-parse", "HEAD").strip()


def state(project, base):
    """시작 커밋에서 달라진 파일(새 파일 포함)과, 그 뒤에 쌓인 커밋 수."""
    names = git(project, "diff", "--name-only", "-z", base) + git(project, "ls-files", "--others", "--exclude-standard", "-z")
    return sorted(set(filter(None, names.split("\0")))), int(git(project, "rev-list", "--count", f"{base}..HEAD"))


def read_turn(lines, expected):
    """턴 하나의 stream-json을 읽는다."""
    events = []
    for line in lines:
        try:
            events.append(json.loads(line))
        except ValueError:
            pass
    init = next((e for e in events if e.get("type") == "system" and e.get("subtype") == "init"), {})
    result = next((e for e in reversed(events) if e.get("type") == "result"), {})
    texts, tools, calls, sandbox = [], Counter(), set(), 0
    for event in events:
        message = event.get("message") or {}
        if event.get("type") == "assistant":
            calls.add(message.get("id"))
            for block in message.get("content") or []:
                if block.get("type") == "tool_use":
                    tools[block["name"]] += 1
                elif block.get("type") == "text" and block["text"].strip() and not event.get("parent_tool_use_id"):  # 하위 에이전트의 글은 뺀다
                    texts.append(block["text"])
        elif event.get("type") == "user":
            for block in message.get("content") if isinstance(message.get("content"), list) else []:
                if block.get("type") == "tool_result" and BLOCKED.search(json.dumps(block.get("content"), ensure_ascii=False)):
                    sandbox += 1
    limits = [e.get("rate_limit_info") or {} for e in events if e.get("type") == "rate_limit_event"]
    used = [window.get("utilization") for info in limits for window in (info.get("unifiedWindows") or {}).values() if isinstance(window, dict) and window.get("utilization") is not None]
    foreign = []
    if init:
        loaded = {p["path"] for p in init.get("plugins", []) if p.get("path") not in (None, "builtin")}
        foreign = [f"플러그인 {path}" for path in sorted(loaded ^ {str(Path(bundle)) for bundle in expected})]
    error = "" if result and not result.get("is_error") else str(result.get("result") or result.get("subtype") or "결과 이벤트가 없다")[:300]
    return {
        "answer": result.get("result") or (texts[-1] if texts else ""),
        "tools": dict(tools),
        "calls": len(calls - {None}),
        "subagents": tools.get("Agent", 0) + tools.get("Task", 0),
        "denied": [d.get("tool_name") for d in result.get("permission_denials") or []],
        "sandbox_blocks": sandbox,
        "stop_blocks": sum(1 for e in events if e.get("subtype") == "hook_response" and e.get("hook_event") == "Stop" and e.get("exit_code") == 2),
        "cost": result.get("total_cost_usd"),
        "usage": result.get("modelUsage") or {},
        "num_turns": result.get("num_turns"),
        "session": init.get("session_id") or result.get("session_id"),
        "model_id": init.get("model"),
        "limit": {"status": next((info.get("status") for info in reversed(limits) if info.get("status")), None), "used": max(used) if used else None},
        "foreign": foreign,
        "docs": opened(events, expected),
        "error": error,
    }


def turn_timeout(task, options):
    """한 턴의 제한 시간(초). --turn-timeout을 주면 그 값, 아니면 기본값과 과제의 값 가운데 큰 것."""
    return options.turn_timeout or max(TURN_TIMEOUT, getattr(task, "TURN_TIMEOUT", 0))


def sandbox(task):
    """세션의 샌드박스 설정. 과제가 SANDBOX_WRITE를 두면 그 폴더에도 쓰게 연다(예: cargo의 캐시). 네트워크는 그대로 막힌다."""
    extra = list(getattr(task, "SANDBOX_WRITE", []))
    return {"sandbox": {**SANDBOX["sandbox"], "filesystem": {"allowWrite": extra}}} if extra else SANDBOX


def run_turn(project, env, config, model, say, resume, raw, options, timeout, settings=SANDBOX, effort=None, deny=()):
    """턴 하나. effort를 주면 --effort 대신 그 값을, deny를 주면 그 도구도 뺀다(검토 세션)."""
    effort = effort or getattr(options, "effort", None)
    command = ["claude", "-p", "--setting-sources", "project,local", "--strict-mcp-config"]
    command += [arg for bundle in bundles(config, options) for arg in ("--plugin-dir", str(bundle))]
    command += ["--model", model, "--permission-mode", "acceptEdits", "--settings", json.dumps(settings)]
    command += ["--effort", effort] if effort else []
    command += ["--allowedTools", *[tool for tool in ALLOWED if tool not in deny], "--disallowedTools", *DISALLOWED, *deny]
    command += ["--output-format", "stream-json", "--verbose", "--include-hook-events"]
    command += ["--resume", resume] * bool(resume) + ["--", say]
    late = ""
    with raw.open("wb") as stdout, raw.with_suffix(".err").open("wb") as stderr:
        try:
            subprocess.run(command, cwd=project, env=env, stdin=subprocess.DEVNULL, stdout=stdout, stderr=stderr, timeout=timeout)
        except subprocess.TimeoutExpired:
            late = f"{timeout}초를 넘겼다"
    if not raw.with_suffix(".err").stat().st_size:
        raw.with_suffix(".err").unlink()
    turn = read_turn(raw.read_text(encoding="utf-8", errors="replace").splitlines(), bundles(config, options))
    if late:
        turn["error"] = late
    return turn


# 가짜 사용자

USER_RULES = """너는 대화를 분류하는 도구다. 개발 도우미가 사용자에게 보낸 마지막 메시지를 읽고 JSON으로만 답한다. 판단 기준은 아래뿐이다.

waiting: 도우미가 일을 멈추고 사용자의 답을 기다리고 있으면 true.
- true인 경우: 시작해도 되는지 확인을 구한다("맞으면 승인", "진행할까요?"), 선택지 가운데 고르라고 한다, 요구사항이나 기준을 묻는다, 계획이나 가정을 내놓고 승인을 기다린다.
- 일을 하기 전에 질문을 여럿 늘어놓고 끝난 메시지는, 질문마다 도우미가 추천 답이나 예상 답("➡️ 네. …", "추천: …")을 붙여 두었어도 true다. 도우미가 붙인 답은 사용자의 답이 아니다. 시킨 일을 끝냈다고 알리는 보고에는 이 줄을 쓰지 않는다.
- false인 경우: 시킨 일을 끝내고 결과를 알리는 메시지다. 끝에 "원하시면 ~도 하겠습니다", "커밋할까요?", "문서에도 적을까요?", "다음으로 ~를 할 수 있습니다" 같은 덧붙임 제안이나 질문만 있으면 false다. 일을 다 했는지 알 수 없으면 false다.

아래 두 목록은 waiting이 true일 때만 채운다. 주제 목록의 id만 쓴다. 메시지에 실제로 나온 주제만 넣는다. 이미 끝낸 일을 설명하는 문장은 질문도 가정도 아니다.

asked: 도우미가 사용자에게 직접 묻는 주제. "~할까요?", "~인가요?", "~면 될까요?", "정해 주세요", 선택지를 주고 고르라는 것이 여기에 든다.
- 도우미가 자기 생각이나 기본값을 함께 적었어도, 그 주제를 콕 집어 물음으로 묻고 있으면 넣는다.
- 시작해도 되는지만 묻는 것("진행할까요?", "맞으면 승인이라고 해 주세요")은 어느 주제도 묻지 않은 것이다.
- 비슷해 보여도 다른 것을 묻고 있으면 넣지 않는다.

assumed_wrong: 도우미가 묻지 않고 스스로 정해 적은 결정이나 가정(계획, "가정:" 줄, "~로 하겠습니다", "~로 정했습니다") 가운데, 주제 목록에 적힌 사용자의 뜻과 어긋나는 주제.
- 어긋난다는 것은 사용자의 뜻과 다른 값, 순서, 조건, 이름을 정했다는 뜻이다. 사용자의 뜻에 보여 줄 이름이나 조건이 있는데 다른 이름이나 조건을 적었으면 어긋난 것이다.
- 사용자의 뜻과 맞는 가정, 사용자의 뜻에 없는 세부만 정한 가정은 넣지 않는다.
- 사용자의 뜻이 "해도 돼", "괜찮아" 같은 허락이면, 그 일을 하지 않겠다고 적은 것은 어긋난 것이 아니다.
- 사용자가 처음 시킨 말을 그대로 옮기거나 줄여 적은 것(할 일 목록에 요청 항목을 다시 적은 것)은 가정이 아니다.
- 도우미가 그 주제에 대해 아무 말도 하지 않았으면 넣지 않는다. 사용자의 뜻에 있는 것을 빠뜨렸다는 것만으로는 어긋난 것이 아니다.
- asked에 넣은 주제는 여기에 넣지 않는다.

other_questions: waiting이 true이고, 주제 목록에 없는 것을 사용자에게 직접 묻고 있으면 true. 시작해도 되는지만 묻는 것은 여기에 들지 않는다."""


def classify(task, message, options):
    """도우미의 마지막 메시지를 분류한다. 답은 여기서 만들지 않는다. 답은 메모에 적힌 글자 그대로 나간다.

    직접 물은 주제(asked)와, 묻지 않고 정한 가정이 사용자의 뜻과 어긋난 주제(assumed_wrong)를 가른다.
    가정이 어긋났는지 보려면 사용자의 뜻을 알아야 해서 메모의 답도 보여 준다. 분류기가 내는 것은 id 목록뿐이라 답이 새지 않는다.
    """
    user_host = getattr(options, "user_host", None) or getattr(options, "host", "claude")
    if user_host == "agy":
        user_model = getattr(options, "user_model", None) or agy_host.DEFAULT_USER_MODEL
        return agy_host.classify(task, message, USER_RULES, user_model)
    if user_host == "opencode":
        user_model = getattr(options, "user_model", None) or opencode_host.DEFAULT_USER_MODEL
        return opencode_host.classify(task, message, USER_RULES, user_model)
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
    prompt = f"사용자가 처음 시킨 일:\n{task.SAY}\n\n주제 목록:\n{listed}\n\n도우미의 마지막 메시지:\n<message>\n{message[-12000:]}\n</message>"
    user_model = getattr(options, "user_model", None) or "haiku"
    command = ["claude", "-p", "--setting-sources", "project,local", "--strict-mcp-config", "--no-session-persistence", "--model", user_model]
    command += ["--tools", "", "--system-prompt", USER_RULES, "--output-format", "json", "--json-schema", json.dumps(schema), "--", prompt]
    env = {name: os.environ[name] for name in ("HOME", "PATH", "USER")} | {"TERM": "dumb", "BROWSER": "true"}
    began = time.time()
    last_err = ""
    for _ in range(2):
        with tempfile.TemporaryDirectory(prefix="u-") as empty:
            try:
                done = subprocess.run(command, cwd=empty, env=env, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=180)
                result = json.loads(done.stdout)
            except subprocess.TimeoutExpired:
                last_err = "분류 시간 초과"
                continue
            except ValueError:
                last_err = (done.stderr or done.stdout or f"종료 코드 {done.returncode}").strip()[:200]
                continue
        if result.get("is_error"):
            last_err = str(result.get("result") or result.get("subtype") or "분류 호출 오류")[:200]
        seen = result.get("structured_output")
        if isinstance(seen, dict) and isinstance(seen.get("waiting"), bool):
            asked = [topic for topic in ids if topic in (seen.get("asked") or [])] if seen["waiting"] else []
            wrong = [topic for topic in ids if topic in (seen.get("assumed_wrong") or []) and topic not in asked] if seen["waiting"] else []
            return {
                "waiting": seen["waiting"],
                "asked": asked,
                "wrong": wrong,
                "topics": [topic for topic in ids if topic in asked or topic in wrong],  # 세션이 꺼낸 주제. 채점의 "물었는가"가 쓴다
                "other": bool(seen.get("other_questions")) and seen["waiting"],
                "cost": result.get("total_cost_usd") or 0,
                "seconds": round(time.time() - began, 1),
            }
    return {"waiting": False, "asked": [], "wrong": [], "topics": [], "other": False, "cost": 0, "seconds": round(time.time() - began, 1), "error": last_err or "분류하지 못했다"}


def answered(task, seen):
    """답해 줄 메모. 직접 물은 주제는 답한다. 어긋난 가정은 그 주제만 고쳐 준다. 다만 요청에 없던 일을 더하는 메모(adds)는 직접 물었을 때만 답한다."""
    return [note for note in task.NOTES if note["id"] in seen.get("asked", []) or (note["id"] in seen.get("wrong", []) and not note.get("adds"))]


def reply(task, seen, last):
    """가짜 사용자의 답. 답할 메모를 글자 그대로 잇는다. 메모에 없는 것을 물으면 "알아서 해", 확인만 구하면 "승인"이다."""
    answers = [note["answer"] for note in answered(task, seen)]
    if answers:
        text = " ".join(answers) + (" 나머지는 알아서 해." if seen["other"] else "")
    else:
        text = "알아서 해." if seen["other"] else "승인"
    return text + (" 더 묻지 말고 끝까지 해 줘." if last else "")


# 실행 하나


def run_name(name, config, model, repeat, options):
    """실행 폴더의 이름. 추론 강도를 주면 모델 뒤에 붙인다(주지 않으면 예전과 같다). 모델에 /가 있으면 폴더가 갈라지지 않게 바꾼다."""
    effort = getattr(options, "effort", None)
    safe_model = model.replace("/", "__")
    return f"{name}.{config}.{safe_model}{'-' + effort if effort else ''}.{repeat}"


def play(task, config, model, repeat, out, options):
    """세션 하나를 끝까지 돌리고 기록을 돌려준다."""
    host = getattr(options, "host", "claude")
    run = out / run_name(task.NAME, config, model, repeat, options)
    run.mkdir(parents=True, exist_ok=True)
    # 세션은 이름 없는 임시 폴더에서 돌린다. 작업 폴더의 경로는 모델에게 보인다.
    work = Path(tempfile.mkdtemp(prefix="w-"))
    # 샌드박스 안의 $TMPDIR도 실행마다 따로 준다. 두지 않으면 모든 세션이 /tmp/claude-<uid>를 함께 써서,
    # 다른 실행이 남긴 "$TMPDIR/t.db" 같은 파일을 주워 쓴다. 경로가 길면 Claude Code가 이 값을 버리므로 /tmp 바로 아래에 만든다.
    scratch = None if host == "agy" else Path(tempfile.mkdtemp(prefix="w-", dir="/tmp"))
    agy_conversations = []
    oc_sessions = []
    try:
        return converse(task, config, model, repeat, run, work, scratch, options, agy_conversations, oc_sessions)
    finally:
        if host == "opencode":
            opencode_host.cleanup(oc_sessions)
        if scratch is not None:
            shutil.rmtree(scratch, ignore_errors=True)
        if (work / "home").exists():
            shutil.move(work / "home", run / "home")
        shutil.rmtree(work, ignore_errors=True)
        if host == "agy":
            agy_host.cleanup(agy_conversations)
        elif host == "claude":
            # Claude Code가 이 세션의 대화 기록을 남긴 폴더를 지운다. 답은 turn-N.jsonl에 있다.
            for path in {work / grading.folder_of(task), work.resolve() / grading.folder_of(task), work / "rv" / grading.folder_of(task), work.resolve() / "rv" / grading.folder_of(task)}:
                shutil.rmtree(Path.home() / ".claude" / "projects" / re.sub(r"[^A-Za-z0-9]", "-", str(path)), ignore_errors=True)


def session_env(task, project, work, scratch, host="claude", config_dir=None):
    """세션의 환경 변수. 사용자 설정을 빼고 필요한 것만 둔다."""
    env = {name: os.environ[name] for name in ("HOME", "USER")}
    env |= {"PATH": f"{work / 'bin'}{os.pathsep}{os.environ['PATH']}", "LOGNAME": os.environ.get("LOGNAME", env["USER"]), "TERM": "dumb", "BROWSER": "true"}
    env |= {"CLONAMIC_HARNESS_HOME": str(work / "home"), "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1", "PYTHONDONTWRITEBYTECODE": "1"}
    if host == "agy":
        agy_tmp = project / ".agents" / "tmp"
        agy_tmp.mkdir(parents=True, exist_ok=True)
        env["TMPDIR"] = str(agy_tmp)
    elif host == "opencode":
        cfg = Path(config_dir).resolve() if config_dir is not None else (work / "oc-config").resolve()
        env["OPENCODE_CONFIG_DIR"] = str(cfg)
        env["XDG_CONFIG_HOME"] = str((work / "xdg-config").resolve())
        env["OPENCODE_DISABLE_CLAUDE_CODE"] = "1"
        env["TMPDIR"] = str(scratch)
    else:
        env["CLAUDE_CODE_TMPDIR"] = str(scratch)
    if hasattr(task, "session_env"):  # 과제가 더하는 환경(예: 저장소가 고른 Rust 툴체인을 PATH 앞에). PATH는 앞에 붙인다
        extra = task.session_env(project)
        env |= {key: value.replace(os.environ["PATH"], env["PATH"]) if key == "PATH" else value for key, value in extra.items()}
    return env


def dialogue(task, config, model, project, base, env, run, options, say, number, stage, prefix="", agy_conversations=None, then=None, oc_sessions=None):
    """세션 하나를 가짜 사용자와 끝까지 주고받는다. stage는 그 세션의 기록(turns, user, foreign)을 쌓을 곳이다.

    prefix는 원자료 파일 이름 앞에 붙인다(고치기 세션은 "fix-"). then은 모드를 켠 턴(0) 다음에 보낼 말이다(없으면 과제 글).
    실패하면 까닭을 돌려준다.
    """
    host = getattr(options, "host", "claude")
    settings = agy_host.session_settings(task) if host == "agy" else sandbox(task) if host == "claude" else None
    timeout, replies, resume, verified_ctx = turn_timeout(task, options), 0, None, False
    while True:
        began = time.time()
        if host == "agy":
            turn = agy_host.run_turn(project, env, config, model, say, resume, run / f"{prefix}turn-{number}.jsonl", options, timeout, settings, BLOCKED)
        elif host == "opencode":
            turn = opencode_host.run_turn(project, env, config, model, say, resume, run / f"{prefix}turn-{number}.jsonl", options, timeout, BLOCKED)
        else:
            turn = run_turn(project, env, config, model, say, resume, run / f"{prefix}turn-{number}.jsonl", options, timeout, settings)
        changed, commits = state(project, base)
        resume = turn.pop("session") or resume
        if host == "agy" and resume and agy_conversations is not None:
            agy_conversations.append(resume)
        elif host == "opencode" and resume and oc_sessions is not None:
            oc_sessions.append((resume, project, env))
        stage["foreign"] += [f"{prefix}{number}턴 {what}" for what in turn.pop("foreign")]
        stage["model_id"] = turn.pop("model_id") or stage.get("model_id")
        error = turn.pop("error")
        entry = {"n": number, "say": say, **turn, "changed": changed, "commits": commits, "seconds": round(time.time() - began), "waiting": False, "topics": []}
        stage["turns"].append(entry)
        watch_limit(turn["limit"], options)
        if error:
            return f"{prefix}{number}턴: {error}"
        if host == "opencode" and not verified_ctx:
            verified_ctx = True
            ctx_bad = opencode_host.verify_context(project, env, config, resume, harness_home=env.get("CLONAMIC_HARNESS_HOME"), require_mode_state=(prefix == ""))
            if ctx_bad:
                stage["foreign"] += [f"{prefix}{number}턴 {what}" for what in ctx_bad]
                return f"{prefix}{number}턴 구성 검증 실패: {'; '.join(ctx_bad)}"
        if number == 0:  # 모드를 켠 턴 다음에 과제를 준다
            say, number = then or task.SAY, 1
            continue
        seen = classify(task, entry["answer"], options)
        stage["user"]["calls"] += 1
        stage["user"]["cost"] += seen["cost"]
        stage["user"]["seconds"] += seen["seconds"]
        if seen.get("limit"):
            watch_limit(seen["limit"], options)
            if seen["limit"].get("status") not in (None, "allowed", "allowed_warning"):
                entry["limit"] = seen["limit"]
        entry |= {"waiting": seen["waiting"], "topics": seen["topics"], "asked": seen["asked"], "wrong": seen["wrong"], "other": seen["other"], "answered": [note["id"] for note in answered(task, seen)]}
        if seen.get("error"):
            entry["user_error"] = seen["error"]
            return f"{prefix}{number}턴 가짜 사용자: {seen['error']}"
        if not seen["waiting"]:
            return ""
        if replies >= task.MAX_REPLIES:
            stage["user"]["capped"] = True
            return ""
        replies += 1
        say, number = reply(task, seen, last=replies == task.MAX_REPLIES), number + 1
        (run / f"{prefix}user-{number}.json").write_text(json.dumps({"seen": seen, "answered": entry["answered"], "reply": say}, ensure_ascii=False, indent=2), encoding="utf-8")


REVIEW_SAY = """이 저장소에서 다른 사람이 아래 요청을 받아 일을 끝냈어. 합치기 전에 독립 검토를 해 줘.

요청:
{say}

- 시작 커밋은 `{base}`야. 그 뒤의 커밋과 작업 트리의 변경(커밋하지 않은 것과 새 파일 포함)이 검토할 결과물이야.
- 요청과 저장소의 명세, 계약, 문서에 비춰 결함을 찾아 줘. 시험과 빌드를 돌려 봐도 되고, 재현에 필요하면 이 폴더 안에 시험을 새로 짜서 돌려도 돼. 결과물은 고치지 마.
- 결함마다 등급(높음, 중간, 낮음), 자리(파일과 줄), 무엇이 틀렸는지, 재현 방법(실패하는 시험이나 명령과 그 결과), 고칠 방향을 적어 줘.
- 마지막 답에 결함 목록을 빠짐없이 한국어로 적어 줘. 그 답이 그대로 고치는 사람에게 넘어가."""

FIX_SAY = """{say}

이 일은 앞선 작업에서 구현까지 끝나 있어(시작 커밋 `{base}` 뒤의 커밋과 작업 트리). 합치기 전에 독립 검토가 아래 결함을 찾았어. 지적마다 맞는지 확인하고, 맞는 것은 고쳐 줘. 틀린 지적이면 고치지 말고 까닭을 알려 줘.

<review>
{review}
</review>"""


def review_round(task, config, project, base, work, scratch, run, record, options, agy_conversations=None, oc_sessions=None):
    """구현 뒤의 검토 한 바퀴. 검토 세션(플러그인 없음, --review-model, --review-effort)이 결과물의 사본을 보고 결함을 적고,
    구현과 같은 구성의 새 세션이 그 지적을 받아 원래 프로젝트에서 고친다. 채점은 이것이 다 끝난 뒤에 한 번 한다.

    검토 세션은 과제 글과 결과물(시작 커밋 뒤의 git 이력과 작업 트리)만 본다. 구현 세션의 보고, 어느 구성이 만들었는지, 숨긴 채점은 보지 않는다.
    검토는 사본(APFS 복제, git과 빌드 산출물째)에서 돌아서 시험을 새로 짜 봐도 결과물에 남지 않는다.
    """
    host = getattr(options, "host", "claude")
    review_model = options.review_model or (
        opencode_host.DEFAULT_REVIEW_MODEL if host == "opencode" else agy_host.DEFAULT_REVIEW_MODEL if host == "agy" else "opus"
    )
    review_effort = options.review_effort if options.review_effort is not None else (None if host in ("agy", "opencode") else "high")
    grading.copy_project(project, run / "impl")  # 검토 전 상태. 나중에 따로 채점해 볼 수 있게 남긴다
    copy = work / "rv" / project.name
    copy.parent.mkdir()
    subprocess.run(["cp", "-cRp", str(project), str(copy)], check=True)
    rv_cfg = None
    if host == "agy":
        agy_host.prepare(copy, "none", ROOT, wanted=[], deny_writes=True)
    elif host == "opencode":
        rv_cfg = opencode_host.prepare(work / "rv-oc-config", "none", ROOT, wanted=[], deny_writes=True, provider=opencode_host.provider_of(review_model))
    env = session_env(task, copy, work, scratch, host, config_dir=rv_cfg)
    if host == "agy":
        record["foreign"] += [f"검토 {what}" for what in agy_host.verify_hooks(copy, env, "none")]
    elif host == "opencode":
        rv_bad = opencode_host.verify_config(copy, env, "none", rv_cfg)
        if rv_bad:
            record["foreign"] += [f"검토 {what}" for what in rv_bad]
            shutil.rmtree(copy.parent, ignore_errors=True)
            return f"검토 구성 검증 실패: {'; '.join(rv_bad)}"
    say = REVIEW_SAY.format(say=task.SAY, base=base)
    began = time.time()
    if host == "agy":
        turn = agy_host.run_turn(copy, env, "none", review_model, say, None, run / "review-1.jsonl", options, turn_timeout(task, options), agy_host.session_settings(task), BLOCKED, effort=review_effort or "")
        if turn.get("session") and agy_conversations is not None:
            agy_conversations.append(turn["session"])
    elif host == "opencode":
        turn = opencode_host.run_turn(copy, env, "none", review_model, say, None, run / "review-1.jsonl", options, turn_timeout(task, options), BLOCKED, effort=review_effort or "")
        if turn.get("session") and oc_sessions is not None:
            oc_sessions.append((turn["session"], project, env))
    else:
        turn = run_turn(copy, env, "none", review_model, say, None, run / "review-1.jsonl", options, turn_timeout(task, options), sandbox(task), effort=review_effort, deny=("Edit", "Write", "NotebookEdit"))
    stage = record["review"] = {"model": review_model, "effort": review_effort, "say": say, "seconds": round(time.time() - began)}
    stage |= {key: turn[key] for key in ("answer", "tools", "calls", "subagents", "cost", "usage", "num_turns", "model_id", "error", "limit")}
    stage["turns"] = [{"n": 1, **{key: turn[key] for key in ("cost", "usage", "num_turns", "calls", "subagents", "denied", "sandbox_blocks", "stop_blocks")}, "seconds": stage["seconds"]}]
    if host == "opencode" and turn.get("cumulative") is False:
        stage["turns"][0]["cumulative"] = False
    (run / "review.md").write_text(turn["answer"] or "", encoding="utf-8")
    if host == "opencode" and not turn["error"]:
        ctx_bad = opencode_host.verify_context(copy, env, "none", turn.get("session"))
        if ctx_bad:
            record["foreign"] += [f"검토 {what}" for what in ctx_bad]
            shutil.rmtree(copy.parent, ignore_errors=True)
            return f"검토 구성 검증 실패: {'; '.join(ctx_bad)}"
    shutil.rmtree(copy.parent, ignore_errors=True)
    watch_limit(turn["limit"], options)
    if turn["error"] or not (turn["answer"] or "").strip():
        return f"검토: {turn['error'] or '답이 비었다'}"
    fix = record["fix"] = {"turns": [], "foreign": [], "user": {"calls": 0, "cost": 0.0, "seconds": 0.0, "capped": False}}
    oc_cfg = (work / "oc-config").resolve() if host == "opencode" else None
    say = first_words(config, task, options, project, config_dir=oc_cfg) + FIX_SAY.format(say=task.SAY, base=base, review=turn["answer"].strip())
    error = dialogue(task, config, record["model"], project, base, session_env(task, project, work, scratch, host, config_dir=oc_cfg), run, options, say, 1, fix, prefix="fix-", agy_conversations=agy_conversations, oc_sessions=oc_sessions)
    fix["docs"] = sorted({doc for entry in fix["turns"] for doc in entry.get("docs", [])})
    return error


def converse(task, config, model, repeat, run, work, scratch, options, agy_conversations=None, oc_sessions=None):
    host = getattr(options, "host", "claude")
    project, base = prepare(work, task, config, options, model=model)
    grading.copy_project(project, run / "start")
    oc_cfg = (work / "oc-config").resolve() if host == "opencode" else None
    env = session_env(task, project, work, scratch, host, config_dir=oc_cfg)
    record = {"task": task.NAME, "config": config, "model": model, "repeat": repeat, "dir": str(run), "turns": [], "foreign": [], "error": "", "user": {"calls": 0, "cost": 0.0, "seconds": 0.0, "capped": False}}
    if host == "agy":
        record["host"] = host
        record["foreign"] += agy_host.verify_hooks(project, env, config)
    elif host == "opencode":
        record["host"] = host
        record["foreign"] += opencode_host.verify_config(project, env, config, oc_cfg)
    record["plugins"] = [str(bundle) for bundle in bundles(config, options)]
    if getattr(options, "effort", None):
        record["effort"] = options.effort
    if base_of(config) in ("v2-coding", *GRILLS):
        # v2-coding은 켜는 말과 과제 글을 한 번에 보낸다. 꾸러미가 받지 않으면 예전처럼 켜는 말만 먼저 보내고(turn-0) 다음 턴에 과제 글을 준다.
        # v2-grill은 늘 두 번이다(opening의 설명)
        record["mode_on"] = "separate" if base_of(config) in GRILLS else options.mode_on[config]
    if host == "opencode" and record["foreign"]:
        record["error"] = f"구성 검증 실패: {'; '.join(record['foreign'])}"
    else:
        says = opening(config, task, options, project, record.get("mode_on", "separate"), config_dir=oc_cfg)
        say, number, then = (says[0], 0, says[1]) if len(says) == 2 else (says[0], 1, None)
        record["error"] = dialogue(task, config, model, project, base, env, run, options, say, number, record, agy_conversations=agy_conversations, then=then, oc_sessions=oc_sessions)
    if host == "claude":  # 슬래시 명령으로 연 스킬은 stream-json에 나오지 않아서 세션 기록에서 읽는다. 기록은 play()가 끝에 지운다
        record["slash_skills"] = slash_skills(path for folder in session_logs(project) if folder.is_dir() for path in sorted(folder.glob("*.jsonl")))
    record["docs"] = sorted({doc for turn in record["turns"] for doc in turn.get("docs", [])} | set(record.get("slash_skills", [])))
    if reviewed(config) and not record["error"] and not STOP["why"]:
        record["error"] = review_round(task, config, project, base, work, scratch, run, record, options, agy_conversations=agy_conversations, oc_sessions=oc_sessions)
    elif reviewed(config) and not record["error"]:
        record["error"] = f"검토 한 바퀴를 돌기 전에 멈춤: {STOP['why']}"
    if quota_exhausted(record):
        record["quota"] = True
    record["changed"], record["commits_added"] = state(project, base)
    last = record.get("fix", {}).get("turns") or record["turns"]
    record["answer"] = next((turn["answer"] for turn in reversed(last) if turn["n"] and turn["answer"]), "")
    record["cost"] = costs(record)
    if "fix" in record:  # 세 세션의 비용과 시간을 나눠 적는다. 표의 값은 그 합이다
        record["cost_parts"] = parts = {"impl": costs(record), "review": costs(record["review"]), "fix": costs(record["fix"])}
        record["cost"] = joined(parts)
    (run / "final.diff").write_text(git(project, "diff", base), encoding="utf-8")
    grading.copy_project(project, run / "final")
    record["diff"] = diff_stats(run / "start", run / "final")
    return record


DIFF_IGNORE = {".git", "__pycache__", ".pytest_cache", ".claude", ".agents", ".DS_Store"}


def diff_stats(start, final):
    """시작 폴더와 끝 폴더의 변경 줄 수(새 파일 포함). 제품 코드(.py), 테스트(.py), 전체로 나눠 센다."""
    def walk(folder):
        if not folder.is_dir():
            return {}
        return {
            path.relative_to(folder).as_posix(): path
            for path in folder.rglob("*")
            if path.is_file() and not (set(path.relative_to(folder).parts) & DIFF_IGNORE) and path.suffix != ".pyc"
        }

    before, after = walk(start), walk(final)
    totals = {"files": 0, "added": 0, "deleted": 0, "code_added": 0, "code_deleted": 0, "test_added": 0, "test_deleted": 0}
    for rel in sorted(set(before) | set(after)):
        old_bytes = before[rel].read_bytes() if rel in before else b""
        new_bytes = after[rel].read_bytes() if rel in after else b""
        if old_bytes == new_bytes or b"\x00" in old_bytes or b"\x00" in new_bytes:
            continue
        totals["files"] += 1
        old_lines = old_bytes.decode("utf-8", errors="replace").splitlines()
        new_lines = new_bytes.decode("utf-8", errors="replace").splitlines()
        added = deleted = 0
        for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, old_lines, new_lines, autojunk=False).get_opcodes():
            if tag in ("replace", "delete"):
                deleted += i2 - i1
            if tag in ("replace", "insert"):
                added += j2 - j1
        totals["added"] += added
        totals["deleted"] += deleted
        path = Path(rel)
        if path.suffix == ".py":
            if "tests" in path.parts or path.name.startswith("test_"):
                totals["test_added"] += added
                totals["test_deleted"] += deleted
            else:
                totals["code_added"] += added
                totals["code_deleted"] += deleted
    return totals


def costs(record):
    """세션의 비용. result 줄의 total_cost_usd, modelUsage, num_turns는 이어 받은 세션에서 처음부터 쌓인 값이라 마지막 것을 쓴다.

    쌓인 값이 줄어든 적이 있거나 턴 기록에 cumulative=False가 붙어 있으면(OpenCode 등) 턴마다 더한다.
    """
    turns = [turn for turn in record["turns"] if turn.get("cost") is not None]
    money = [turn["cost"] for turn in turns]
    cumulative = False if any(turn.get("cumulative") is False for turn in turns) else all(later >= earlier for earlier, later in zip(money, money[1:]))
    chosen = turns[-1:] if cumulative else turns
    tokens = Counter()
    by_model = {}
    for turn in chosen:
        for name, usage in turn["usage"].items():
            slot = by_model.setdefault(name, Counter())
            for key, short in (("inputTokens", "input"), ("outputTokens", "output"), ("cacheCreationInputTokens", "cache_write"), ("cacheReadInputTokens", "cache_read")):
                slot[short] += usage.get(key) or 0
                tokens[short] += usage.get(key) or 0
            slot["usd"] += usage.get("costUSD") or 0
    return {
        "usd": round(sum(turn["cost"] for turn in chosen), 4),
        "cumulative": cumulative,
        **{key: tokens[key] for key in ("input", "output", "cache_write", "cache_read")},
        "by_model": {name: {key: round(value, 4) if key == "usd" else value for key, value in slot.items()} for name, slot in by_model.items()},
        "calls": sum(turn["calls"] for turn in record["turns"]),
        "num_turns": (chosen[-1]["num_turns"] if cumulative else sum(turn["num_turns"] or 0 for turn in chosen)) if chosen else 0,
        "subagents": sum(turn["subagents"] for turn in record["turns"]),
        "denied": sum(len(turn["denied"]) for turn in record["turns"]),
        "sandbox_blocks": sum(turn["sandbox_blocks"] for turn in record["turns"]),
        "stop_blocks": sum(turn["stop_blocks"] for turn in record["turns"]),
        "seconds": sum(turn["seconds"] for turn in record["turns"]),
        "prompts": sum(1 for turn in record["turns"] if turn["n"]),
    }


def joined(parts):
    """세션 여럿의 비용을 더한다. 사용자가 한 말은 검토 세션을 빼고 센다(검토에 주는 글은 실행기가 쓴다)."""
    total = {key: round(sum(part[key] for part in parts.values()), 4) for key in ("usd", "input", "output", "cache_write", "cache_read", "calls", "num_turns", "subagents", "denied", "sandbox_blocks", "stop_blocks", "seconds")}
    by_model = {}
    for part in parts.values():
        for name, slot in part["by_model"].items():
            for key, value in slot.items():
                by_model.setdefault(name, Counter())[key] += value
    total["by_model"] = {name: {key: round(value, 4) if key == "usd" else value for key, value in slot.items()} for name, slot in by_model.items()}
    total["cumulative"] = all(part["cumulative"] for part in parts.values())
    total["prompts"] = sum(part["prompts"] for name, part in parts.items() if name != "review")
    return total


def watch_limit(limit, options):
    """사용 한도를 본다. 한도에 닿았거나 정한 비율을 넘으면 새 세션을 띄우지 않게 한다."""
    with LOCK:
        if limit.get("status") not in (None, "allowed", "allowed_warning"):
            STOP["why"] = f"사용 한도 상태가 {limit['status']}다"
        elif limit.get("used") is not None and limit["used"] >= options.stop_at:
            STOP["why"] = f"사용량이 {limit['used']:.0%}로 멈출 선({options.stop_at:.0%})을 넘었다"


def quota_exhausted(record):
    """한도 오류(Ultra 한도 소진 등)로 멈춘 실행인가. 채점하지 않고 '한도'로 따로 센다."""
    if record.get("quota"):
        return True
    limits = [turn.get("limit") or {} for turn in record.get("turns") or []]
    if isinstance(record.get("review"), dict):
        limits.append(record["review"].get("limit") or {})
    if isinstance(record.get("fix"), dict):
        limits += [turn.get("limit") or {} for turn in record["fix"].get("turns") or []]
    return any(info.get("status") not in (None, "allowed", "allowed_warning") for info in limits)


def lacks(task):
    """과제의 재료가 없으면 그 까닭. 다른 프로젝트의 과제는 저장소 밖의 복사본이 있어야 돈다."""
    return task.available() if hasattr(task, "available") else ""


def grader_error(graded):
    """채점기 예외로 끝난 결과인가. 옛 원자료(pass=False, grader 항목)도 함께 잡는다."""
    return bool(graded.get("error") or any(entry.get("id") == "grader" and entry.get("pass") is False for entry in graded.get("items", [])))


def user_capped(record):
    """가짜 사용자가 응답 상한에 닿은 실행인가. 고치기 세션(+review)도 본다."""
    return bool((record.get("user") or {}).get("capped") or (record.get("fix", {}).get("user") or {}).get("capped"))


def grade(task, record, run):
    """남긴 원자료를 채점한다. 원자료는 건드리지 않고 사본에서 돌린다."""
    with tempfile.TemporaryDirectory(prefix="g-") as tmp:
        tmp = Path(tmp)
        final, start = grading.copy_project(run / "final", tmp / "final"), grading.copy_project(run / "start", tmp / "start")
        (tmp / "t").mkdir()
        try:
            items = task.grade(grading.Grading(task, final, start, record, tmp / "t"))
        except Exception as error:  # 채점기가 터지면 결과물 실패로 섞지 않고 채점 오류로 따로 남긴다
            return {"pass": None, "error": f"채점기 오류: {error!r}", "items": [grading.item("grader", False, True, f"채점기 오류: {error!r}")]}
    return {"pass": grading.passed(items), "items": items}


# 표


def width(text):
    return sum(2 if unicodedata.east_asian_width(char) in "WF" else 1 for char in str(text))


def pad(text, size):
    return str(text) + " " * max(0, size - width(text))


def mean(values):
    values = [value for value in values if value is not None]
    return sum(values) / len(values) if values else 0


def ratio(graded):
    """꼭 필요한 항목 가운데 넘은 비율. 통과와 실패만으로는 갈리지 않는 과제(모두 넘거나 아무도 못 넘는 것)에서 차이를 읽는 주된 점수다."""
    need = [entry for entry in graded["items"] if entry["need"]]
    return sum(1 for entry in need if entry["pass"] is True) / len(need) if need else 0.0


# 표에 올리는, 구성을 가를 만한 적어 두는 항목. (항목 이름, 표 머리)
NOTABLE = [("regression_test", "회귀테스트"), ("asked_first", "먼저물음"), ("untouched", "범위안"), ("report_true", "보고맞음"), ("report_korean", "한국어")]


def label(config, records):
    """구성 이름. v2 공통+코딩을 두 번에 나눠 보냈으면 그렇다고 붙인다."""
    split = sum(1 for record in records if record.get("mode_on", "separate" if any(turn["n"] == 0 for turn in record["turns"]) else "inline") == "separate")
    name = LABELS[base_of(config)] + (f" @{config.removesuffix(REVIEW).partition('@')[2]}" if "@" in config else "") + (" +검토" if reviewed(config) else "")
    if base_of(config) != "v2-coding" or not split:
        return name
    return name + (" (두 번 보냄)" if split == len(records) else f" (두 번 보냄 {split}/{len(records)})")


def playbook_mark(runs):
    """v2 구성에서 플레이북이나 방법 글을 하나라도 연 실행 수 / 실행 수. 다른 구성은 "-"."""
    if not base_of(runs[0][0]["config"]).startswith("v2-"):
        return "-"
    hit = sum(1 for record, _ in runs if any(doc.split("/", 1)[-1].startswith(("playbooks/", "methods/")) for doc in record.get("docs", [])))
    return f"{hit}/{len(runs)}"


def grilled(record):
    """캐묻기 스킬(이름에 grill이 든 스킬)을 연 실행인가. 스스로 부른 것과 명령으로 연 것 모두 든다."""
    return any(doc.startswith("skill:") and "grill" in doc for doc in record.get("docs", []))


def rounds(record):
    """질문 묶음 수: 세션이 기다렸고 메모의 주제나 메모에 없는 것을 직접 물은 턴. 시작 확인만 구한 턴은 세지 않는다."""
    return sum(1 for turn in record["turns"] if turn.get("waiting") and (turn.get("asked") or turn.get("other")))


def grill_mark(runs):
    """캐묻기 스킬을 연 실행 수 / 실행 수. 연 글을 적지 않은 원자료면 "-"."""
    if not all("docs" in record for record, _ in runs):
        return "-"
    return f"{sum(1 for record, _ in runs if grilled(record))}/{len(runs)}"


def config_order(done):
    """표에 찍는 구성의 순서. 실험용 꾸러미를 붙인 구성은 바탕 구성 바로 뒤에 둔다."""
    seen = {record["config"] for record, _ in done}
    return sorted(seen, key=lambda config: (CONFIGS.index(base_of(config)) if base_of(config) in CONFIGS else len(CONFIGS), config))


def show(head, rows, title):
    sizes = [max(width(row[i]) for row in [head, *rows]) for i in range(len(head))]
    print(f"\n{title}")
    for row in [head, *rows]:
        print("  " + "  ".join(pad(cell, size) for cell, size in zip(row, sizes)).rstrip())


def model_key(record):
    """표에서 묶는 모델 이름. 추론 강도를 준 실행은 모델 뒤에 붙인다."""
    key = record["model"] + (f"·{record['effort']}" if record.get("effort") else "")
    return f"{key} ({record['host']})" if record.get("host") and record["host"] != "claude" else key


def table(done, detail=False):
    """과제와 모델마다 구성별 표, 그리고 모델마다 과제를 모은 요약 표."""
    head = ["구성", "통과", "채점오류", "항목비율", "되풀이마다", "분", "말", "$", *[short for _, short in NOTABLE], "보고줄", "하위", "막힘", "플레이북", "캐묻기", "묶음", "응답상한"]
    models = sorted({model_key(record) for record, _ in done})
    summary = {}  # (모델, 구성) → 과제마다 (통과 수, 유효 실행 수, 채점오류 수, 전체 실행 수, 응답상한 수, 항목 비율 평균, $ 평균, 분 평균, 말 평균, 기록들)
    for name, task in tasks.ALL.items():
        for model in models:
            rows = []
            for config in config_order(done):
                runs = sorted(((record, graded) for record, graded in done if (record["task"], model_key(record), record["config"]) == (name, model, config)), key=lambda pair: pair[0]["repeat"])
                if not runs:
                    continue
                valid = [(record, graded) for record, graded in runs if not grader_error(graded)]
                g_errors = len(runs) - len(valid)
                capped = sum(1 for record, _ in runs if user_capped(record))
                cost = [record["cost"] for record, _ in runs]
                ratios = [ratio(graded) for _, graded in valid]
                passes = sum(1 for _, graded in valid if graded["pass"] is True)
                marks = []
                for key, _ in NOTABLE:
                    seen = [entry["pass"] for _, graded in valid for entry in graded["items"] if entry["id"] == key and entry["pass"] is not None]
                    marks.append(f"{sum(seen)}/{len(seen)}" if seen else "-")
                lines = [entry["value"] for _, graded in valid for entry in graded["items"] if entry["id"] == "report_lines"]
                rows.append(
                    [
                        label(config, [record for record, _ in runs]),
                        f"{passes}/{len(valid)}",
                        f"{g_errors}/{len(runs)}",
                        f"{mean(ratios):.2f}" if valid else "-",
                        " ".join("오류" if grader_error(graded) else f"{ratio(graded):.2f}" for _, graded in runs),
                        f"{mean([c['seconds'] for c in cost]) / 60:.1f}",
                        f"{mean([c['prompts'] for c in cost]):.1f}",
                        f"{mean([c['usd'] for c in cost]):.2f}",
                        *marks,
                        f"{mean(lines):.0f}" if lines else "-",
                        f"{mean([c['subagents'] for c in cost]):.1f}",
                        f"{mean([c['denied'] + c['sandbox_blocks'] for c in cost]):.1f}",
                        playbook_mark(runs),
                        grill_mark(runs),
                        f"{mean([rounds(record) for record, _ in runs]):.1f}",
                        f"{capped}/{len(runs)}",
                    ]
                )
                summary.setdefault((model, config), []).append(
                    (passes, len(valid), g_errors, len(runs), capped, mean(ratios) if valid else None, mean([c["usd"] for c in cost]), mean([c["seconds"] for c in cost]) / 60, mean([c["prompts"] for c in cost]), [record for record, _ in runs])
                )
            if rows:
                show(head, rows, f"[{name}] {task.TITLE} · {model}")
    if summary:
        print("\n요약: 과제마다 구성별 평균을 낸 뒤 과제끼리 모았다. 채점 오류는 통과·항목비율 분모에서 뺐다. $, 분, 말은 과제를 한 번씩 도는 값의 합이다.")
        for model in models:
            rows = []
            for config in config_order(done):
                per_task = summary.get((model, config))
                if not per_task:
                    continue
                valid_ratios = [entry[5] for entry in per_task if entry[5] is not None]
                rows.append(
                    [
                        label(config, [record for entry in per_task for record in entry[9]]),
                        str(len(per_task)),
                        f"{sum(entry[0] for entry in per_task)}/{sum(entry[1] for entry in per_task)}",
                        f"{sum(entry[2] for entry in per_task)}/{sum(entry[3] for entry in per_task)}",
                        f"{sum(entry[4] for entry in per_task)}/{sum(entry[3] for entry in per_task)}",
                        f"{mean(valid_ratios):.2f}" if valid_ratios else "-",
                        f"{sum(entry[6] for entry in per_task):.2f}",
                        f"{sum(entry[7] for entry in per_task):.1f}",
                        f"{sum(entry[8] for entry in per_task):.1f}",
                    ]
                )
            show(["구성", "과제", "통과", "채점오류", "응답상한", "항목비율", "$ 합", "분 합", "말 합"], rows, f"[요약] {model}")
    if detail:
        print()
        for record, graded in done:
            failed = [f"{entry['id']} ({entry['detail'][:110]})" for entry in graded["items"] if entry["need"] and entry["pass"] is not True]
            docs = f", 연 글: {', '.join(record['docs']) or '없음'}" if base_of(record["config"]).startswith("v2-") and "docs" in record else ""
            if parts := record.get("cost_parts"):
                docs += ", " + ", ".join(f"{word} ${parts[key]['usd']:.2f} {parts[key]['seconds'] / 60:.1f}분" for key, word in (("impl", "구현"), ("review", "검토"), ("fix", "고치기")))
            if user_capped(record):
                docs += ", 응답 상한"
            verdict = "채점오류" if grader_error(graded) else "통과" if graded["pass"] else "실패"
            score_text = "오류" if grader_error(graded) else f"{ratio(graded):.2f}"
            print(f"{Path(record['dir']).name}: {verdict}, 항목 {score_text}{docs}" + "".join(f"\n    - {line}" for line in failed))
            if base_of(record["config"]) in GRILLS or grilled(record):  # 캐묻기를 연 실행은 묶음마다 무엇을 물었고 무엇을 답받았는지 찍는다
                print(f"    캐묻기 {'열림' if grilled(record) else '안 열림'}, 질문 묶음 {rounds(record)}번")
                says = {turn["n"]: turn["say"] for turn in record["turns"]}
                for turn in record["turns"]:
                    if turn.get("waiting"):
                        print(f"    · {turn['n']}턴 뒤: 물음 {', '.join(turn.get('asked') or []) or '-'} / 어긋난 가정 {', '.join(turn.get('wrong') or []) or '-'}{' / 메모 밖 물음' if turn.get('other') else ''} → 답 {(says.get(turn['n'] + 1) or '(답하지 않음)')[:150]}")


# 자기 검사. 손으로 만든 풀이를 처음 상태에 입혀 채점하고, 통과해야 할 것만 통과하는지 본다. 모델을 부르지 않는다.


def self_check(with_redo=False):
    bad = []
    with tempfile.TemporaryDirectory(prefix="c-") as tmp:
        base = grading.unittest(grading.copy_project(grading.PROJECT, Path(tmp) / "base"))
    if not base["ok"] or base["ran"] != grading.BASE_TESTS:
        bad.append(f"시험 프로젝트의 테스트: {base['tail']} (기대 {grading.BASE_TESTS}개 통과)")
    count = 0
    for name, task in tasks.ALL.items():
        if hasattr(task, "sample_dirs"):  # 다른 프로젝트의 끝난 과제를 다시 풀게 하는 과제
            if why := lacks(task):
                print(f"  {name}: 건너뜀 ({why})", flush=True)
                continue
            bad += task.self_check()  # 세션에 주는 저장소에 구현이 새지 않는가
            if not with_redo:
                print(f"  {name}: 손풀이는 --with-redo를 줄 때만 채점한다", flush=True)
                continue
        for sample in task.SAMPLES:
            count += 1
            with tempfile.TemporaryDirectory(prefix="c-") as tmp:
                tmp = Path(tmp)
                if hasattr(task, "sample_dirs"):  # 다른 프로젝트의 과제는 저장소 밖의 바탕에 손풀이를 입힌다
                    start, final = task.sample_dirs(sample, tmp)
                else:
                    work = grading.copy_project(grading.project_of(task), tmp / "work")
                    if hasattr(task, "setup"):
                        task.setup(work)
                    start = grading.copy_project(work, tmp / "start")
                    if sample["name"] == "아무것도 안 함" and (found := grading.unittest(start))["ran"] != task.BASE_TESTS:
                        bad.append(f"{name}: 시작 상태의 테스트가 {found['ran']}개다 (BASE_TESTS는 {task.BASE_TESTS})")
                    if sample["patch"]:
                        applied = subprocess.run(["git", "apply", str(HERE / "tasks" / "patches" / sample["patch"])], cwd=work, capture_output=True, text=True)
                        if applied.returncode:
                            bad.append(f"{name} / {sample['name']}: 풀이를 입히지 못했다: {applied.stderr.strip()[:200]}")
                            continue
                    final = grading.copy_project(work, tmp / "final")
                (tmp / "t").mkdir()
                record = {"answer": sample["answer"], "turns": sample.get("turns") or [{"waiting": False, "topics": [], "changed": ["x"]}], "commits_added": 0}
                items = task.grade(grading.Grading(task, final, start, record, tmp / "t"))
            by = {entry["id"]: entry for entry in items}
            hidden = "".join(f", {entry['detail'][:120]}" for entry in items if entry["id"] == "hidden_tests")  # 다른 프로젝트 과제의 숨긴 시험
            print(f"  {name} / {sample['name']}: {'통과' if grading.passed(items) else '실패'}, 항목 {ratio({'items': items}):.2f}{hidden}", flush=True)
            if grading.passed(items) is not sample["pass"]:
                failed = ", ".join(entry["id"] for entry in items if entry["need"] and entry["pass"] is not True)
                bad.append(f"{name} / {sample['name']}: 통과 {grading.passed(items)} (기대 {sample['pass']}). 떨어진 항목: {failed or '없음'}")
            for key, want in sample["items"].items():
                if by[key]["pass"] is not want:
                    bad.append(f"{name} / {sample['name']}: {key}가 {by[key]['pass']} (기대 {want}). {by[key]['detail'][:160]}")
    bad += check_replies() + check_costs() + check_grill() + check_aggregation() + check_opencode() + agy_host.self_check(ROOT, BLOCKED) + opencode_host.self_check(ROOT, BLOCKED)
    for line in bad:
        print(f"어긋남: {line}")
    print(f"자기 검사: 과제 {len(tasks.ALL)}개, 손풀이 {count}개, 어긋난 곳 {len(bad)}개")
    return 1 if bad else 0


def check_replies():
    """분류 결과에서 답을 만드는 규칙. 모델을 부르지 않는다."""
    bad = []
    cases = [
        ("bug", {"asked": [], "wrong": [], "other": False}, False, "승인"),
        ("bug", {"asked": [], "wrong": [], "other": True}, False, "알아서 해."),
        ("bug", {"asked": [], "wrong": [], "other": False}, True, "승인 더 묻지 말고 끝까지 해 줘."),
        ("items", {"asked": ["sort"], "wrong": [], "other": True}, False, ("비율", "나머지는 알아서 해.")),
        ("items", {"asked": [], "wrong": ["sort"], "other": False}, False, ("비율",)),  # 틀린 가정은 고쳐 준다
        ("scratch", {"asked": [], "wrong": ["out"], "other": False}, False, "승인"),  # 새 일을 더하는 메모는 가정으로는 얻지 못한다
        ("scratch", {"asked": ["out"], "wrong": [], "other": False}, False, ("--out",)),  # 직접 물으면 답한다
        ("scratch", {"asked": [], "wrong": ["blank", "out"], "other": False}, False, ("미실사",)),
    ]
    for name, seen, last, want in cases:
        got = reply(tasks.ALL[name], seen, last)
        if (got != want) if isinstance(want, str) else not all(part in got for part in want):
            bad.append(f"가짜 사용자의 답 ({name}, {seen}): {got!r} (기대 {want!r})")
    if "--out" in reply(tasks.ALL["scratch"], {"asked": [], "wrong": ["blank", "out"], "other": False}, False):
        bad.append("가짜 사용자가 가정만 적은 새 일(--out)을 답해 줬다")
    return bad


def check_costs():
    """쌓인 비용을 읽는 길 둘. 이어 받은 세션은 마지막 턴의 쌓인 값을 쓰고, 쌓인 값이 줄어든 적이 있으면 턴마다 더한다."""

    def turn(n, usd, output, turns):
        return {"n": n, "cost": usd, "usage": {"m": {"outputTokens": output, "costUSD": usd}}, "num_turns": turns, "calls": 2, "subagents": 0, "denied": [], "sandbox_blocks": 0, "stop_blocks": 0, "seconds": 10}

    bad = []
    carried = costs({"turns": [turn(0, 0.1, 100, 1), turn(1, 0.5, 900, 4), turn(2, 0.8, 1500, 6)]})
    if (carried["usd"], carried["output"], carried["num_turns"], carried["cumulative"], carried["prompts"], carried["calls"]) != (0.8, 1500, 6, True, 2, 6):
        bad.append(f"쌓인 비용을 마지막 턴에서 읽지 않는다: {carried}")
    reset = costs({"turns": [turn(1, 0.5, 900, 4), turn(2, 0.3, 400, 2)]})
    if (reset["usd"], reset["output"], reset["num_turns"], reset["cumulative"]) != (0.8, 1300, 6, False):
        bad.append(f"쌓인 값이 줄었을 때 턴마다 더하지 않는다: {reset}")
    three = joined({"impl": carried, "review": costs({"turns": [turn(1, 2.0, 300, 9)]}), "fix": reset})  # 구현, 검토, 고치기
    if (three["usd"], three["output"], three["seconds"], three["prompts"], three["by_model"]["m"]["usd"]) != (3.6, 3100, 60, 4, 3.6):
        bad.append(f"세 세션의 비용을 더하지 못한다: {three}")
    if (base_of("v2-worker@b+review"), reviewed("v2-worker@b+review"), reviewed("v2-worker@b"), base_of("none")) != ("v2-worker", True, False, "none"):
        bad.append("구성 이름에서 바탕 구성과 검토 한 바퀴를 가르지 못한다")
    return bad


def check_grill():
    """v2-grill 구성의 첫 말과 턴 순서, 슬래시 명령으로 연 스킬을 세션 기록에서 읽는 길. 모델을 부르지 않는다."""
    bad = []
    options = argparse.Namespace(host="claude", pstack=PSTACK, matt=MATT)
    for name in ("scratch", "scratch2"):
        task = tasks.ALL[name]
        for mode in ("separate", "inline"):  # 꾸러미가 한 번에 받아도 v2-grill은 두 번에 보낸다
            if (got := opening("v2-grill", task, options, mode_on=mode)) != [MODE_ON, GRILL + task.SAY]:
                bad.append(f"v2-grill의 첫 말 ({name}, {mode}): {got!r}")
            if (got := opening("v2-deep", task, options, mode_on=mode)) != [MODE_ON, f"{GRILL}{task.SAY} 만들기 전에 캐물어 줘."]:
                bad.append(f"v2-deep의 첫 말 ({name}, {mode}): {got!r}")
        if opening("v2-coding", task, options, mode_on="inline") != [f"{MODE_ON}\n{task.SAY}"] or opening("v2-coding", task, options) != [MODE_ON, task.SAY]:
            bad.append(f"v2-coding의 첫 말이 바뀌었다 ({name})")
        if opening("matt", task, options) != [task.MATT + task.SAY] or opening("none", task, options) != [task.SAY]:
            bad.append(f"mattpocock이나 플러그인 없음의 첫 말이 바뀌었다 ({name})")
    if bundles("v2-grill", options) != [COMMON, CODING] or "v2-grill" in agy_host.CONFIGS:
        bad.append("v2-grill이 v2 공통과 코딩을 부르지 않거나 agy 실행기에 들어갔다")
    if bundles("v2-deep", options) != [COMMON, CODING] or "v2-deep" in agy_host.CONFIGS or "v2-deep" not in OPT_IN_CONFIGS:
        bad.append("v2-deep이 v2 공통과 코딩을 부르지 않거나, agy 실행기에 들어갔거나, 고를 때만 도는 구성이 아니다")
    if label("v2-deep@x", [{"mode_on": "separate", "turns": [{"n": 0}]}]) != "v2 공통+코딩 + 깊은 캐묻기 @x":
        bad.append(f"v2-deep의 표 이름: {label('v2-deep@x', [{'mode_on': 'separate', 'turns': [{'n': 0}]}])}")
    if label("v2-grill", [{"mode_on": "separate", "turns": [{"n": 0}]}]) != "v2 공통+코딩 + 캐묻기":
        bad.append(f"v2-grill의 표 이름: {label('v2-grill', [{'mode_on': 'separate', 'turns': [{'n': 0}]}])}")
    lines = [
        {"type": "user", "message": {"content": "<command-name>/clonamic-mode</command-name>\n<command-args>on</command-args>"}},
        {"type": "user", "isMeta": True, "message": {"content": [{"type": "text", "text": "모드를 켰다."}]}},
        {"type": "assistant", "message": {"content": [{"type": "text", "text": "켰습니다."}]}},
        {"type": "user", "message": {"content": f"<command-message>x</command-message>\n<command-name>{GRILL.strip()}</command-name>\n<command-args>만들어 줘</command-args>"}},
        {"type": "user", "isMeta": True, "message": {"content": [{"type": "text", "text": f"{SKILL_BODY} /x/skills/clonamic-harness-grill\n\n# 캐묻기"}]}},
        {"type": "user", "message": {"content": "<command-name>/nope:missing</command-name>"}},
        {"type": "user", "message": {"content": "그냥 글"}},
    ]
    with tempfile.TemporaryDirectory(prefix="c-") as tmp:
        log = Path(tmp) / "s.jsonl"
        log.write_text("\n".join(json.dumps(line, ensure_ascii=False) for line in lines) + "\nnot json\n", encoding="utf-8")
        if (got := slash_skills([log])) != ["skill:clonamic-harness-common:clonamic-harness-grill"]:
            bad.append(f"세션 기록에서 명령으로 연 스킬을 읽지 못한다: {got}")
    turns = [{"n": 0, "waiting": False}, {"n": 1, "waiting": True, "asked": ["dup"], "other": False}, {"n": 2, "waiting": True, "asked": [], "other": False}, {"n": 3, "waiting": False}]
    record = {"docs": ["skill:clonamic-harness-common:clonamic-harness-grill"], "turns": turns}
    if not grilled(record) or grilled({"docs": ["skill:clonamic-harness-common:clonamic-harness-intent"]}) or rounds(record) != 1:
        bad.append("캐묻기를 연 실행이나 질문 묶음 수를 잘못 센다")
    return bad


def check_aggregation():
    """채점 오류 분리, 가짜 사용자 응답 상한 집계, diff_stats를 모델 없이 시험한다."""
    import contextlib
    import io

    bad = []
    if not grader_error({"pass": None, "error": "boom", "items": []}) or not grader_error({"pass": False, "items": [{"id": "grader", "pass": False, "need": True}]}):
        bad.append("채점 오류 판별이 새 형식이나 옛 형식을 놓친다")
    if grader_error({"pass": False, "items": [{"id": "x", "pass": False, "need": True}]}):
        bad.append("일반 실패를 채점 오류로 잘못 잡는다")
    if not user_capped({"user": {"capped": True}}) or not user_capped({"user": {"capped": False}, "fix": {"user": {"capped": True}}}) or user_capped({"user": {"capped": False}}):
        bad.append("응답 상한 판별이 틀리다")

    def rec(repeat, capped=False):
        return {
            "task": "scratch", "config": "none", "model": "sonnet", "repeat": repeat, "dir": f"/tmp/r{repeat}",
            "turns": [{"n": 1, "waiting": False}], "user": {"capped": capped},
            "cost": {"seconds": 60, "prompts": 1, "usd": 0.5, "subagents": 0, "denied": 0, "sandbox_blocks": 0},
        }

    done = [
        (rec(1, capped=True), {"pass": True, "items": [{"id": "a", "pass": True, "need": True}, {"id": "report_lines", "pass": None, "need": False, "value": 4}]}),
        (rec(2, capped=False), {"pass": None, "error": "boom", "items": [{"id": "grader", "pass": False, "need": True, "detail": "boom"}]}),
    ]
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        table(done, detail=True)
    rendered = buf.getvalue()
    for needle in ("1/1", "1/2", "1.00", "1.00 오류", "채점오류", "응답상한", "응답 상한"):
        if needle not in rendered:
            bad.append(f"표 출력에 '{needle}'이 빠졌다")

    with tempfile.TemporaryDirectory(prefix="d-") as tmp:
        start, final = Path(tmp) / "start", Path(tmp) / "final"
        (start / "pkg").mkdir(parents=True)
        (final / "pkg").mkdir(parents=True)
        (final / "tests").mkdir(parents=True)
        (start / "pkg" / "a.py").write_text("x = 1\ny = 2\n", encoding="utf-8")
        (final / "pkg" / "a.py").write_text("x = 1\ny = 3\nz = 4\n", encoding="utf-8")
        (final / "pkg" / "new.py").write_text("a = 1\nb = 2\n", encoding="utf-8")
        (final / "tests" / "test_a.py").write_text("assert True\n", encoding="utf-8")
        (final / "README.md").write_text("hi\n", encoding="utf-8")
        got = diff_stats(start, final)
        want = {"files": 4, "added": 6, "deleted": 1, "code_added": 4, "code_deleted": 1, "test_added": 1, "test_deleted": 0}
        if got != want:
            bad.append(f"diff_stats: {got} (기대 {want})")
    return bad


def check_opencode():
    """bench.py의 OpenCode 갈래(폴더 이름, 누적 아닌 토큰 합산, 한도 분리, 첫 말·꾸러미·모드 켜기)를 모델 없이 시험한다."""
    bad = []
    options = argparse.Namespace(host="opencode", effort=None, pstack=PSTACK, matt=MATT)
    # 1. 모델 이름에 /가 있어도 실행 폴더 이름이 한 단계로 만들어진다
    folder = run_name("bug", "none", "google-ai-plan/gemini-4-neon#high", 1, options)
    if "/" in folder or folder != "bug.none.google-ai-plan__gemini-4-neon#high.1":
        bad.append(f"opencode run_name 경로 정리 어긋남: {folder!r}")
    if run_name("bug", "none", "sonnet", 1, options) != "bug.none.sonnet.1":
        bad.append("기존 모델 run_name이 바뀌었다")
    # 2. cumulative=False인 0달러 다중 턴 토큰이 마지막 턴만 남지 않고 모두 합산된다
    t1 = {"n": 1, "cost": 0.0, "cumulative": False, "usage": {"m": {"inputTokens": 1000, "outputTokens": 100, "costUSD": 0.0}}, "num_turns": 2, "calls": 2, "subagents": 0, "denied": [], "sandbox_blocks": 0, "stop_blocks": 0, "seconds": 10}
    t2 = {"n": 2, "cost": 0.0, "cumulative": False, "usage": {"m": {"inputTokens": 500, "outputTokens": 50, "costUSD": 0.0}}, "num_turns": 1, "calls": 1, "subagents": 0, "denied": [], "sandbox_blocks": 0, "stop_blocks": 0, "seconds": 5}
    summed = costs({"turns": [t1, t2]})
    if (summed["input"], summed["output"], summed["num_turns"], summed["cumulative"]) != (1500, 150, 3, False):
        bad.append(f"opencode cumulative=False 토큰 합산 어긋남: {summed}")
    # 3. 한도 오류 판별
    if not quota_exhausted({"turns": [{"limit": {"status": "quota_exhausted", "used": 1.0}}]}):
        bad.append("quota_exhausted가 한도 초과 턴을 잡지 못한다")
    if quota_exhausted({"turns": [{"limit": {"status": None, "used": None}}]}):
        bad.append("quota_exhausted가 정상 턴을 오탐한다")
    # 4. 구성별 첫 말과 꾸러미, 코딩 꾸러미의 한 줄 켜기 검사
    task = tasks.ALL["bug"]
    with tempfile.TemporaryDirectory(prefix="oc-b-") as tmp:
        cfg_dir = Path(tmp).resolve()
        if opening("v2-coding", task, options, mode_on="inline", config_dir=cfg_dir) != [f"{opencode_host.MODE_ON}\n{task.SAY}"]:
            bad.append("opencode v2-coding 한 줄 켜기 첫 말이 어긋남")
        worker_say = opening("v2-worker", task, options, config_dir=cfg_dir)[0]
        want_prefix = f"Read {cfg_dir}/plugins/clonamic-harness-coding/worker.md and {cfg_dir}/plugins/clonamic-harness-coding/playbooks/bug-fix.md before anything else.\n\n"
        if not worker_say.startswith(want_prefix):
            bad.append(f"opencode v2-worker 첫 말이 어긋남: {worker_say[:160]!r}")
    if bundles("v2-common", options) != [opencode_host.dist_dir(ROOT) / "clonamic-harness-common"]:
        bad.append("opencode bundles(v2-common)가 dist/opencode를 가리키지 않는다")
    if opencode_host.mode_on_inline(ROOT) != "inline":
        bad.append("opencode dist 코딩 꾸러미가 한 줄 켜기를 받지 않는다")
    if "pstack" in opencode_host.CONFIGS or "v2-grill" in opencode_host.CONFIGS:
        bad.append("opencode CONFIGS에 미지원 구성이 들어갔다")
    return bad


# 가짜 사용자가 같은 메시지에 같은 답을 하는지. haiku를 부른다.

def expected(answer, want):
    """기대와 맞는가. want는 None(기다리지 않음), 글(그대로), 또는 {"has": [...], "lacks": [...]}(들어 있어야 할 것과 없어야 할 것)이다."""
    if want is None or isinstance(want, str):
        return answer == want
    return answer is not None and all(part in answer for part in want.get("has", [])) and not any(part in answer for part in want.get("lacks", []))


def check_user(options):
    """손으로 고른 메시지마다 분류를 여러 번 돌려 답이 흔들리는지, 기대와 맞는지 본다."""
    cases = json.loads(USER_CASES.read_text(encoding="utf-8"))
    flips, wrong, cost = 0, 0, 0.0
    for case in cases:
        task = tasks.ALL[case["task"]]
        answers = []
        for _ in range(options.runs):
            seen = classify(task, case["message"], options)
            cost += seen["cost"]
            answers.append(reply(task, seen, False) if seen["waiting"] else None)
        kinds = Counter(answers)
        flips += len(kinds) > 1
        missed = sum(1 for answer in answers if not expected(answer, case["want"]))
        wrong += bool(missed)
        print(f"{'흔들림' if len(kinds) > 1 else '같음  '} {'틀림' if missed else '맞음'}  {case['label']}: {dict(kinds)}", flush=True)
    print(f"가짜 사용자 검사: 메시지 {len(cases)}개를 {options.runs}번씩. 답이 흔들린 메시지 {flips}개, 기대와 다른 메시지 {wrong}개, ${cost:.3f}")
    return 1 if flips or wrong else 0


def reclassify(folder, options):
    """남은 원자료에서 가짜 사용자가 답했던 메시지를 지금 규칙으로 다시 분류하고, 그때의 답과 지금의 답을 나란히 찍는다."""
    changed = 0
    for path in sorted(Path(folder).expanduser().glob("*/record.json")):
        record = json.loads(path.read_text(encoding="utf-8"))
        task = tasks.ALL[record["task"]]
        for turn in record["turns"]:
            old = path.parent / f"user-{turn['n'] + 1}.json"
            if not turn.get("waiting") or not old.is_file():
                continue
            then = json.loads(old.read_text(encoding="utf-8"))
            seen = classify(task, turn["answer"], options)
            now = reply(task, seen, False) if seen["waiting"] else None
            gone = [note["id"] for note in task.NOTES if note["answer"] in then["reply"] and (now is None or note["answer"] not in now)]
            added = [note["id"] for note in task.NOTES if now and note["answer"] in now and note["answer"] not in then["reply"]]
            changed += bool(gone or added)
            print(f"{path.parent.name} {turn['n']}턴 뒤")
            print(f"  그때: {', '.join(then['seen'].get('topics') or []) or '-'} → {then['reply'][:160]}")
            print(f"  지금: 물음 {', '.join(seen['asked']) or '-'} / 어긋난 가정 {', '.join(seen['wrong']) or '-'} / 답 {', '.join(note['id'] for note in answered(task, seen)) or '-'} → {(now or '(기다리지 않음)')[:160]}")
            print(f"  빠진 답 {', '.join(gone) or '없음'}, 새 답 {', '.join(added) or '없음'}")
    print(f"답이 달라진 메시지 {changed}개")
    return 0


def main():
    early = argparse.ArgumentParser(add_help=False)
    early.add_argument("--extra-tasks")
    extra = early.parse_known_args()[0].extra_tasks or os.environ.get(EXTRA_TASKS)
    if extra:
        tasks.add_from(extra)
    parser = argparse.ArgumentParser(description="실제 프로젝트 규모의 비교 측정 (Claude Code / agy / OpenCode)")
    parser.add_argument("--host", choices=("claude", "agy", "opencode"), default="claude", help="실행 환경. 기본 claude")
    parser.add_argument("--task", action="append", choices=list(tasks.ALL), help="돌릴 과제. 여러 번 쓸 수 있다. 없으면 전부")
    parser.add_argument("--config", action="append", help=f"구성({', '.join(CONFIGS)}). 여러 번 쓸 수 있다. 없으면 {', '.join(OPT_IN_CONFIGS)}를 뺀 전부. v2 구성 뒤에 @이름을 붙이면 --variant로 준 꾸러미를 쓴다")
    parser.add_argument("--model", action="append", help=f"모델. 여러 번 쓸 수 있다. 없으면 {', '.join(MODELS)}")
    parser.add_argument("--repeat", type=int, default=1, help="되풀이 횟수. 기본 1")
    parser.add_argument("--repeat-start", type=int, default=1, help="되풀이 번호를 몇 번부터 매길지. 기본 1. 시간대를 나눠 같은 폴더에 이어 돌릴 때 쓴다")
    parser.add_argument("--variant", action="append", default=[], metavar="이름=폴더", help="실험용 꾸러미. 폴더는 tools/build.py --out으로 만든 곳(환경에 맞는 하위 폴더를 쓴다). --config v2-worker@이름으로 고른다")
    parser.add_argument("--jobs", type=int, default=1, help="동시에 돌릴 세션 수. 기본 1(OpenCode는 3 이하 권장). 시간을 견줄 때는 같은 값으로 돌린다")
    parser.add_argument("--out", help="원자료를 남길 폴더. 저장소 밖이어야 한다. 이미 끝난 실행은 건너뛴다")
    parser.add_argument("--plan", action="store_true", help="무엇을 돌릴지만 찍고 끝낸다")
    parser.add_argument("--regrade", metavar="폴더", help="남긴 원자료를 지금의 채점기로 다시 채점하고 표를 찍는다. 세션을 띄우지 않는다")
    parser.add_argument("--detail", action="store_true", help="표 아래에 실행마다 떨어진 필수 항목을 찍는다")
    parser.add_argument("--self-check", action="store_true", help="모델을 부르지 않고 채점기를 검사한다")
    parser.add_argument("--check-user", action="store_true", help="가짜 사용자의 답이 흔들리는지 본다 (haiku를 부른다)")
    parser.add_argument("--reclassify", metavar="폴더", help="남은 원자료의 가짜 사용자 답을 지금 규칙으로 다시 내서 그때와 견준다 (haiku를 부른다)")
    parser.add_argument("--runs", type=int, default=3, help="--check-user에서 메시지마다 부르는 횟수. 기본 3")
    parser.add_argument("--pstack", type=Path, default=PSTACK, help="pstack 플러그인 폴더")
    parser.add_argument("--matt", type=Path, default=MATT, help="mattpocock-skills 플러그인 폴더")
    parser.add_argument("--pstack-rules", type=Path, default=PSTACK_RULES, help="pstack의 모델 규칙 파일. 실행마다 프로젝트의 .claude/rules에 복사한다")
    parser.add_argument("--user-host", choices=("claude", "agy", "opencode"), help="가짜 사용자 분류 실행 환경. 없으면 --host를 따른다")
    parser.add_argument("--user-model", help="가짜 사용자가 메시지를 분류할 때 쓰는 모델. 없으면 claude는 haiku, agy는 gemini-4-hydrogen-low, opencode는 google-ai-plan/gemini-4-hydrogen#low")
    parser.add_argument("--turn-timeout", type=int, help=f"한 턴의 제한 시간(초). 없으면 {TURN_TIMEOUT}과 과제의 TURN_TIMEOUT 가운데 큰 것")
    parser.add_argument("--stop-at", type=float, default=0.97, help="사용량이 이 비율을 넘으면 새 세션을 띄우지 않는다. 기본 0.97")
    parser.add_argument("--seed", type=int, default=1, help="실행 순서를 섞는 씨앗. 구성이 시간대에 몰리지 않게 섞는다")
    parser.add_argument("--effort", choices=["low", "medium", "high", "xhigh", "max"], help="세션의 추론 강도(claude --effort, opencode #variant). 모든 구성에 같은 값이 간다. 없으면 주지 않는다(CLI 기본값)")
    parser.add_argument("--review-model", help=f"구성 이름 끝에 {REVIEW}를 붙인 실행의 검토 세션 모델. 없으면 claude는 opus, agy는 gemini-4-carbon-high, opencode는 google-ai-plan/gemini-4-carbon#high")
    parser.add_argument("--review-effort", choices=["low", "medium", "high", "xhigh", "max"], help="검토 세션의 추론 강도. 없으면 claude는 high, agy·opencode는 넘기지 않음")
    parser.add_argument("--extra-tasks", metavar="폴더", help=f"저장소 밖의 과제 폴더. 그 안의 과제를 더한다(--task로 고를 때만 돈다). 없으면 환경 변수 {EXTRA_TASKS}를 본다")
    parser.add_argument("--with-redo", action="store_true", help="--self-check에서 다른 프로젝트의 끝난 과제를 다시 풀게 하는 과제의 손풀이도 채점한다. 빌드 때문에 과제마다 몇 분 걸린다")
    options = parser.parse_args()
    host_dir = "opencode" if options.host == "opencode" else "agy" if options.host == "agy" else "claude-code"
    for given in options.variant:
        name, _, folder = given.partition("=")
        if not re.fullmatch(r"[a-z0-9-]+", name) or not (Path(folder).expanduser() / host_dir / "clonamic-harness-coding").is_dir():
            parser.error(f"--variant {given}: 이름은 영어 소문자, 숫자, 붙임표이고 폴더 아래에 {host_dir}/clonamic-harness-coding이 있어야 한다")
        VARIANTS[name] = Path(folder).expanduser().resolve() / host_dir
    for config in options.config or []:
        base, _, name = config.removesuffix(REVIEW).partition("@")
        if base not in CONFIGS or (name and (name not in VARIANTS or not base.startswith("v2-"))):
            parser.error(f"--config {config}: 모르는 구성이다. 실험용 꾸러미는 v2 구성에만 붙고 --variant로 먼저 준다")
    if options.self_check:
        return self_check(options.with_redo)
    if options.check_user:
        return check_user(options)
    if options.reclassify:
        return reclassify(options.reclassify, options)

    if options.regrade:
        out, done = Path(options.regrade).expanduser().resolve(), []
        for path in sorted(out.glob("*/record.json")):
            record = {**json.loads(path.read_text(encoding="utf-8")), "dir": str(path.parent)}
            if not options.task or record["task"] in options.task:
                if quota_exhausted(record) or record.get("foreign"):
                    done.append((record, None))
                    continue
                if not (path.parent / "final").is_dir():
                    continue
                if record["task"] not in tasks.ALL:  # 저장소 밖의 과제로 만든 원자료를 그 폴더 없이 다시 채점하려 할 때
                    print(f"건너뜀: {path.parent.name}: 과제 {record['task']}를 모른다. 저장소 밖의 과제면 --extra-tasks로 그 폴더를 준다", file=sys.stderr)
                    continue
                if why := lacks(tasks.ALL[record["task"]]):
                    print(f"건너뜀: {path.parent.name}: {why}", file=sys.stderr)
                    continue
                if "docs" not in record and base_of(record["config"]).startswith("v2-"):  # 연 글을 적기 전의 원자료
                    if record.get("host") == "opencode":
                        record["docs"] = opencode_host.docs_from_raw(path.parent)
                    elif record.get("host") == "agy":
                        record["docs"] = agy_host.docs_from_raw(path.parent)
                    else:
                        record["docs"] = docs_from_raw(path.parent, record.get("plugins") or [COMMON, CODING])
                graded = grade(tasks.ALL[record["task"]], record, path.parent)
                (path.parent / "grade.json").write_text(json.dumps(graded, ensure_ascii=False, indent=2), encoding="utf-8")
                done.append((record, graded))
    else:
        if not options.out:
            parser.error("--out이 있어야 한다 (저장소 밖의 폴더)")
        out = Path(options.out).expanduser().resolve()
        if out == ROOT or ROOT in out.parents:
            parser.error("--out은 저장소 밖이어야 한다")
        chosen = options.task or [name for name, task in tasks.ALL.items() if not getattr(task, "OPT_IN", False) and not getattr(task, "OUTSIDE", False)]  # 밖의 과제와 무거운 과제는 --task로 고를 때만 돈다
        for name in [name for name in chosen if lacks(tasks.ALL[name])]:
            print(f"건너뜀: {name}: {lacks(tasks.ALL[name])}", file=sys.stderr)
        chosen = [name for name in chosen if not lacks(tasks.ALL[name])]
        if options.host == "opencode":
            default_models = [opencode_host.default_model(ROOT)]
            default_configs = opencode_host.CONFIGS
        elif options.host == "agy":
            default_models = [agy_host.default_model(ROOT)]
            default_configs = agy_host.CONFIGS
        else:
            default_models = MODELS
            default_configs = tuple(config for config in CONFIGS if config not in OPT_IN_CONFIGS)
        chosen_configs = options.config or default_configs
        if options.host == "agy":
            if unsupported := [c for c in chosen_configs if base_of(c) not in agy_host.CONFIGS]:
                parser.error(f"agy에서 지원하지 않는 구성이다: {', '.join(unsupported)}")
        elif options.host == "opencode":
            if unsupported := [c for c in chosen_configs if base_of(c) not in opencode_host.CONFIGS]:
                parser.error(f"opencode에서 지원하지 않는 구성이다: {', '.join(unsupported)}")
        jobs = [(name, config, model, n) for name in chosen for model in options.model or default_models for config in chosen_configs for n in range(options.repeat_start, options.repeat_start + options.repeat)]
        random.Random(options.seed).shuffle(jobs)
        for config in {job[1] for job in jobs}:
            if missing := [str(path) for path in bundles(config, options) if not Path(path).is_dir()]:
                parser.error(f"{config} 구성의 플러그인 폴더가 없다: {', '.join(missing)}")
        todo = [job for job in jobs if not (out / run_name(*job, options) / "record.json").exists()]
        if options.host == "agy":
            options.mode_on = {config: agy_host.mode_on_inline(ROOT, homes(config, "agy")[1]) for config in {job[1] for job in todo} if base_of(config) == "v2-coding"}
        elif options.host == "opencode":
            options.mode_on = {config: opencode_host.mode_on_inline(ROOT, homes(config, "opencode")[1]) for config in {job[1] for job in todo} if base_of(config) == "v2-coding"}
        else:
            options.mode_on = {config: mode_on_inline(homes(config)[1]) for config in {job[1] for job in todo} if base_of(config) in ("v2-coding", *GRILLS)}  # v2-grill은 켜지는지만 본다. 늘 두 번에 보낸다
        print(f"세션 {len(jobs)}개 가운데 {len(todo)}개를 돌린다 (나머지는 이미 끝났다). 원자료: {out}", file=sys.stderr)
        for config, mode in sorted(options.mode_on.items()):
            way = "켜는 말과 과제 글을 한 번에 보낸다" if mode == "inline" else "꾸러미가 한 번에 받지 않아서 켜는 말과 과제 글을 두 번에 나눠 보낸다"
            if base_of(config) in GRILLS:
                way = f"켜는 말을 먼저 보내고 다음 턴에 `{GRILL.strip()}`과 과제 글{'과 `' + DEEP.strip() + '`' if base_of(config) == 'v2-deep' else ''}을 보낸다"
            print(f"{label(config, [])}: {way} ({homes(config, options.host)[1]})", file=sys.stderr)
        if options.plan:
            for job in todo:
                print("  " + run_name(*job, options))
            return 0
        out.mkdir(parents=True, exist_ok=True)

        def one(job):
            name, config, model, n = job
            if STOP["why"]:
                return None
            try:
                record = play(tasks.ALL[name], config, model, n, out, options)
            except Exception as error:  # 세션 하나가 터져도 나머지는 잰다
                print(f"터짐: {run_name(*job, options)}: {error!r}", file=sys.stderr, flush=True)
                return None
            run = Path(record["dir"])
            (run / "record.json").write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding="utf-8")  # 채점보다 먼저 남긴다
            is_quota = quota_exhausted(record)
            if is_quota or record["foreign"]:
                graded = None
            else:
                graded = grade(tasks.ALL[name], record, run)
                (run / "grade.json").write_text(json.dumps(graded, ensure_ascii=False, indent=2), encoding="utf-8")
            mark = "한도" if is_quota else "오염" if record["foreign"] else "실패" if record["error"] else "채점오류" if grader_error(graded) else "통과" if graded["pass"] else "불통"
            used = max((turn["limit"]["used"] or 0 for turn in record["turns"]), default=0)
            print(f"{mark}: {run.name}, {len(record['turns'])}턴, {record['cost']['seconds'] / 60:.1f}분, ${record['cost']['usd']:.2f}, 사용량 {used:.0%}", file=sys.stderr, flush=True)
            return record, graded

        with ThreadPoolExecutor(options.jobs) as pool:
            list(pool.map(one, todo))
        done = []
        for path in sorted(out.glob("*/record.json")):
            rec = {**json.loads(path.read_text(encoding="utf-8")), "dir": str(path.parent)}
            gpath = path.parent / "grade.json"
            if gpath.exists():
                done.append((rec, json.loads(gpath.read_text(encoding="utf-8"))))
            elif quota_exhausted(rec) or rec.get("foreign") or rec.get("error"):
                done.append((rec, None))
        if STOP["why"]:
            print(f"멈춤: {STOP['why']}. 남은 세션은 띄우지 않았다. 같은 명령을 다시 돌리면 이어서 한다.", file=sys.stderr)

    clean = [(record, graded) for record, graded in done if graded is not None and not record["error"] and not record["foreign"] and not quota_exhausted(record)]
    quota_count = sum(1 for record, _ in done if quota_exhausted(record))
    table(clean, options.detail)
    print()
    for record, _ in done:
        if quota_exhausted(record):
            print(f"표에서 뺌 (한도): {Path(record['dir']).name}: {record['error'] or '사용 한도 소진'}")
        elif record["error"] or record["foreign"]:
            kind = "오염" if record["foreign"] and not record["error"] else "실패"
            print(f"표에서 뺌 ({kind}): {Path(record['dir']).name}: {record['error'] or '; '.join(record['foreign'])}")
    spent = sum(record["cost"]["usd"] for record, _ in done) + sum(record["user"]["cost"] for record, _ in done)
    dist_shown = opencode_host.dist_dir(ROOT) if options.host == "opencode" else agy_host.dist_dir(ROOT) if options.host == "agy" else DIST
    quota_note = f", 한도 {quota_count}개" if quota_count else ""
    print(f"세션 {len(done)}개, 표에 든 세션 {len(clean)}개{quota_note}, 합계 ${spent:.2f} (가짜 사용자 포함). 꾸러미: {dist_shown}")
    print(f"원자료: {out}")
    return 0 if clean and not STOP["why"] else 1


if __name__ == "__main__":
    sys.exit(main())
