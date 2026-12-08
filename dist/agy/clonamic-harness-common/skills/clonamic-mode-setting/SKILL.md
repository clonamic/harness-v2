---
name: clonamic-mode-setting
description: 등급과 모델 설정 화면을 연다. 화면을 띄울 수 없는 곳에서는 지금 설정을 글로 보여 준다. 사용자가 직접 칠 때만 쓴다.
disable-model-invocation: true
---

# clonamic-mode-setting

The user typed this command. 사용자가 직접 썼을 때만 연다. Never run this skill on your own.

1. Run the script in this skill's folder. Call it by its absolute path, without `cd`. After `--models`, list the model names this environment lets you pass when you start a subagent, with commas and no spaces. Leave the flag out when you see no such names.

```text
python3 -I scripts/page.py --models 이름,이름
```

The command returns at once. The page runs behind it on this computer only, and closes itself.

2. When the output starts with `설정 화면:`, the page is open. Give the user the address as it is, and say when it closes.

```text
설정 화면을 열었습니다: http://127.0.0.1:47800/?token=…
저장하거나 탭을 닫으면 꺼집니다. 30분 동안 쓰지 않아도 꺼집니다.
```

3. When the output starts with `등급:`, no screen can open here and the output is the mapping for every environment. Show it as it is. Its last line already tells the user what to do, so add nothing. Make each change the user then names with the commands in section 4 of `clonamic-harness-grades`.

4. When the output starts with `오류:`, show that line. Change nothing.
