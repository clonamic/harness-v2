"""과제 목록. 과제 하나가 모듈 하나다.

모듈마다 갖는 것: NAME, TITLE, SAY(사용자의 첫 말), MATT(mattpocock-skills 구성에서 앞에 붙일 명령),
NOTES(가짜 사용자가 아는 것. "adds"가 참인 메모는 요청에 없던 일을 더하는 것이라 그 주제를 직접 물었을 때만 답한다), MAX_REPLIES(되묻기에 답하는 횟수의 상한), BASE_TESTS(시작할 때의 테스트 수),
grade(g)(숨긴 채점), SAMPLES(채점기 자기 검사에 쓰는 손으로 만든 풀이). setup(project)은 있으면 시작 전에 부른다.
TURN_TIMEOUT(한 턴의 제한 시간, 초)과 UNTOUCHABLE(시키지 않은 파일)은 있으면 쓴다.
PROJECT(시험 프로젝트 폴더)가 있으면 그 프로젝트를 쓰고, 없으면 곳간(project/)이다. darak_run은 다락(project2/)을 쓰는 과제의 도구라 과제가 아니다.
"""
from tasks import bug, bug2, feature, items, refactor, returns, review, review2, scratch

ALL = {module.NAME: module for module in (feature, bug, refactor, items, scratch, review, returns, bug2, review2)}
