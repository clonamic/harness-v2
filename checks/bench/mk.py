"""손풀이(자기 검사에 쓰는 정답과 오답)를 만드는 도구.

    python3.14 checks/bench/mk.py new <과제> <이름>      # 과제의 처음 상태를 git 사본으로 만든다. 그 사본을 고친다
    python3.14 checks/bench/mk.py apply <과제> <이름>    # 처음 상태에 지금의 손풀이를 입힌 사본을 만든다. 프로젝트를 고친 뒤 손풀이를 다시 만들 때 쓴다
    python3.14 checks/bench/mk.py save <과제> <이름>     # 사본의 변경을 tasks/patches/<과제>/<이름>.patch로 저장한다

사본은 저장소 밖에 둔다. 기본은 임시 폴더의 gogan-sol/<과제>-<이름>이고 --sol이나 BENCH_SOL로 바꾼다.
검토 과제의 change.patch는 따로 만든다(README의 "손풀이" 절).
"""
import argparse
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(HERE))

import grading  # noqa: E402
import tasks  # noqa: E402


def git(root, *args):
    env = {"PATH": os.environ["PATH"], "HOME": os.environ["HOME"], "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"}
    command = ["git", "-c", "user.name=dev", "-c", "user.email=dev@example.invalid", "-C", str(root), *args]
    return subprocess.run(command, env=env, check=True, capture_output=True, text=True).stdout


def fresh(task, root):
    """과제의 처음 상태를 root에 만들고 시작 커밋을 남긴다. 실행기가 세션에게 주는 것과 같은 상태다."""
    if root.exists():
        shutil.rmtree(root)
    grading.copy_project(grading.project_of(tasks.ALL[task]), root)
    module = tasks.ALL[task]
    if hasattr(module, "setup"):
        module.setup(root)
    if not (root / ".git").exists():
        git(root, "init", "-q", "-b", "main")
        git(root, "add", "-A")
        git(root, "commit", "-q", "-m", "start")


def main():
    parser = argparse.ArgumentParser(description="손풀이를 만든다")
    parser.add_argument("verb", choices=("new", "apply", "save"))
    parser.add_argument("task", choices=list(tasks.ALL))
    parser.add_argument("name", help="손풀이 이름. 패치 파일 이름이 된다")
    parser.add_argument("--sol", type=Path, default=Path(os.environ.get("BENCH_SOL") or Path(tempfile.gettempdir()) / "gogan-sol"), help="사본을 둘 폴더 (저장소 밖)")
    options = parser.parse_args()
    sol = options.sol.expanduser().resolve()
    if sol == ROOT or ROOT in sol.parents:
        parser.error("--sol은 저장소 밖이어야 한다")
    root = sol / f"{options.task}-{options.name}"
    patch = HERE / "tasks" / "patches" / options.task / f"{options.name}.patch"
    if options.verb in ("new", "apply"):
        fresh(options.task, root)
        if options.verb == "apply":
            git(root, "apply", str(patch))
        print(root)
        return 0
    if not root.is_dir():
        parser.error(f"사본이 없다: {root} (먼저 new나 apply)")
    git(root, "add", "-A")
    text = git(root, "diff", "--cached", "--binary", "HEAD")
    git(root, "reset", "-q")
    patch.parent.mkdir(parents=True, exist_ok=True)
    patch.write_text(text, encoding="utf-8")
    print(f"{patch.relative_to(ROOT)}: {len(text.splitlines())}줄")
    return 0


if __name__ == "__main__":
    sys.exit(main())
