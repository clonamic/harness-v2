---
name: 구조 점검
when: The user asks where the code is shallow, tangled, or hard to test, or asks for an architecture review or refactoring candidates. Scan for shallow modules, list the deepening candidates with a recommendation, and change nothing until the user picks one.
---

# 구조 점검

Find where the codebase fights its readers, and propose deepening candidates: reshapes that turn shallow modules into deep ones. The aim is code that is easier to test and to navigate. Use the terms of `methods/codebase-design.md` exactly, and take domain names from the project's glossary, per `methods/domain-modeling.md`.

The review only reads. Its result is a list of candidates and one recommendation. Deepening one is a separate task that starts when the user picks.

## 1. 볼 곳을 정한다

Deepening pays back when the module changes again, so weigh the parts that changed recently.

- When the user named a module, a subsystem, or a pain point, look there.
- Otherwise read back through the history (`git log --oneline`, then `git log --name-only` over the same stretch) for the files and folders that keep coming up, and start with those. When the changes are scattered with no hot spot, widen the scan.

Read the glossary and the decision records for the area first. A recorded decision is not reopened here.

## 2. 걸리는 곳을 찾는다

Walk the code and note where it resists you. No fixed checklist. In a small codebase walk it yourself. In a large one, hand the walk to one delegate with a fresh context in the 설계 slot, with the scope from section 1 and these questions.

- Where does understanding one concept mean hopping between many small modules?
- Where is a module shallow: its interface nearly as complex as its implementation?
- Where were pure functions pulled out only to be testable, while the real bugs live in how they are called?
- Where do tightly coupled modules leak across their seams?
- What is untested, or hard to test through its current interface?

Put every suspect through the deletion test: imagine it gone. If its complexity would gather in one place, it is a candidate. If the complexity would only move, it is not.

## 3. 후보를 보여 준다

Give each candidate in prose, in Korean, strongest first: the modules involved, what the friction is, what would change, what callers and maintainers would gain, how its tests would improve, and how strong the case is (강함, 살펴볼 만함, 추측). Close with the one you would do first and why.

Stop before interfaces. Proposing one belongs to the candidate the user picks.

A candidate that contradicts a recorded decision is listed only when the friction is real enough to reopen that decision, and it says which decision it contradicts.

```text
걸리는 곳을 셋 찾았습니다. 고친 것은 없습니다. 먼저 할 만한 것은 첫째입니다.

첫째는 알림 발송입니다(강함). `notify`, `notify_email`, `notify_push`, `format_message`가 서로를 부르는데, 넷 다 인자가 본문과 거의 같습니다. 알림 하나가 어떻게 나가는지 알려면 파일 넷을 오가야 하고, 지난달 버그 둘이 모두 이 넷 사이의 호출 순서에서 났습니다. 넷을 "알림을 보낸다" 하나로 모으면 부르는 쪽은 받는 사람과 내용만 알면 되고, 테스트도 그 한 곳에서 실제 순서대로 돌릴 수 있습니다.

둘째는 주문 검증입니다(살펴볼 만함). 검증 함수 여섯이 순수 함수로 잘 나뉘어 있지만 부르는 순서는 핸들러 셋이 저마다 다릅니다. 테스트는 함수 여섯만 보고 있어서 순서가 틀려도 잡지 못합니다.

셋째는 설정 읽기입니다(추측). 래퍼가 두 겹인데, 지워도 복잡함이 줄지 않고 부르는 곳으로 옮겨 갈 수도 있습니다. 더 읽어 봐야 압니다.

어느 것을 더 파 볼지 골라 주세요.
```

## 4. 고른 후보를 판다

When the user picks one, settle its shape with them before any code.

- Walk the decisions through the `clonamic-harness-grill` skill: the constraints, the dependencies, the shape of the deepened module, what sits behind the seam, and which tests survive.
- Classify the dependencies and plan the tests per `methods/codebase-design/deepening.md`.
- When the user wants to compare interfaces, run `methods/codebase-design/design-it-twice.md`.
- Name the deepened module in the glossary's language. A new or sharpened term goes into the glossary as it settles, per `methods/domain-modeling.md`.
- When the user turns a candidate down for a reason a later review would need, record it per the same method, so the next review does not raise it again.

Build the reshape per `playbooks/refactoring.md`.
