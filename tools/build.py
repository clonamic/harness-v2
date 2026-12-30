"""source/와 hosts/를 읽어 환경별 꾸러미를 만든다.

    python3.14 tools/build.py [--out 폴더]

결과는 <out>/<환경>/<플러그인 이름>/이다. --out을 빼면 저장소의 dist/에 쓴다.
같은 입력이면 같은 결과가 나온다. 만들 폴더를 지우고 다시 쓰므로 몇 번을 돌려도 같다.

원본을 그대로 복사한 뒤, 환경에 따라 달라지는 것만 만들어 넣는다.
환경마다 다른 것은 모두 hosts/<환경>.json에 적혀 있다. 아래에서 "없으면"이라고 적은 열쇠는 없어도 된다.
- source/shared/. 플러그인들이 함께 쓰는 파일이다. 모든 꾸러미의 같은 자리에 들어간다.
- 매니페스트. manifest.path에 manifest.fields만 적는다. 판 번호(version)는 plugin.json이 아니라 저장소 맨 위의 VERSION에서 온다.
  두 플러그인과 모든 환경이 같은 번호를 쓴다. 환경은 이 번호가 오를 때만 갱신을 가져온다.
- 훅 설정. plugin.json의 hooks에 적은 모드 가운데 그 환경의 hooks.events에 있는 것만 건다. 하나도 없으면 파일을 만들지 않는다.
  맨 위 열쇠는 hooks.root다("{plugin}"은 플러그인 이름, 없으면 "hooks").
  항목은 {"matcher", "hooks": [처리기]}다. 매처는 tool(도구 이름 표의 열쇠)이나 matcher(그대로 쓸 글)에서 온다.
  도구 이름 표에 없는 이름(파일을 고치는 도구들)은 matcher에 적는다. 표의 이름은 원본 글에 나오면 안 되는 낱말이 되기 때문이다.
  hooks.wrap이 "matcher-only"면 매처가 없는 항목은 처리기를 바로 적는다.
- host.json. 그 꾸러미의 훅이 알아야 하는 것이다. 글을 넣는 모양(hooks.context_shape), 막는 모양(hooks.block이 묶음일 때),
  입력의 필드 이름(hooks.input), 훅이 한 번에 넣는 글의 한도(hooks.inject-limit), 상시 글을 규칙 파일로 읽는 환경이면 그 경로,
  그리고 모드마다 hooks.events에 적은 when, main-only, idle. 뜻은 source/shared/hooks/host.py에 있다.
- notice.json. 훅이 제 일을 못 했다고 사용자에게 알리는 약속이다. 플러그인 이름, 거는 모드, 모드마다 알림의 모양(hooks.notice),
  세션 id를 읽는 필드(hooks.input.session)를 적는다. host.json이 깨져도 알릴 수 있게 따로 둔다. 거는 모드가 없으면 만들지 않는다.
- hosts.json. 등급 표(grades.json)가 있는 꾸러미에만 넣는다. 설정이 환경마다 알아야 하는 것을 모든 환경에 대해 담는다.
  hosts/에 파일을 더하면 설정 화면에 그 환경이 나온다.
- 상시 글. 환경에 always-on.path가 있으면 always-on.md를 그 자리로 옮긴다. 그 환경은 상시 글을 훅이 아니라 그 파일로 읽는다.
- 환경 전용 파일. 환경에 extra가 있으면 hosts/ 아래의 원본 파일을 꾸러미의 지정한 경로로 복사한다(예: OpenCode 서버 플러그인 진입점).
- 사용자만 켜는 스킬. 원본의 `user-only: true` 줄을 그 환경의 머리말 표시(skill.user-only.frontmatter)로 바꾼다.
  환경이 표시를 파일로 받으면(skill.user-only.file) 그 스킬 폴더에 파일을 쓴다.
- 라이선스와 고지. 저장소 맨 위의 LICENSE와 NOTICE를 꾸러미마다 넣는다. 설치는 꾸러미 폴더만 가져가므로 거기에 있어야 한다.
- 색인과 목록 글. 꾸러미 맨 위의 글에서 {{principles}}, {{playbooks}}, {{methods}} 자리에 그 폴더에 든 글의 머리말로 목록을 만들어 넣는다.
  {{principles:names}}처럼 쓰면 이름과 경로만 적는다. 색인(INDEX.md)에는 이름만 두고, "언제 여는가"까지 적은 줄은 목록 글에 둔다.
"""
import argparse
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SHARED = ROOT / "source" / "shared"
VERSION = ROOT / "VERSION"  # 판 번호의 원본. 판을 올릴 때는 이것과 CHANGELOG.md를 함께 고친다
SKIP = shutil.ignore_patterns("plugin.json", "__pycache__", ".DS_Store")
USER_ONLY = "user-only: true\n"
NOTICES = ("LICENSE", "NOTICE")  # 저장소 맨 위의 라이선스와 원본 고지. MIT는 옮겨 온 글과 함께 싣기를 요구한다
SECTIONS = ("principles", "playbooks", "methods")  # 색인과 목록 글에 올리는 폴더
GROUPS = ("핵심", "구조", "검증", "위임", "메타")  # 원칙을 묶는 순서
# 설정이 환경마다 알아야 하는 것. models와 effort는 기본 대응이다. 나머지는 없어도 된다.
# detect는 그 환경이 이 컴퓨터에 있는지 아는 법, list-models는 모델 이름을 찾는 법이다.
# subagent-accepts는 하위 에이전트를 띄울 때 호출마다 넘길 수 있는 것(없으면 model과 effort 둘 다),
# session-models는 주 세션에 권하는 모델, effort-values는 환경이 지원하는 강도 목록,
# model-efforts는 모델별 허용 강도, effort-patterns는 모델 이름 정규식별 허용 강도,
# list-efforts는 CLI에서 모델별 허용 강도를 동적으로 조회하는 명령이다.
HOST_FACTS = (
    "models",
    "effort",
    "effort-values",
    "model-efforts",
    "effort-patterns",
    "list-efforts",
    "detect",
    "list-models",
    "subagent-accepts",
    "session-models",
)
MODE_FACTS = ("when", "main-only", "idle")  # 훅이 모드마다 알아야 하는 것. hooks.events의 그 모드에 적는다


def dump(data):
    return json.dumps(data, ensure_ascii=False, indent=2) + "\n"


def hooks_config(host, events, plugin):
    hooks = host["hooks"]
    config = {}
    for mode, spec in events.items():
        handler = {"type": "command", "command": hooks["command"].replace("{mode}", mode)}
        entry = {"hooks": [handler]}
        if "tool" in spec or "matcher" in spec:  # 도구 이벤트. 도구 이름 표의 이름이나, 적어 둔 매처를 그대로 쓴다
            entry = {"matcher": host["tools"][spec["tool"]] if "tool" in spec else spec["matcher"], **entry}
        elif hooks.get("wrap") == "matcher-only":
            entry = handler
        config.setdefault(spec["event"], []).append(entry)
    return {hooks.get("root", "hooks").replace("{plugin}", plugin): config}


def front(path):
    """글의 머리말(--- 사이의 `열쇠: 값` 줄)을 읽는다. 색인에 올릴 값이 빠졌으면 멈춘다."""
    parts = path.read_text(encoding="utf-8").split("---\n", 2)
    if len(parts) != 3 or parts[0]:
        raise SystemExit(f"{path}: 머리말이 없다. 첫 줄은 ---이고 name, when을 적는다")
    meta = dict(line.split(": ", 1) for line in parts[1].splitlines() if ": " in line)
    need = ("name", "when", "group") if path.parent.name == "principles" else ("name", "when")
    missing = [key for key in need if not meta.get(key, "").strip()]
    if missing:
        raise SystemExit(f"{path}: 머리말에 {', '.join(missing)}이 없다")
    if "group" in need and meta["group"] not in GROUPS:
        raise SystemExit(f"{path}: group은 {', '.join(GROUPS)} 가운데 하나다")
    return meta


def entries(source, section, names=False):
    """그 폴더의 글을 한 줄씩 색인 줄로 만든다. 원칙은 묶음별로 나눈다. names면 이름과 경로만 적는다."""
    items = [(front(path), path.name) for path in sorted((source / section).glob("*.md"))]

    def lines(group=None):
        return "\n".join(
            f"- {meta['name']} (`{section}/{name}`)" if names else f"- **{meta['name']}** (`{section}/{name}`). {meta['when']}"
            for meta, name in items
            if group in (None, meta.get("group"))
        )

    if section != "principles":
        return lines() or "(아직 없다)"
    blocks = [f"**{group}**\n\n{lines(group)}" for group in GROUPS if lines(group)]
    return "\n\n".join(blocks) or "(아직 없다)"


def build_plugin(source, host, hosts, out_root):
    meta = json.loads((source / "plugin.json").read_text(encoding="utf-8"))
    meta["version"] = VERSION.read_text(encoding="utf-8").strip()
    out = out_root / host["host"] / meta["name"]
    shutil.rmtree(out, ignore_errors=True)
    shutil.copytree(source, out, ignore=SKIP, copy_function=shutil.copyfile)
    shutil.copytree(SHARED, out, ignore=SKIP, copy_function=shutil.copyfile, dirs_exist_ok=True)
    for name in NOTICES:
        shutil.copyfile(ROOT / name, out / name)

    hooks = host["hooks"]
    events = {mode: hooks["events"][mode] for mode in meta.get("hooks", []) if mode in hooks["events"]}
    info = {"host": host["host"]}
    files = {host["manifest"]["path"]: {key: meta[key] for key in host["manifest"]["fields"]}}
    if events:
        files[hooks["config"]] = hooks_config(host, events, meta["name"])
        shape = json.dumps(hooks["context_shape"])
        info["context"] = {mode: json.loads(shape.replace("{event}", spec["event"])) for mode, spec in events.items()}
        facts = {key: {mode: spec[key] for mode, spec in events.items() if key in spec} for key in MODE_FACTS}
        if isinstance(hooks["block"], dict):  # 막을 때 표준 출력에 내는 모양. 글자면 훅의 기본 방법(표준 오류와 종료 코드)이다
            facts["block"] = {mode: hooks["block"][mode] for mode in events if mode in hooks["block"]}
        info |= {key: value for key, value in facts.items() if value}
        if "input" in hooks:
            info["input"] = hooks["input"]
        if "inject-limit" in hooks:
            info["inject-limit"] = hooks["inject-limit"]
        if "always-on" in host and (source / "always-on.md").exists():
            info["always-on"] = host["always-on"]["path"]
        notice = hooks.get("notice", {})
        files["notice.json"] = {"plugin": meta["name"], "modes": list(events), "notice": {mode: notice[mode] for mode in events if mode in notice}}
        if "session" in hooks.get("input", {}):
            files["notice.json"]["input"] = {"session": hooks["input"]["session"]}
    files["host.json"] = info
    if (source / "grades.json").exists():
        files["hosts.json"] = {each["host"]: {key: each[key] for key in HOST_FACTS if key in each} for each in hosts}
    for path, data in files.items():
        target = out / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(dump(data), encoding="utf-8")

    always_on = out / "always-on.md"
    if "always-on" in host and always_on.exists():
        rule = out / host["always-on"]["path"]
        rule.parent.mkdir(parents=True, exist_ok=True)
        always_on.replace(rule)

    for dest, src in host.get("extra", {}).items():
        target = out / dest
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / "hosts" / src, target)

    only = host["skill"]["user-only"]
    mark = "".join(f"{key}: {json.dumps(value)}\n" for key, value in only.get("frontmatter", {}).items())
    for skill in out.glob("skills/*/SKILL.md"):
        text = skill.read_text(encoding="utf-8")
        if USER_ONLY not in text:
            continue
        skill.write_text(text.replace(USER_ONLY, mark, 1), encoding="utf-8")
        if "file" in only:
            sidecar = skill.parent / only["file"]["path"]
            sidecar.parent.mkdir(parents=True, exist_ok=True)
            sidecar.write_text(only["file"]["text"], encoding="utf-8")

    for index in sorted(out.glob("*.md")):  # 색인과, 색인이 가리키는 목록 글
        text = index.read_text(encoding="utf-8")
        if "{{" not in text:
            continue
        for section in SECTIONS:
            text = text.replace("{{%s}}" % section, entries(source, section))
            text = text.replace("{{%s:names}}" % section, entries(source, section, names=True))
        index.write_text(text, encoding="utf-8")
    return out


def main():
    parser = argparse.ArgumentParser(description="source/와 hosts/를 읽어 환경별 꾸러미를 만든다.")
    parser.add_argument("--out", type=Path, default=ROOT / "dist")
    out_root = parser.parse_args().out.resolve()
    hosts = [json.loads(path.read_text(encoding="utf-8")) for path in sorted((ROOT / "hosts").glob("*.json"))]
    for host in hosts:
        for manifest in sorted((ROOT / "source").glob("*/plugin.json")):
            print(build_plugin(manifest.parent, host, hosts, out_root).relative_to(out_root))


if __name__ == "__main__":
    main()
