---
name: 스킬 작성
when: The task is to create or change a skill, an instruction file an agent loads by name or by trigger. Covers placing it, writing it, validating it, and testing it.
---

# 스킬 작성

You own the skill's voice. Write it yourself.

1. **Place it.** Read the skills the project already has. Put a new one where this environment loads skills from, and match the neighbors' layout, frontmatter, and language. When the environment ships its own guide for skill packaging, follow it. Never edit an installed copy that a plugin manager owns: an update overwrites it. Copy that skill to the project's or the user's own skill folder and edit the copy. A destination outside the project goes into `가정` before the start confirmation. Without that, writing there is the 되돌림 gate.
2. **Write it** per `methods/writing-for-agents.md`. When in doubt, delete. Keep only prose that changes a decision. Tell the reader to do the thing and skip the reason. Explain only when the rule confuses without one. Match tone to scope. Point at structural sources (types, READMEs, config) instead of copying them, per `principles/encode-lessons-in-structure.md`. Reach other skills by path and do not restate them.
3. **Validate.** The frontmatter this environment requires is present, with at least a name and a description. Every file the skill references exists. Every link to another skill resolves.
4. **Test it when the change is structural**: a script, or a procedure with a checkable result. Run the script, or follow the steps on one real case. Skip the test when the outcome is a matter of taste.
5. **Open a pull request** only when `할 일` names one, per `playbooks/opening-a-pr.md`.

A workflow you keep hitting that no skill captures is a new skill to propose in the report. Do not write it unasked.

## 보고

Say what the skill does and what triggers it, the design decisions that were yours, and what validation covered.

```text
배포 전 확인 스킬을 만들었습니다. "배포"나 "릴리스"라는 말이 나오면 열립니다.
본문은 단계 넷으로 짧게 썼습니다. 환경 변수 목록은 스킬에 옮겨 적지 않고 설정 파일을 가리키게 했습니다. 적어 두면 금방 낡아서입니다.
가리키는 파일 셋이 모두 있고, 스테이징에서 한 번 그대로 따라 해 봤습니다. 통과했습니다.
```
