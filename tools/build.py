"""source/와 hosts/를 읽어 환경별 꾸러미를 만든다.

    python3.14 tools/build.py [--out 폴더]

결과는 <out>/<환경>/<플러그인 이름>/이다. --out을 빼면 저장소의 dist/에 쓴다.
같은 입력이면 같은 결과가 나온다. 만들 폴더를 지우고 다시 쓰므로 몇 번을 돌려도 같다.
"""
import argparse
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKIP = shutil.ignore_patterns("plugin.json", "__pycache__", ".DS_Store")


def dump(data):
    return json.dumps(data, ensure_ascii=False, indent=2) + "\n"


def hooks_config(host):
    hooks = host["hooks"]
    events = {}
    for mode, spec in hooks["events"].items():
        entry = {"hooks": [{"type": "command", "command": hooks["command"].replace("{mode}", mode)}]}
        if "tool" in spec:
            entry = {"matcher": host["tools"][spec["tool"]], **entry}
        events.setdefault(spec["event"], []).append(entry)
    return {"hooks": events}


def build_plugin(source, host, out_root):
    meta = json.loads((source / "plugin.json").read_text(encoding="utf-8"))
    out = out_root / host["host"] / meta["name"]
    shutil.rmtree(out, ignore_errors=True)
    shutil.copytree(source, out, ignore=SKIP, copy_function=shutil.copyfile)

    hooks = host["hooks"]
    files = {
        host["manifest"]["path"]: {key: meta[key] for key in host["manifest"]["fields"]},
        hooks["config"]: hooks_config(host),
        "host.json": {
            "host": host["host"],
            "context_shape": hooks["context_shape"],
            "events": {mode: spec["event"] for mode, spec in hooks["events"].items()},
        },
    }
    for path, data in files.items():
        target = out / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(dump(data), encoding="utf-8")
    return out


def main():
    parser = argparse.ArgumentParser(description="source/와 hosts/를 읽어 환경별 꾸러미를 만든다.")
    parser.add_argument("--out", type=Path, default=ROOT / "dist")
    out_root = parser.parse_args().out.resolve()
    for host_file in sorted((ROOT / "hosts").glob("*.json")):
        host = json.loads(host_file.read_text(encoding="utf-8"))
        for manifest in sorted((ROOT / "source").glob("*/plugin.json")):
            print(build_plugin(manifest.parent, host, out_root).relative_to(out_root))


if __name__ == "__main__":
    main()
