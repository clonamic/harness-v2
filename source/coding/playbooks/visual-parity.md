---
name: 화면 동일성
when: Migrating or rewriting UI that must look exactly the same afterward. A screenshot baseline is the spec, and an image diff of zero is the only pass.
---

# 화면 동일성

You own pixel-exact equivalence. The baseline is the spec, and you do not touch it. Equivalence is proven by image diff, not by eye.

1. **Establish the baseline before any migration.** Build a visual regression harness that screenshots the current component across its states, plus the target when you are matching two implementations. This blocks everything after it: no baseline, no parity claim. If this session has no way to take screenshots, say so before you migrate anything. A screenshot tool that would be a new dependency is the 방향 gate.
2. **Hold the anti-shortcut rules.** No changes to the harness, no tampering with the baseline, no restructuring a component to make a diff pass. A baseline that looks wrong is the 방향 gate. Stop with a 갈림길 카드. Do not edit it.
3. **Migrate one component at a time.** Shared primitives go first, as a blocking phase. After that, run several components in parallel worktrees with one owner each (`principles/separate-before-serializing-shared-state.md`), as delegates in the 작업 slot. One or two components you migrate yourself.
4. **Diff each component against its baseline** on the surface the baseline was taken on. A nonzero diff is a fail. Investigate the pixel delta, fix, and diff again until it is zero.
5. **Hand off.** Open a pull request only when `할 일` names one, per `playbooks/opening-a-pr.md`, per component or per safe batch.

## 보고

Give the components migrated, the diff result for each, where the baseline harness is, and what is left.

```text
12개 가운데 9개를 옮겼고 아홉 모두 차이가 0픽셀입니다.
남은 셋은 `DatePicker`, `Tooltip`, `Modal`입니다. `Tooltip`은 그림자에서 14픽셀이 달라서 원인을 보는 중이고, 나머지 둘은 시작하지 않았습니다.
기준 화면과 비교 스크립트는 `tests/visual/`에 있습니다. 기준 화면은 건드리지 않았습니다.
```
