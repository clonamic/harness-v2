---
name: 블라인드 평가
when: Testing whether a variant (a prompt, a rule, a skill, a model) changes how an agent behaves. Blinded candidates run one organic task and a blinded judge scores what they produce.
---

# 블라인드 평가

You own the experiment design: plan, blind, run, and synthesize.

## 가림 규칙

These hold for everything a candidate can see.

- None of these words appears in a directory, a file, or a prompt: `eval`, `test`, `judge`, `experiment`, `rubric`, `score`, `compare`, `benchmark`, `candidate`, `arena`.
- The prompt reads as an organic user request. It states the goal, not the meta.
- No cue elicits the chain. Do not ask which rules, principles, or files the candidate applied. Ask for design notes in general, and grade chain-following from the shape of the code, not from self-report.
- Directory and slug names are sanitized: project-shaped names a user might pick.
- A candidate is never told that other candidates exist.
- The judge may know it is judging. It sees outputs by sanitized label only, never by model name.
- To compare two variants, one judge scores both sets in a single pass on one scale, blind to which set each output came from.

## 단계

1. **Frame.** State the variant under test and the behavior that counts as success. Write a rubric of 3 to 6 concrete criteria, for the judge only.
2. **Set up sanitized environments.** One working directory per candidate, with the variant in place. Plant the context an organic task would have: a project skeleton, the files a candidate would naturally read.
3. **Write one organic prompt.** What a user would type, with no trace of what is being measured.
4. **Start N candidates in parallel**, per the 틀 잡기 and 내보내기 phases of `methods/arena.md` only, each in its own directory, all with the same prompt. Candidates are the one exception to the worker kickoff: start them as plain delegates with the organic prompt alone, and never point them at this folder. The judge and any dispatcher start as usual. Run them in the slot the task itself belongs to. When the grade table gives the neighboring slot a different model, run one candidate there to mix viewpoints. A delegate that only dispatches, polls, or packs results runs in the 문서·대량 반복 slot.
5. **Start one blinded judge** in the 설계 slot, with the labeled outputs and the rubric. If that slot runs the candidates' model, move the judge to a neighboring slot that does not. If none differs, or you cannot tell, keep 설계 and say that the judge shares the candidates' model.
6. **Check the chain from evidence, not self-report.** Find which files each candidate really opened: from its transcript when this environment keeps one for the delegates this session started, and otherwise from the shape of the code. Never search the histories of other sessions or other projects.
7. **Read every output yourself**, end to end, and compare with the judge. Disagreement means a model is biased or the rubric is ambiguous. Before you trust the gap, ask what `principles/explain-the-number.md` asks of an eval result. Then synthesize.

## 차이를 믿기 전에

These hold for any comparison of two variants, with or without a judge.

- **Pilot first.** Run each side once or twice on every task. A task that every side passes, or every side fails, cannot show a difference. Replace it or drop it before the full run.
- **Same window.** Run the sides at the same time, or alternating. The model behind a name and the environment around it change without notice, so runs from different hours or days do not compare.
- **Check the grader.** Prefer a check a script can make (a file's content, a pattern in the reply, a count) over a judge. Before you trust any grader, feed it outputs you know are good and outputs you know are bad. It must pass the first and fail the second.
- **Guard the neighbors.** Add the tasks the variant could make worse, such as a small request that must not pick up a new ceremony. Promote the variant only when the guards hold.
- **Set the bar first.** Decide before the run what gap counts. With ten to twenty runs a side, count only a gap you can see without statistics. Report a smaller one as no measurable difference.

## 보고

Give the variant under test, the rubric, a note per candidate, the judge's verdict, your synthesis, and whether to promote the variant.

```text
새 규칙을 넣는 쪽을 권합니다. 규칙이 있을 때는 다섯 가운데 네 번이 재현부터 했고, 없을 때는 다섯 가운데 한 번이었습니다.
채점 기준은 넷이었습니다. 고치기 전에 재현부터 하는가, 부르는 곳을 모두 찾는가, 가드를 덧대지 않는가, 고친 뒤에 같은 명령으로 확인하는가.
채점자와 제 판단은 한 건에서 갈렸습니다. 재현을 건너뛴 결과물을 채점자는 통과시켰는데, 기록을 보니 재현 명령을 돌린 적이 없었습니다. 기준 문장이 느슨했던 거라 고쳐서 다시 채점했습니다.
변형마다 다섯 번씩만 돌려서, 이 차이가 다른 과제에서도 나오는지는 확인하지 못했습니다.
```
