"""지금 매핑. 자리마다 이 환경에서 어떤 모델과 추론 강도가 되는지 보여 준다.

    python3 -I scripts/mapping.py [--grade harness-high]

등급은 --grade(세션 등급), 설정 파일의 grade, 기본값 순으로 정한다.
설정 파일은 <하네스 집>/harness.json이다. 하네스 집은 CLONAMIC_HARNESS_HOME, 없으면 ~/.clonamic이다.
읽기만 한다. 설정을 쓰지 않는다.
"""
import argparse
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]  # 꾸러미 폴더
HOME = Path(os.environ.get("CLONAMIC_HARNESS_HOME") or Path.home() / ".clonamic")


def load(path):
    return json.loads(path.read_bytes())


def pick_grade(asked, table):
    """(등급, 그 등급이 어디서 왔는지)를 돌려준다."""

    def known(name):
        name = "harness-" + str(name).removeprefix("harness-")
        return name if name in table["grades"] else None

    if asked:
        if not known(asked):
            raise SystemExit(f"모르는 등급이다: {asked}. 쓸 수 있는 등급: {', '.join(table['grades'])}")
        return known(asked), "세션 등급"
    try:
        saved = load(HOME / "harness.json").get("grade")
    except FileNotFoundError:
        return table["default"], "기본값. 설정 파일이 없다"
    except (ValueError, OSError, AttributeError):
        return table["default"], "기본값. 설정 파일을 읽지 못했다"
    if known(saved):
        return known(saved), "설정 파일"
    return table["default"], "기본값. 설정 파일에 등급이 없거나 모르는 등급이다"


def mapping(asked=None):
    table = load(ROOT / "grades.json")
    try:
        host = load(ROOT / "host.json")
    except FileNotFoundError:  # 꾸러미 밖에서 돌리면 공통 이름만 보여 준다
        host = {}
    grade, source = pick_grade(asked, table)

    def cell(name, values):
        return f"{name} → {values[name]}" if name in values else name

    lines = [
        f"등급: {grade} ({source})",
        f"환경: {host.get('host', '알 수 없음. 공통 이름만 보여 준다')}",
        "",
        "| 자리 | 맡는 일 | 모델 | 강도 |",
        "|---|---|---|---|",
    ]
    for slot, model in zip(table["slots"], table["grades"][grade], strict=True):
        model, effort = cell(model, host.get("models", {})), cell(slot["effort"], host.get("effort", {}))
        lines.append(f"| {slot['name']} | {slot['role']} | {model} | {effort} |")
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="자리마다 지금 어떤 모델과 강도가 되는지 보여 준다.")
    parser.add_argument("--grade", help="세션 등급. harness-max, harness-high, harness-std, harness-lite")
    sys.stdout.buffer.write(mapping(parser.parse_args().grade).encode("utf-8"))
