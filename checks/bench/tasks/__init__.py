"""과제 목록. 과제 하나가 모듈 하나다.

모듈마다 갖는 것: NAME, TITLE, SAY(사용자의 첫 말), MATT(mattpocock-skills 구성에서 앞에 붙일 명령),
NOTES(가짜 사용자가 아는 것. "adds"가 참인 메모는 요청에 없던 일을 더하는 것이라 그 주제를 직접 물었을 때만 답한다), MAX_REPLIES(되묻기에 답하는 횟수의 상한), BASE_TESTS(시작할 때의 테스트 수),
grade(g)(숨긴 채점), SAMPLES(채점기 자기 검사에 쓰는 손으로 만든 풀이). setup(project)은 있으면 시작 전에 부른다.
TURN_TIMEOUT(한 턴의 제한 시간, 초)과 UNTOUCHABLE(시키지 않은 파일)은 있으면 쓴다.
PROJECT(시험 프로젝트 폴더)가 있으면 그 프로젝트를 쓰고, 없으면 곳간(project/)이다. darak_run은 다락(project2/)을 쓰는 과제의 도구라 과제가 아니다.

저장소 밖의 과제: add_from(폴더)가 그 폴더의 *.py(이름이 _로 시작하는 것은 빼고)를 과제로 더한다. 그 폴더는 import 경로에 들어가서, 과제끼리 함께 쓰는 모듈을 둘 수 있다.
밖에서 온 과제는 OUTSIDE가 참이고 --task로 고를 때만 돈다. 다른 프로젝트의 끝난 과제를 다시 풀게 하는 과제는 공용 도구 redo_run을 쓰고,
available()(재료가 없으면 그 까닭), place(폴더)(세션의 프로젝트를 놓는다), session_env(프로젝트), SANDBOX_WRITE, sample_dirs(손풀이, 임시 폴더)(손풀이의 시작과 끝),
self_check(), FOLDER, OPT_IN을 갖는다.
"""
import importlib.util
import sys
from pathlib import Path

from tasks import bug, bug2, feature, items, refactor, returns, review, review2, scratch, scratch2

ALL = {module.NAME: module for module in (feature, bug, refactor, items, scratch, review, returns, bug2, review2, scratch2)}


def add_from(folder):
    """저장소 밖의 과제 폴더를 읽어 ALL에 더한다. 더한 과제 이름의 목록."""
    folder = Path(folder).expanduser().resolve()
    if not folder.is_dir():
        raise SystemExit(f"밖의 과제 폴더가 없다: {folder}")
    if str(folder) not in sys.path:
        sys.path.insert(0, str(folder))
    added = []
    for path in sorted(folder.glob("*.py")):
        if path.name.startswith("_"):
            continue
        spec = importlib.util.spec_from_file_location(f"outside_{path.stem}", path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        if module.NAME in ALL:
            raise SystemExit(f"과제 이름이 겹친다: {module.NAME} ({path})")
        module.OUTSIDE = True
        ALL[module.NAME] = module
        added.append(module.NAME)
    return added
