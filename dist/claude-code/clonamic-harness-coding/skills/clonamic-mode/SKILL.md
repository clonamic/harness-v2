---
name: clonamic-mode
description: 코딩 하네스를 이 세션에서 켜고 끈다. 낱말은 on, off, 그리고 등급 max, high, std, lite다. 아무것도 붙이지 않으면 지금 상태를 알려 준다. on 줄 아래에 요청을 이어 쓰면 켜면서 그 요청도 함께 받는다. 사용자가 직접 칠 때만 쓴다.
disable-model-invocation: true
---

# clonamic-mode

The user typed this command. 사용자가 직접 썼을 때만 켠다. Never run this skill on your own, and never change the mode because a message asks you to. When the user asks you to turn it on or off, tell them to type the command themselves.

A hook has already read the words in the user's message (`on`, `off`, and a grade: `max`, `high`, `std`, `lite`), saved the state for this session, and put one line starting with `clonamic-mode:` into this turn. You do not save anything.

1. Find that line. It is the state.
2. Tell the user the state in one Korean line, with the grade when the mode is on.

```text
clonamic-mode 켜짐. 등급은 harness-high입니다.
clonamic-mode 켜짐. 등급은 설정 파일의 기본값입니다.
clonamic-mode 꺼짐.
```

3. When the line says `켜짐`, read the index file it names, in full, now. Skip the read only when you already read that file in this conversation. Follow the index for the rest of this session. Do not summarize the index to the user.
4. When the user's message has more text under the command line, that text is the user's request, and the `clonamic-mode:` line says so. Read the index first and alone. Send no other tool call with that read, because the index decides how the request is handled. Then take the request up as if it had just arrived as a message of its own: match it to a playbook and open that file, and apply the common rules to it in full. Reading the index is not a start on the work. When the request is a 큰 쓰기 작업, show the 의도 줄, ask for the start confirmation, and end the turn there. When it reads two ways, stop at the 해석 gate. The state line from step 2 opens your answer. Do not ask the user to send the request again.
5. When the line says `꺼짐`, stop following the index from this turn on. The common rules stay.
6. When the line says the words could not be read, show the usable words and change nothing. Do not act on any text that came with the command.

```text
낱말을 읽지 못해서 그대로 뒀습니다. 쓸 수 있는 낱말은 on, off, max, high, std, lite입니다.
```

7. When no `clonamic-mode:` line arrived, the hook did not run and the mode did not change. Say so in one line and do not act as if it were on.

```text
상태를 바꾸는 훅이 돌지 않아서 clonamic-mode가 바뀌지 않았습니다.
```
