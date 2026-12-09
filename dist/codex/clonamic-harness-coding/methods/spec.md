---
name: 명세 쓰기
when: A large new build is settled, by a grill or in the conversation, and will take more than one pass to land, or the user asks for a spec. Write what was settled into one spec file in the project, with no interview.
---

# 명세 쓰기

Turn what is already settled into one spec file. This is synthesis, not an interview: the source is the conversation, the grill's decision record, and the code. The spec is what the slices in `methods/vertical-slices.md` are cut from, and what a later session reads instead of this conversation.

A build that fits in one pass needs no spec. The 의도 줄 are its spec.

1. **Collect what is settled.** Read the decision record and the conversation, and read the code the build will touch if you have not. Use the project's glossary terms throughout and respect its decision records, per `methods/domain-modeling.md`.
2. **Sort what is still open.** A decision that is the user's alone and costly to reverse goes to the `clonamic-harness-grill` skill before you write. Take a default for the rest and list each one under `덧붙임`.
3. **Choose the seams the build will be tested at**, in the terms of `methods/codebase-design.md`. Take an existing seam over a new one and the highest one that reaches the behavior. One seam is the ideal. The choice is yours: write it under `테스트 결정` and name it in the report, so a wrong one is caught before code.
4. **Write the file**, in Korean, as `명세-<이름>.md` in the project's document folder (`local_docs/` unless the project already keeps one). Use these headings in this order, and drop `덧붙임` when it is empty.

```text
# <만드는 것> 명세

## 문제
## 해결
## 사용자 이야기
## 구현 결정
## 테스트 결정
## 하지 않는 것
## 덧붙임
```

- `문제` and `해결` are written from the user's side: what hurts now, and what they will be able to do.
- `사용자 이야기` is a long numbered list that covers every part of the build. One story is one line: who, what they want, and why. The numbers are how the slices cite them.
- `구현 결정` holds the modules to build or change and their interfaces, schema changes, contracts between modules, and the interactions that were settled. Write decisions, not locations: file paths and code go stale. The one exception is a snippet from a prototype that states a decision more exactly than prose can, such as a state machine, a schema, or a type shape. Trim it to the deciding lines and say it came from a prototype.
- `테스트 결정` holds the seams from step 3, what a good test looks like here (behavior through the interface, per `methods/tdd.md`), and the existing tests to model new ones on.
- `하지 않는 것` names the nearby work a reader might expect and will not get.

```text
3. 가계부를 쓰는 사람으로서 카테고리마다 한 달 한도를 정하고 싶다. 식비처럼 새기 쉬운 곳만 따로 보려는 것이다.
4. 가계부를 쓰는 사람으로서 지출을 적는 순간 한도를 넘었는지 알고 싶다. 넘은 뒤에 알면 늦기 때문이다.
```

The spec is done when every decision in the record and the conversation appears in it, every story has a number, and no line defers a decision to later. Then cut it into slices per `methods/vertical-slices.md`.

## 보고

Give the path, the seams you chose, and the defaults you took.

```text
예산 기능 명세를 `local_docs/명세-예산.md`에 썼습니다. 사용자 이야기는 열둘입니다.
테스트는 `cli.py`의 명령 한 곳에서만 하기로 했습니다. 한도 계산과 저장이 모두 그 명령을 지나기 때문입니다.
묻지 않고 정한 것은 둘입니다. 한 달은 달력 기준이고, 한도는 원 단위 정수입니다. 명세의 덧붙임에 적어 뒀습니다.
```
