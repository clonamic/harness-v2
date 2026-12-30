---
name: clonamic-harness-grades
description: Resolve the current grade into a model and a reasoning effort for each of the five work slots, and choose both when starting a subagent. Use before starting any subagent, when the user asks which model does which job, when a bot needs the mapping text for its own notes, and when the user asks to change the grade or a model. 호출 낱말 - 지금 매핑, 등급, 자리, 모델 배정, 추론 강도, 하위 에이전트 모델, 등급 바꾸기.
---

# 등급과 모델

A grade assigns a model to each of five slots. Model names here are common names (`model-max`, `model-high`, `model-std`, `model-lite`). Effort names are 최고, 높음, 보통, 낮음. The script below turns both into the values this environment takes.

## 1. 지금 매핑

Run the script in this skill's folder. It only reads. The commands in this skill are written relative to that folder. Call each script by its absolute path, without `cd`.

```text
python3 -I scripts/mapping.py
```

- The grade comes from the settings file, or `harness-std` when there is none.
- A session grade wins over the settings file. When this turn carries a status line that names a grade, such as `등급 harness-high`, pass it:

```text
python3 -I scripts/mapping.py --grade harness-high
```

- Run it once per session, and again when the grade in the status line changes.
- When the user asks for the mapping, show the output as it is. Do not reword the table.
- A line under the table that starts with `하위 에이전트를 띄울 때` names what this environment's tool does not take when a subagent starts. A line that starts with `주 세션에 권하는 모델` names the model to suggest for the main session. Neither line appears when there is nothing to say.
- Lines under `무시한 설정` name values in the settings file that could not be used. The default stands in for each. Show them to the user too.

```text
등급: harness-std (기본값. 설정 파일이 없다)
환경: …

| 자리 | 맡는 일 | 모델 | 강도 |
|---|---|---|---|
| 깊은 설계 | 구조 설계, 설계 검토 패널, 방향 판단 | model-max → … | 최고 → … |
| 설계 | 계획과 분해, 코드 검토, 판단이 필요한 글 | model-high → … | 높음 → … |
| 깊은 작업 | 어려운 구현, 진단 | model-high → … | 높음 → … |
| 작업 | 보통 구현, 검증 실행 | model-std → … | 보통 → … |
| 문서·대량 반복 | 탐색, 기계적 편집, 문서 정리 | model-lite → … | 낮음 → … |
```

## 2. 하위 에이전트를 띄울 때

1. Pick the slot by the job, using the `맡는 일` column.
2. Pass that slot's model and effort on the call that starts the subagent, every time. A subagent with nothing passed runs on whatever the environment defaults to. When the mapping names something this environment does not take, pass the rest and leave that out.
3. The table holds defaults only. Whatever the user set, use it as written. Do not upgrade or downgrade on your own view of the job. One exception: a method may move one seat of a panel to a neighboring slot to mix viewpoints.
4. The call name is yours to pick. Look at the model list this environment shows you and choose the entry that matches the value after `→`. When the environment combines model and effort into a single option (such as `Model Name (Effort)`), choose the entry matching both.
5. When a call is rejected for a wrong name, never pass that name again. Fall back one step down the model order (`model-max`, `model-high`, `model-std`, `model-lite`), or to the session model, and tell the user which one you used. When a call rejects the effort value for a model, step down one level along `max → xhigh → high → medium → low`, retry once, and tell the user which effort ran.
6. A limit or quota error is not a name error. Do not switch models to get around it. Tell the user and let them choose.
7. The main session's model is not yours to change. When the job in front of you belongs to a higher slot than the session runs on, say so in one line and go on.

```text
깊은 작업 자리는 model-high인데 이 환경에서 그 이름이 거부됐습니다. 한 단계 아래인 model-std로 띄웠습니다.
```

## 3. 봇과 다른 곳에 옮겨 적을 때

A bot keeps the mapping in its own notes. Give it the output of section 1 as it is, with the two lines above the table. When the grade or the settings change, run the script again and replace the old text.

## 4. 설정을 바꿀 때

Change the saved settings only when the user asked for that change in this conversation. Never change them on your own view of a job. Run one command for each change. Each one saves and prints the new mapping. Show that output as it is.

```text
python3 -I scripts/settings.py grade harness-high
python3 -I scripts/settings.py effort-max max
python3 -I scripts/settings.py cell harness-custom "깊은 작업" model-max 최고
python3 -I scripts/settings.py model model-high 새-모델-이름
python3 -I scripts/settings.py refresh
python3 -I scripts/settings.py language follow
python3 -I scripts/settings.py tone follow
python3 -I scripts/settings.py confirm off
python3 -I scripts/settings.py reset
```

- `grade` sets the default grade for every session. `harness-custom` is the user's own row.
- `effort-max` sets the upper effort cap for the `깊은 설계` slot (`xhigh` default, `max` allowed; anything higher is blocked). Tier floors always apply (`model-lite` at least `high`, higher tiers at least `medium`), and unsupported efforts clamp down to the model's highest allowed value.
- `cell` sets one slot of one grade: the grade, the slot name as the table shows it, a model common name, an effort name. Any grade takes it.
- `model` sets the name this environment calls a model by. The name is used as written. Add `--host` and an environment name to set it for another environment.
- `refresh` queries each installed environment's model-effort CLI (where available) and updates the local dynamic effort cache (`efforts.json`).
- `language` sets the answer language: `ko` (default) answers in Korean, `follow` answers in the language the user wrote in. `tone` sets the register: `polite` (default) answers in 존댓말, `follow` answers in 반말 when the user writes in 반말. `confirm` sets the start confirmation: `big` (default) waits for "승인" before a large write, `off` shows the intent lines and starts. The per-turn line and the end check change from the next message, the always-on rules from the next session.
- `reset` returns the grade, every cell, every model name, and the three above to the defaults.
- A value equal to its default is not saved. To undo one change, set that value back to the default.
- A command that cannot use a word changes nothing and lists the usable names. Fix the word and run it again.
- `python3 -I scripts/settings.py show` prints the mapping for every environment and the three above. It only reads.
