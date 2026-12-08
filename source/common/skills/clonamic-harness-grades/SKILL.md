---
name: clonamic-harness-grades
description: Resolve the current grade into a model and a reasoning effort for each of the five work slots, and choose both when starting a subagent. Use before starting any subagent, when the user asks which model does which job, and when a bot needs the mapping text for its own notes. 호출 낱말 - 지금 매핑, 등급, 자리, 모델 배정, 추론 강도, 하위 에이전트 모델.
---

# 등급과 모델

A grade assigns a model to each of five slots. Model names here are common names (`model-max`, `model-high`, `model-std`, `model-lite`). Effort names are 최고, 높음, 보통, 낮음. The script below turns both into the values this environment takes.

## 1. 지금 매핑

Run the script in this skill's folder. It only reads.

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
2. Pass that slot's model and effort on the call that starts the subagent. Pass both every time. A subagent with nothing passed runs on whatever the environment defaults to.
3. The table holds defaults only. Whatever the user set, use it as written. Do not upgrade or downgrade on your own view of the job.
4. The call name is yours to pick. Look at the model list this environment shows you and choose the entry that matches the value after `→`.
5. When a call is rejected for a wrong name, never pass that name again. Fall back one step down the model order (`model-max`, `model-high`, `model-std`, `model-lite`), or to the session model, and tell the user which one you used.
6. A limit or quota error is not a name error. Do not switch models to get around it. Tell the user and let them choose.
7. The main session's model is not yours to change. When the job in front of you belongs to a higher slot than the session runs on, say so in one line and go on.

```text
깊은 작업 자리는 model-high인데 이 환경에서 그 이름이 거부됐어. 한 단계 아래인 model-std로 띄웠어.
```

## 3. 봇과 다른 곳에 옮겨 적을 때

A bot keeps the mapping in its own notes. Give it the output of section 1 as it is, with the two lines above the table. When the grade or the settings change, run the script again and replace the old text.
