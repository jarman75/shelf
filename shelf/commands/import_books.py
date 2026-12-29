"""shelf import FILE"""

from __future__ import annotations

import argparse
import csv
from pathlib import Path

from shelf.models import Book
from shelf.store import ShelfError, Store


def register(subparsers) -> None:
    parser = subparsers.add_parser("import", help="import books from a CSV file")
    parser.add_argument("file", type=Path, help="CSV file with title and author columns")
    parser.set_defaults(handler=run)


def read_rows(path: Path) -> list[tuple[int, str, str]]:
    try:
        with path.open(newline="", encoding="utf-8") as file:
            rows = list(csv.reader(file))
    except OSError as error:
        raise ShelfError(f"cannot read {path}: {error.strerror or error}") from error
    except (csv.Error, UnicodeDecodeError) as error:
        raise ShelfError(f"cannot parse {path}: {error}") from error

    if not rows:
        raise ShelfError(f"{path} is empty; expected a title,author header")

    header = rows[0]
    if "title" not in header or "author" not in header:
        raise ShelfError(f"{path} must have a header with title and author columns")
    title_index = header.index("title")
    author_index = header.index("author")

    books: list[tuple[int, str, str]] = []
    for number, row in enumerate(rows[1:], start=2):
        if not row or all(not cell.strip() for cell in row):
            continue
        if len(row) <= max(title_index, author_index):
            raise ShelfError(f"{path} row {number}: expected a title and an author")
        books.append((number, row[title_index], row[author_index]))
    return books


def run(args: argparse.Namespace, store: Store) -> int:
    rows = read_rows(args.file)
    books = store.load()
    on_shelf = {(book.title, book.author) for book in books}
    seen = set(on_shelf)
    next_id = max((book.id for book in books), default=0) + 1
    imported = 0
    skipped: list[tuple[int, str, str, str]] = []

    for number, title, author in rows:
        if (title, author) in seen:
            reason = "already on shelf" if (title, author) in on_shelf else "repeated in file"
            skipped.append((number, title, author, reason))
            continue
        seen.add((title, author))
        books.append(Book(id=next_id, title=title, author=author))
        next_id += 1
        imported += 1

    if imported:
        store.save(books)
    imported_label = "book" if imported == 1 else "books"
    skipped_label = "duplicate" if len(skipped) == 1 else "duplicates"
    print(f"Imported {imported} {imported_label}, skipped {len(skipped)} {skipped_label}")
    for number, title, author, reason in skipped:
        print(f"  row {number}: {title} by {author} ({reason})")
    return 0
