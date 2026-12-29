# Plan: `python -m shelf import FILE`

Status: Task 1 finished; Task 2 not started separately.

## Context

- Commands are auto-discovered from `shelf/commands/`; each module defines `register(subparsers)` and `run(args, store)`.
- `Store.add()` saves the whole shelf per book. Import should load once, collect changes, and save once so errors do not leave a partial import.
- `books.csv` has the header `title,author` and 7 data rows:
  - `A Wizard of Earthsea` / `Ursula K. Le Guin` appears twice.
  - `Piranesi` / `Susanna Clarke` appears twice.
  - `"I, Robot",Isaac Asimov` requires a real CSV parser so the comma stays in the title.
- `books.json` contains `Dune` and `Kindred`.

## Duplicate-handling decision

Definition: an exact, case-sensitive match on parsed `title` and `author`, checked against books already on the shelf and rows already seen in the same CSV.

**Chosen: Option 1 — skip duplicates, keep the existing book, and report them.**

Rationale from the user: avoids failures when re-running the same CSV and avoids unnecessary interactions with the user. Existing records keep their id, status, `added_at`, and `finished_at`, so reading progress is preserved.

Other options considered:

1. Treat duplicates as an error and abort the import — strict validation, but the sample CSV would fail until cleaned.
2. Update/reset the existing book — makes the CSV authoritative, but destroys reading progress and the CSV carries no status information.
3. Add the row anyway — only useful for tracking separate copies; exact matches mostly create confusing duplicates.
4. Ask interactively per duplicate — row-by-row control, but awkward in scripts and tests.

## Tasks

### Task 1 — Read the CSV header and import new books — FINISHED

- [x] Add `shelf/commands/import_books.py` registering `shelf import FILE`.
- [x] Read with Python's `csv` module (`newline=""`, UTF-8), so quoted commas parse correctly.
- [x] Validate the header contains `title` and `author`; report missing files, bad headers, and malformed rows as `ShelfError` (exit 1) without saving.
- [x] Create new books with sequential ids, status `to-read`, normal timestamps, and save once at the end.
- [x] Skip exact title+author matches already on the shelf or earlier in the same CSV (Option 1).
- [x] Print a summary of imported and skipped rows.
- [x] Add tests in `tests/test_cli.py` covering new imports, quoted comma titles, existing/repeated duplicates, bad headers, malformed rows, and missing files.
- [x] Run `python -m unittest`: 23 tests, OK.
- [x] Commit: `2667220 Import books from a CSV file` (branch `feat/import-books`).

### Task 2 — Handle exact title + author duplicates — NOT STARTED AS A SEPARATE TASK

Not implemented separately because the user asked to implement only Task 1. The chosen Option 1 behavior (skip duplicates, preserve existing records, count skipped rows) is already present in the Task 1 implementation.

Remaining work if split out as its own follow-up:

- [ ] Review the duplicate path against the Option 1 decision and add any extra duplicate-specific reporting or diagnostics desired.
- [ ] Ensure dedicated tests cover duplicates against existing shelf books and duplicates later in the same CSV, including unchanged existing id/status/timestamps. (Current tests already cover existing and repeated CSV duplicates; add more if Task 2 needs explicit coverage.)
