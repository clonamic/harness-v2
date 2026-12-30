# Changelog

## 0.3.1 - 2026-11-18

- Fixed `summary` crashing when the data file does not exist yet.
- `add` now rejects dates that do not match `YYYY-MM-DD`.

## 0.3.0 - 2026-10-02

- Added the `summary` command, which prints the total for each category.
- Amounts are printed with thousands separators.

## 0.2.0 - 2026-08-21

- Added the `--memo` option to `add`.
- Moved all settings into `config.py`.

## 0.1.0 - 2026-07-05

- First version with `add` and `total`.
