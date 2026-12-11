# clonamic harness v2

pstack을 참고해 완전히 새로 구성하는 clonamic 하네스 v2.

AI 에이전트와 봇이 내가 원하는 방식으로 일하게 하는 작업 규칙 묶음이다. 형식은 플러그인이고, 한국어로 일하는 사람에게 맞췄다. 지금은 개발 중이다. 설계는 끝났고 진행 단계는 아래 "지금 상태"에 적는다.

## 왜 만들었나

v1을 오래 쓰면서 불편이 쌓였다.

- 쓰기 전에 매번 명세서를 승인해야 해서 확인이 너무 많았다.
- 보고가 양식에 묶여 읽기 어려웠다. 양식 낱말과 검증 기록이 암호처럼 보였다.
- 영어로 쓰인 스킬은 한국어 출력이 어색했고, 세션이 길어지면 한국어 보고가 풀렸다.
- 스킬 본문에 모델 이름이 박혀 있어서 모델이 바뀔 때마다 낡았다.

참고한 두 플러그인은 잘하는 일이 다르다. pstack은 이미 있는 프로젝트를 고치고 다듬는 일을 잘하고, mattpocock/skills는 만들기 전에 깊게 캐묻고 설계하는 일을 잘한다. v2는 두 쪽의 장점을 가져오고, v1에서 좋았던 것(의도 확인, 항목 대조, 환경 보존)을 남겨서 내 방식으로 다시 짠 것이다.

## 구성

플러그인이 둘이다.

| 플러그인 | 하는 일 | 켜지는 방식 |
|---|---|---|
| `clonamic-harness-common` | 어디서나 쓰는 공통 규칙. 의도 확인, 멈추는 곳, 항목 대조, 보고, 한국어 출력, 등급과 모델 매핑 | 설치하면 항상 켜진다 |
| `clonamic-harness-coding` | 코딩 작업용. pstack의 원칙과 플레이북, mattpocock의 캐묻기와 설계를 옮겨 다시 쓴 것. 원칙 24편, 플레이북 20편, 방법 32편 | `clonamic-mode on`으로 세션마다 켠다 |

- 봇(오픈클로, 오르카봇, Dots)에는 common만 쓴다.
- 사용자가 직접 치는 명령은 둘이다. `clonamic-mode`는 coding을 켜고 끄고, `clonamic-mode-setting`은 등급과 모델 매핑을 고치는 화면을 연다.
- 켜면서 바로 시킬 수 있다. 첫 줄에 `clonamic-mode on`만 쓰고 그 아래 줄부터 요청을 쓴다.
- 켜면 얇은 색인(약 7KB)만 읽는다. 색인에는 규칙, 들어가는 곳 표, 원칙의 이름이 있고, 플레이북과 방법은 표와 목록 글(`PLAYBOOKS.md`, `METHODS.md`, `PRINCIPLES.md`)로 필요할 때 찾아 연다.
- 켜지 않은 세션에서 코드를 고치면 답 끝에 "코딩 하네스(clonamic-mode)는 꺼져 있습니다" 한 줄이 세션에 한 번 붙는다. Claude Code에서 확인했고, Codex는 꾸러미에 넣었지만 실제 세션으로는 아직 보지 못했다.
- 나머지는 외울 필요가 없다. AI가 상황에 맞는 것을 골라 쓴다.

## 일하는 방식

1. **시작할 때 의도 줄을 보여 준다.** 요청, 이해, 할 일, 하지 않을 일, 가정을 다섯 줄로 적는다. 고칠 파일이 둘 이상인 큰 쓰기 작업이면 "승인" 한 번을 받고 시작하고, 파일 하나만 고치는 작은 수정과 읽기는 바로 시작한다.
2. **진행 중에는 묻지 않는다.** 스스로 정한 것은 기록해 두었다가 끝에 알린다.
3. **멈추는 곳은 셋뿐이다.** 요청을 읽는 법이 갈릴 때, 진행 중에 방향이 바뀔 때, 되돌릴 수 없는 일 앞에서다.
4. **끝나면 항목을 대조하고 보고한다.** 할 일을 하나씩 대조해서 빠진 것이 없는지 확인한다. 보고는 결론부터 평문으로 쓰고, 직접 돌려 확인한 것과 읽고 추론한 것을 가른다.

무엇을 만들지 흐린 요청은 캐묻기로 시작한다. 기본은 뒤엎을 결정만 묻고, "캐물어 줘"처럼 직접 청하면 결정의 가지를 모두 돈다. 한 번에 끝나지 않을 큰 기능은 명세 한 편과 세로 조각 목록을 문서 폴더에 쓰고 조각마다 만든다.

## 등급

구독 수준에 맞춰 자리마다 어떤 모델을 쓸지 미리 정해 둔 것이다. 기본은 `harness-std`다.

| 등급 | 깊은 설계 | 설계 | 깊은 작업 | 작업 | 문서·대량 반복 |
|---|---|---|---|---|---|
| `harness-max` | `model-max` | `model-max` | `model-max` | `model-high` | `model-high` |
| `harness-high` | `model-max` | `model-max` | `model-high` | `model-high` | `model-std` |
| `harness-std` | `model-max` | `model-high` | `model-high` | `model-std` | `model-lite` |
| `harness-lite` | `model-high` | `model-std` | `model-std` | `model-std` | `model-lite` |

`model-max`부터 `model-lite`까지는 공통 이름이다. Claude에서는 fable, opus, sonnet, haiku에 대응한다. 어느 칸이든 사용자가 바꿀 수 있다.

## 지원 환경

Claude Code, Codex, Grok Build(옛 Cursor), Antigravity(agy)다. 설치하는 법은 [설치](docs/설치.md)에, 환경마다 다른 점과 실제로 확인한 결과는 [환경 대응](docs/환경-대응.md)에 있다.

| 환경 | 되는 것 | 확인 |
|---|---|---|
| Claude Code | 전부 | 실제 세션 |
| Antigravity | 전부. 하위 에이전트에 강도는 못 넘긴다. 꺼진 세션의 알림은 없다 | 실제 세션 |
| Codex | 전부. 훅은 사용자가 신뢰해야 돈다 | 설치와 스킬 목록까지. 훅은 한도가 풀린 뒤 본다 |
| Grok Build | 끝 검사, 질문 카드 검사, 스킬. 상시 글과 `clonamic-mode`, 꺼진 세션의 알림은 아직 전달되지 않는다 | 형식 검증까지 |

## 지금 상태

- [x] 설계
- [x] 1단계: common의 최소 묶음과 Claude Code 꾸러미
- [x] 2단계: coding (색인, pstack 원칙과 플레이북 옮기기, 등급 적용)
- [x] 3단계: 설정 파일, 채팅으로 고치기, 설정 화면
- [x] 4단계: 다른 세 환경의 꾸러미와 동작 확인 (Codex와 Grok Build의 실제 세션 확인은 계정 한도가 풀리면 한다)
- [x] 5단계: 시험 사례
- [ ] 6단계: v1에서 v2로 전환 (Claude Code와 agy는 2026-12-09에 옮겼다. Codex와 Grok Build가 남았다)

## 만들고 검사하기

```bash
python3.14 tools/build.py    # source/와 hosts/에서 dist/의 꾸러미를 만든다
python3.14 checks/run.py     # 검사를 돌린다
python3.14 checks/cases.py   # 시험 사례를 실제 세션으로 잰다(모델을 부른다)
claude -p --setting-sources project,local --plugin-dir dist/claude-code/clonamic-harness-common "..."
```

마지막 줄은 설치하지 않고 한 세션에만 불러 써 보는 방법이다. 사용자 설정을 빼고 띄우므로 v1 규칙이 섞이지 않는다.

## 문서

| 문서 | 내용 |
|---|---|
| [철학](docs/철학.md) | 겪은 문제, 풀려는 문제, 설계 철학 |
| [결정 기록](docs/결정-기록.md) | 결정마다 이유와 버린 대안, 생각이 바뀐 곳 |
| [설계](docs/설계.md) | 구조, 규약, 등급, 단계, 설정, 꾸러미 |
| [환경 대응](docs/환경-대응.md) | 환경별 차이와 실제 세션으로 확인한 결과 |
| [설치](docs/설치.md) | 환경마다 설치하고 지우는 법, 지운 뒤 남는 것 |
| [시험 사례](docs/시험-사례.md) | 겪은 문제마다 실제 세션으로 재는 사례, 기준선, 재고 나서 고친 것 |
| [글 쓰기 규칙](docs/글-쓰기-규칙.md) | coding의 글을 쓰는 규칙과, 어느 글이 어디서 왔는지 |

## 라이선스와 참고한 것

MIT 라이선스다. 전문은 [LICENSE](LICENSE)에 있다.

이 하네스는 아래 두 저작물을 바탕으로 한다. 둘 다 MIT 라이선스다.

- [pstack](https://github.com/cursor/plugins/tree/main/pstack) (Lauren Tan, MIT). 코딩 플러그인의 바탕이다.
- [mattpocock/skills](https://github.com/mattpocock/skills) (Matt Pocock, MIT)

코딩 플러그인의 글은 pstack(Lauren Tan, MIT)의 글을 옮겨 고쳐 쓰고 이 하네스의 규칙을 넣어 재구성했다. 방법 열한 편과 캐묻기 스킬은 mattpocock/skills(Matt Pocock, MIT)의 글을 같은 방식으로 옮겼다. 전체 구조와 공통 플러그인의 나머지는 새로 만들었다.

두 원본의 저작권 고지와 허가문은 [NOTICE](NOTICE)에 있고, 빌드가 `LICENSE`와 함께 꾸러미마다 넣는다. 글마다의 출처와 원본과 같은 문장의 수는 [글 쓰기 규칙](docs/글-쓰기-규칙.md) 7장에 있다.
