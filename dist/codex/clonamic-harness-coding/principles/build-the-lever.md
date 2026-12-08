---
name: 도구를 만들어서 한다
when: Any work that is not trivial (edits, migrations, analyses, checks). Build the script, codemod, or generator that does it or proves it, so a reviewer can rerun it.
group: 핵심
---

# 도구를 만들어서 한다

When the work is not trivial, build the tool that does it: a codemod, a script, a generator, a check that reruns. Do not do it by hand. The bar is triviality, not repetition. Skip the tool only for a couple of obvious edits.

- Do the first unit by hand. Then build the tool and prove it by rerunning it on that unit. Make it safe to rerun.
- A deterministic tool beats fan-out. When you do fan out, write the recipe, the verification contract, and the fences as one file the delegates read and cannot edit.
- Applying this produces a file. No script, codemod, generator, or delegate recipe on disk means you did not apply it. Keep it in the project when the work outlives the session. Otherwise leave it in a scratch folder and say where.
- Build the smallest script that does or proves the job. Never a framework.

```text
이름 바꾸기 83곳은 손으로 하지 않고 `scripts/rename_field.py`로 했습니다. 첫 파일은 손으로 고친 뒤 스크립트를 돌려 같은 결과가 나오는지 맞춰 봤고, 다시 돌려도 바뀌는 게 없습니다.
```
