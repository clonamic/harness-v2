# Search notes

Search lets a user find notes by title or body text, open a matching note, and tell no matches apart from an unavailable search.

## Sub-features

- `search-open` opens search from each supported browser entry point.
- `search-match` returns title and body matches without changing note data.
- `search-open-result` opens a result in the note editor.
- `search-empty` shows a complete empty state for a query with no matches.
- `search-cli` returns the same matching notes from the terminal.

## How to get to it (user POV)

- Choose the `Search` button in the browser toolbar.
- Press `/` in the browser while focus is outside an editable field.
- Run `notes search <query>` in a terminal.

## Driving it with control-notes

Preconditions:

- `control-notes doctor` reports the expected URL and data directory.
- The disposable data directory contains `Quarterly plan` with body text `Draft budget`.

- **Toolbar entry.** Choose the `Search` button. Run `control-notes browser click --role button --name "Search"`. A dialog named `Search notes` appears with focus in its searchbox.
- **Keyboard entry.** Close the dialog, focus the page, and press `/`. Run `control-notes browser press --key "/"`. The same dialog appears and the page does not insert a slash.
- **Match.** Type `quarterly`, then `budget`. Run `control-notes browser fill --role searchbox --name "Search notes" --value "quarterly"`, then the same command with `budget`. Each time the `Search results` list contains `Quarterly plan` and not `Grocery list`.
- **Open result.** Choose `Quarterly plan`. Run `control-notes browser click --role link --name "Quarterly plan"`. The dialog closes and the editor heading reads `Quarterly plan`.
- **Empty state.** Reopen search and enter `volcano`. Run the fill command with `volcano`. A status named `No matching notes` appears after the search completes.
- **CLI entry.** Search from the terminal. Run `control-notes cli -- notes search "quarterly" --format json`, then the same with `volcano`. Exit code `0` both times. Stdout holds one object titled `Quarterly plan`, then `[]`.
- **Proof.** Capture the populated result state. Run `control-notes browser snapshot --aria --path artifacts/search/results.aria.txt` and `control-notes browser screenshot --path artifacts/search/results.png`. Both artifacts identify Notes, the query, and `Quarterly plan`.

## Gotchas

- Pressing `/` while the editor or the searchbox has focus inserts text instead of opening search.
- Results update after a short debounce. Wait for the results list or the empty status, not a fixed sleep.
- The CLI defaults to human-readable output. Use `--format json` for stable assertions.
- Opening a result changes browser state. Reopen search before proving another query.
