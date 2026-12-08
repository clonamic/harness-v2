# 리뷰 지적 분류

`playbooks/babysit.md` reads this when it works the threads a review bot or any automated reviewer left. The aim is not to ignore the bot. It is to stop treating every comment as a required code change.

## 세 갈래

Sort each thread before you act. First check its claim against the code at the PR's head.

| 갈래 | When | Then |
|---|---|---|
| 고친다 | The comment names a plausible fault in correctness, security, privacy, data loss, auth, billing, migration, idempotency, a race, or shipped behavior | Fix it in the lowest PR that owns the code. Reply with the commit and resolve |
| 닫는다 | The comment matches a pattern below, and the current code proves no change is needed | Reply with that proof in a sentence or two and resolve |
| 남긴다 | The comment is novel, high-severity, ambiguous, or about security, privacy, or data | Leave the thread open, go on with the rest, and name it in the report as the user's call. Do not guess |

When in doubt, leave it open for the user. Skipping a noisy style comment is cheap. Skipping a real data or security bug is not.

## 스스로 닫지 않는 것

Never close these on your own, even when an earlier PR dismissed something like them:

- security, privacy, auth, billing, data retention, and permission boundaries;
- anything marked high severity;
- migrations, schemas, idempotency, concurrency, and behavior that crosses systems;
- a small suggested fix that clearly lowers risk and leaves product intent alone. Make that fix.

People do dismiss security and data-flow comments. That was one owner's call on one PR. It is not a rule for the next one.

## 닫아도 되는 무늬

These are candidates, earned from real dismissals. Each one still has to be proven on this PR's code.

| 무늬 | Close when | Not when |
|---|---|---|
| Intended visual change | The PR description, screenshots, or nearby code make the visual change explicit, and the comment only restates that a shared default changed | It points at accessibility, focus visibility, keyboard navigation, contrast, or a component contract the PR did not mean to change |
| Use the bot cannot see | It flags an export, a helper, or a file as unused, and a later PR in the stack verifiably uses it | The PR is not in a stack, the symbol is public API, or you cannot verify the later use |
| Temporary duplication | The PR copies a little code on purpose, to keep a new path beside an old one that is being replaced | The copy touches security, billing, data access, or API behavior, or a shared abstraction would clearly cut risk |
| An invariant already covers it | A shared component, a framework contract, a type, or a single source of truth in or near the diff guarantees it | The invariant is assumed and not enforced, depends on timing, or crosses an async or state boundary where values can diverge |
| Follow-up the owner declared | The owner said it is a known follow-up, the PR does not make it worse, and the area is low-risk | You have no word from the owner, it is medium or high severity product behavior, or deferring merges a new regression |
| Withdrawn by the bot | The comment or a later bot reply says the finding is withdrawn or a false positive, and you can verify the rule locally | The only evidence is a person saying "false positive" about a high-risk issue, with no reason |
| Finding already fixed | The head already holds the exact gate the finding says is missing, with tests, added after the review ran | The gate does nothing for the principal in question, runs after the side effect it guards, or has no coverage for that principal |
| Widening a narrow error condition | It asks to turn a specific error code into a catch-all, and the narrowness is a real distinction, such as "not installed" against "ran and failed". The catch-all would rerun a real failure on the fallback and hide the true error | The condition misses a case of the same kind, the unhandled path loses data or leaves partial state, or the retry is idempotent and the first error still surfaces |

## 고치는 쪽으로 기우는 무늬

- **Platform behavior rebuilt by hand.** When a diff replaces what the platform does natively with a manual equivalent (positioning, scrolling, hit-testing, event forwarding), logic findings against that code have been right nearly every time. Default to fix.
- **A test that pins prose has drifted.** When a test pins the wording of a document and a comment says the two no longer match, run that test at the head before you sort the comment. Red confirms the claim. Green is the proof for your reply. Do not lean toward closing because earlier rounds were fixed: such tests drift because those rounds edited the prose.

## 새 무늬

A noisy pattern becomes a lesson only when it recurs. Do not write it into this file. Put it in the report as one sentence (the pattern, when it is safe to close, when it is not, and where you saw it), and let the user decide whether to keep it.
