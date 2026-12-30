<h1 align="center">Clonamic Harness v2</h1>

<p align="center">
  <img src="https://img.shields.io/badge/license-MIT-08C?style=flat" alt="라이선스: MIT" />
  <img src="https://img.shields.io/badge/python-3.9%2B-3776AB?style=flat&logo=python&logoColor=white" alt="Python 3.9 이상" />
  <img src="https://img.shields.io/badge/macOS%20%7C%20Linux-4493F8?style=flat" alt="지원 플랫폼: macOS, Linux" />
</p>

<h2 align="center">한국어로 일하는 사람을 위한 코딩 에이전트 하네스</h2>

<p align="center">
  시작할 때 한 번 확인하고, 맡긴 일만 하고, 확인한 것만 끝났다고 말합니다.<br />
  쓰던 코딩 에이전트에 플러그인으로 얹어 씁니다. 지금은 0.4.2입니다.
</p>

<p align="center">
  <a href="#claude-code"><kbd>Claude Code</kbd></a> &nbsp;
  <a href="#antigravity"><kbd>Antigravity</kbd></a> &nbsp;
  <a href="#opencode"><kbd>OpenCode</kbd></a> &nbsp;
  <a href="#codex"><kbd>Codex</kbd></a> &nbsp;
  <a href="#grok-build"><kbd>Grok Build</kbd></a>
</p>

<h3 align="center"><a href="#설치"><ins>설치하기</ins></a> &nbsp;·&nbsp; <a href="#플레이북"><ins>플레이북 보기</ins></a> &nbsp;·&nbsp; <a href="CHANGELOG.md"><ins>변경 기록</ins></a></h3>

---

## 설치

`python3` 3.9 이상이 필요하고 외부 패키지는 쓰지 않습니다. Windows에서는 확인하지 않았습니다.

### Claude Code

```bash
claude plugin marketplace add clonamic/harness-v2
claude plugin install clonamic-harness-common@clonamic-harness
claude plugin install clonamic-harness-coding@clonamic-harness
```

### 다른 환경

저장소를 먼저 받고, 그 폴더 안에서 환경에 맞는 명령을 실행합니다.

```bash
git clone https://github.com/clonamic/harness-v2.git
cd harness-v2
```

#### Antigravity

```bash
agy plugin install "$PWD/dist/agy/clonamic-harness-common"
agy plugin install "$PWD/dist/agy/clonamic-harness-coding"
```

#### OpenCode

```bash
mkdir -p ~/.config/opencode/plugins
cp -R dist/opencode/clonamic-harness-common ~/.config/opencode/plugins/
cp -R dist/opencode/clonamic-harness-coding ~/.config/opencode/plugins/
```

#### Codex

설치한 뒤 `codex`에서 `/hooks`를 열어 훅을 신뢰해야 동작합니다. 설치와 훅 신뢰까지 확인했고, 실제 세션 동작은 아직 확인하지 않았습니다.

```bash
codex plugin marketplace add "$PWD"
codex plugin add clonamic-harness-common@clonamic-harness
codex plugin add clonamic-harness-coding@clonamic-harness
```

#### Grok Build

답변을 마칠 때의 검사, 질문 카드 검사, 스킬만 동작합니다. 공통 규칙 자동 적용과 `clonamic-mode`는 아직 지원하지 않습니다. 꾸러미 형식만 검증했습니다.

```bash
grok plugin install "$PWD/dist/grok-build/clonamic-harness-common" --trust
grok plugin install "$PWD/dist/grok-build/clonamic-harness-coding" --trust
```

### 설치 확인

새 세션에서 "지금 따르는 clonamic 규칙의 제목을 대 봐"라고 물었을 때 제목 네 개가 나오면 됩니다.

<details>
<summary>갱신과 제거</summary>

| 환경 | 갱신 | 제거 |
|---|---|---|
| Claude Code | `claude plugin marketplace update clonamic-harness`를 실행한 뒤 플러그인마다 `claude plugin update <플러그인>@clonamic-harness` | `claude plugin uninstall <플러그인>@clonamic-harness` |
| Antigravity | `git pull` 뒤 설치 명령을 다시 실행 | `agy plugin uninstall <플러그인>` |
| OpenCode | `git pull` 뒤 두 폴더를 지우고 다시 복사 | `~/.config/opencode/plugins/`에서 두 폴더를 삭제 |
| Codex | `git pull` 뒤 제거하고 다시 설치한 다음 훅을 다시 신뢰 | `codex plugin remove <플러그인>@clonamic-harness` |
| Grok Build | `git pull` 뒤 제거하고 다시 설치 | `grok plugin uninstall <플러그인>` |

`<플러그인>`은 `clonamic-harness-common`과 `clonamic-harness-coding`입니다.

</details>

---

## 플러그인과 스킬

플러그인 2개에 스킬 6개가 들어 있습니다.

<table>
<tr>
<td width="50%" valign="top">

### clonamic-harness-common

어디서나 쓰는 공통 규칙입니다. 설치하면 항상 켜집니다.

의도 확인, 멈출 곳, 항목 대조, 보고 방식, 한국어 유지, 모델 배정을 맡습니다.

</td>
<td width="50%" valign="top">

### clonamic-harness-coding

코딩 작업용 [플레이북 21개](#플레이북), [방법 32개](source/coding/methods), [원칙 24개](#원칙)입니다.

`clonamic-mode on`을 입력한 세션에서만 켜지고, 필요한 글만 그때 읽습니다.

</td>
</tr>
</table>

| 스킬 | 플러그인 | 하는 일 |
|---|---|---|
| `clonamic-harness-intent` | common | 큰 요청이면 요청, 이해, 할 일, 하지 않을 일, 가정을 다섯 줄로 보여 주고 한 번 확인받습니다. |
| `clonamic-harness-grill` | common | 새로 만드는 일에서 나중에 되돌리기 어려운 결정만 골라 묻습니다. "캐물어 줘"라고 하면 더 깊게 묻습니다. |
| `clonamic-harness-report` | common | 할 일을 하나씩 대조한 뒤 결론부터 보고합니다. |
| `clonamic-harness-grades` | common | 정해 둔 등급에 맞춰 하위 에이전트의 모델과 추론 강도를 고릅니다. |
| `clonamic-mode-setting` | common | 등급과 모델을 바꾸는 설정 화면을 엽니다. 직접 입력할 때만 실행됩니다. |
| `clonamic-mode` | coding | 코딩 하네스를 세션마다 켜고 끕니다. 직접 입력할 때만 실행됩니다. |

코딩 하네스는 환경마다 이렇게 켭니다. 다음 줄에 요청을 이어 써도 됩니다.

| 환경 | 켜는 명령 |
|---|---|
| Claude Code, OpenCode | `/clonamic-mode on` |
| Antigravity | `/clonamic-harness-coding:clonamic-mode on` |
| Codex | `$clonamic-harness-coding:clonamic-mode on` |

---

## 플레이북

작업 종류마다 밟을 순서를 적은 글이며, 모두 21개입니다. 요청에 맞는 것을 에이전트가 골라 엽니다.

### 만들기 (5개)

| 플레이북 | 이럴 때 |
|---|---|
| [기능 추가](source/coding/playbooks/feature.md) | 목표와 방법이 정해진 새 동작을 만들 때 |
| [리팩터링](source/coding/playbooks/refactoring.md) | 동작은 그대로 두고 구조만 바꿀 때 |
| [시제품](source/coding/playbooks/prototype.md) | 버릴 코드로 먼저 돌려 봐야 답이 나올 때 |
| [화면 동일성](source/coding/playbooks/visual-parity.md) | UI를 옮기거나 다시 쓰되 화면은 똑같아야 할 때 |
| [스킬 작성](source/coding/playbooks/authoring-a-skill.md) | 에이전트가 읽을 스킬을 만들거나 고칠 때 |

### 고치기와 진단 (5개)

| 플레이북 | 이럴 때 |
|---|---|
| [버그 수정](source/coding/playbooks/bug-fix.md) | 고장 났거나 전과 다르게 동작할 때 |
| [성능 문제](source/coding/playbooks/perf-issue.md) | 느리거나 무거운 곳을 전후 수치로 고칠 때 |
| [지표 끌어올리기](source/coding/playbooks/hillclimb.md) | 수치 하나를 목표까지 여러 번 개선할 때 |
| [실행 중 진단](source/coding/playbooks/runtime-forensics.md) | 지금 돌고 있는 프로세스가 이상한데 원인을 모를 때 |
| [기록 파일 진단](source/coding/playbooks/trace-forensics.md) | 프로파일이나 힙 스냅샷이 이미 있고 해석이 필요할 때 |

### 조사와 계획 (3개)

| 플레이북 | 이럴 때 |
|---|---|
| [조사](source/coding/playbooks/investigation.md) | 코드를 고치지 않고 근거 있는 답만 필요할 때 |
| [여러 단계 계획](source/coding/playbooks/multi-phase-plan.md) | 여러 단계나 PR로 나눌 변경의 계획서가 필요할 때 |
| [블라인드 평가](source/coding/playbooks/eval.md) | 프롬프트, 규칙, 모델을 바꾼 효과를 견줄 때 |

### PR (3개)

| 플레이북 | 이럴 때 |
|---|---|
| [PR 열기](source/coding/playbooks/opening-a-pr.md) | 검증을 마친 변경을 리뷰하기 쉽게 올릴 때 |
| [PR 지켜보기](source/coding/playbooks/babysit.md) | 열린 PR의 리뷰와 검사를 합칠 수 있는 상태까지 챙길 때 |
| [PR 합치기](source/coding/playbooks/merging-a-pr.md) | 검증한 PR을 순서대로 합칠 때 |

### 긴 작업과 세션 (5개)

| 플레이북 | 이럴 때 |
|---|---|
| [자율 실행](source/coding/playbooks/autonomous-run.md) | 정한 조건이 만족될 때까지 반복해야 할 때 |
| [여러 세션 운영](source/coding/playbooks/multi-session-run.md) | 여러 세션에 나눠 맡기고 검토를 거쳐 합칠 때 |
| [세션 이어받기](source/coding/playbooks/session-pickup.md) | 앞선 세션이나 인계 문서에서 일을 이어 갈 때 |
| [안전하게 멈추기](source/coding/playbooks/pause-safely.md) | 도중에 멈추고 나중에 이어 갈 기록을 남길 때 |
| [워크트리 정리](source/coding/playbooks/worktree-cleanup.md) | 쌓인 git 워크트리를 확인하고 지울 때 |

---

## 원칙

- **사용자 지시가 먼저입니다.** 시킨 일을 막지 않고, 시키지 않은 일은 하지 않습니다.
- **확인은 시작할 때 한 번입니다.** 그 뒤로는 해석이 갈릴 때, 방향이 바뀔 때, 되돌릴 수 없는 일을 앞뒀을 때만 멈춥니다.
- **확인한 것만 끝났다고 말합니다.** 코드를 고쳤으면 마지막 변경 뒤에 전체 테스트를 돌리고, 확인하지 못한 것은 그렇다고 적습니다.
- **결론부터 한국어로 보고합니다.** 결론과 사용자가 할 일을 첫 문단에 적습니다.

코딩 하네스를 켜면 [코딩 원칙 24개](source/coding/principles)를 함께 씁니다.

| 묶음 | 개수 | 원칙 |
|---|---|---|
| 핵심 | 10 | 전제부터 시험한다 · 도구를 만들어서 한다 · 설계안을 여럿 만들어 견준다 · 쓰는 사람의 경험을 먼저 둔다 · 자료 구조를 먼저 정한다 · 가장 작은 변경으로 푼다 · 읽는 부담을 줄인다 · 목표 상태로 곧장 간다 · 처음부터 있던 요구처럼 다시 설계한다 · 더하기 전에 뺀다 |
| 구조 | 6 | 경계에서 검사하고 안은 믿는다 · 몇 번을 돌려도 같게 만든다 · 부르는 곳을 옮기고 옛 API를 지운다 · 도메인을 구조에 담는다 · 공유 상태는 줄 세우기 전에 나눈다 · 잘못된 상태를 타입으로 막는다 |
| 검증 | 5 | 숫자를 설명한다 · 뿌리 원인을 고친다 · 진짜로 되는지 확인한다 · 확인할 수 있는 단위로 나눠서 간다 · 구현이 아니라 동작을 테스트한다 |
| 위임 | 2 | 문맥을 아낀다 · 사람을 기다리며 멈추지 않는다 |
| 메타 | 1 | 교훈은 구조에 새긴다 |

---

## 라이선스

[MIT 라이선스](LICENSE)입니다. [pstack](https://github.com/cursor/plugins/tree/main/pstack)과 [mattpocock/skills](https://github.com/mattpocock/skills)를 바탕으로 재구성했으며, 두 원본의 고지는 [NOTICE](NOTICE)에 있습니다.
