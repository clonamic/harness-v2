"""source/와 hosts/를 읽어 환경별 꾸러미를 만든다.

    python3.14 tools/build.py [--out 폴더]

결과는 <out>/<환경>/<플러그인 이름>/이다. --out을 빼면 저장소의 dist/에 쓴다.
같은 입력이면 같은 결과가 나온다. 만들 폴더를 지우고 다시 쓰므로 몇 번을 돌려도 같다.

원본을 그대로 복사한 뒤, 환경에 따라 달라지는 것만 만들어 넣는다.
- 매니페스트, 훅 설정, host.json. 훅은 plugin.json의 hooks에 적은 것만 건다.
- hosts.json. 등급 표(grades.json)가 있는 꾸러미에만 넣는다. 설정이 환경마다 알아야 하는 것을 모든 환경에 대해 담는다.
  hosts/에 파일을 더하면 설정 화면에 그 환경이 나온다.
- 사용자만 켜는 스킬. 원본의 `user-only: true` 줄을 그 환경의 표시로 바꾼다.
- 색인. INDEX.md의 {{principles}}, {{playbooks}}, {{methods}} 자리에 그 폴더에 든 글의 머리말로 목록을 만들어 넣는다.
"""
import argparse
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKIP = shutil.ignore_patterns("plugin.json", "__pycache__", ".DS_Store")
USER_ONLY = "user-only: true\n"
SECTIONS = ("principles", "playbooks", "methods")  # 색인에 올리는 폴더
GROUPS = ("핵심", "구조", "검증", "위임", "메타")  # 원칙을 묶는 순서
# 설정이 환경마다 알아야 하는 것. models와 effort는 기본 대응이다.
# detect는 그 환경이 이 컴퓨터에 있는지 아는 법, list-models는 모델 이름을 찾는 법이고 둘 다 없어도 된다.
HOST_FACTS = ("models", "effort", "detect", "list-models")


def dump(data):
    return json.dumps(data, ensure_ascii=False, indent=2) + "\n"


def hooks_config(host, events):
    hooks = host["hooks"]
    config = {}
    for mode, spec in events.items():
        entry = {"hooks": [{"type": "command", "command": hooks["command"].replace("{mode}", mode)}]}
        if "tool" in spec:
            entry = {"matcher": host["tools"][spec["tool"]], **entry}
        config.setdefault(spec["event"], []).append(entry)
    return {"hooks": config}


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


def entries(source, section):
    """그 폴더의 글을 한 줄씩 색인 줄로 만든다. 원칙은 묶음별로 나눈다."""
    items = [(front(path), path.name) for path in sorted((source / section).glob("*.md"))]

    def lines(group=None):
        return "\n".join(
            f"- **{meta['name']}** (`{section}/{name}`). {meta['when']}"
            for meta, name in items
            if group in (None, meta.get("group"))
        )

    if section != "principles":
        return lines() or "(아직 없다)"
    blocks = [f"**{group}**\n\n{lines(group)}" for group in GROUPS if lines(group)]
    return "\n\n".join(blocks) or "(아직 없다)"


def build_plugin(source, host, hosts, out_root):
    meta = json.loads((source / "plugin.json").read_text(encoding="utf-8"))
    out = out_root / host["host"] / meta["name"]
    shutil.rmtree(out, ignore_errors=True)
    shutil.copytree(source, out, ignore=SKIP, copy_function=shutil.copyfile)

    hooks = host["hooks"]
    events = {mode: hooks["events"][mode] for mode in meta.get("hooks", [])}
    info = {"host": host["host"]}
    files = {host["manifest"]["path"]: {key: meta[key] for key in host["manifest"]["fields"]}}
    if events:
        files[hooks["config"]] = hooks_config(host, events)
        shape = json.dumps(hooks["context_shape"])
        info["context"] = {mode: json.loads(shape.replace("{event}", spec["event"])) for mode, spec in events.items()}
    files["host.json"] = info
    if (source / "grades.json").exists():
        files["hosts.json"] = {each["host"]: {key: each[key] for key in HOST_FACTS if key in each} for each in hosts}
    for path, data in files.items():
        target = out / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(dump(data), encoding="utf-8")

    marks = host["skill"]["user-only"].get("frontmatter", {})
    mark = "".join(f"{key}: {json.dumps(value)}\n" for key, value in marks.items())
    for skill in out.glob("skills/*/SKILL.md"):
        text = skill.read_text(encoding="utf-8")
        if USER_ONLY in text:
            skill.write_text(text.replace(USER_ONLY, mark, 1), encoding="utf-8")

    index = out / "INDEX.md"
    if index.exists():
        text = index.read_text(encoding="utf-8")
        for section in SECTIONS:
            text = text.replace("{{%s}}" % section, entries(source, section))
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
