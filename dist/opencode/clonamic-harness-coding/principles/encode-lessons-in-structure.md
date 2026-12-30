---
name: 교훈은 구조에 새긴다
when: You are writing the same instruction a second time, or the same correction keeps coming back. Encode it as a lint, a metadata flag, a runtime check, or a script instead of more text.
group: 메타
---

# 교훈은 구조에 새긴다

A rule you have to repeat is a rule that text is not enforcing. Encode it where it cannot be skipped: a lint, a metadata flag, a runtime check, or a script.

- If the fix is structural, use only the structural fix. The instruction was the symptom, so delete it.
- Cover the root class, not just the instance that just failed: name at least two sibling shapes of the same root and guard them together so the next variant does not walk past a narrow rule.
- If the lesson needs judgment and cannot be encoded, make the instruction more prominent and add an example of the failure.
- A new check in the project is work nobody asked for. Unless `할 일` covers it, propose it in one line of the report and do not build it. Never write a lesson into the user's instruction files on your own.

```text
"머리말에 `when`을 빠뜨리지 마"를 두 번째로 적게 돼서, 글로 더 적지 않고 꾸러미를 만들 때 빠진 머리말에서 멈추게 했습니다. 안내 문장은 지웠습니다.
```
