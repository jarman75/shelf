"""shelf next"""

from __future__ import annotations

import argparse
from datetime import datetime

from shelf.store import Store


def register(subparsers) -> None:
    parser = subparsers.add_parser("next", help="suggest what to read next")
    parser.set_defaults(handler=run)


def run(args: argparse.Namespace, store: Store) -> int:
    books = store.load()
    active = min(
        (book for book in books if book.status == "reading"),
        key=lambda book: book.id,
        default=None,
    )
    if active is not None:
        print(f"Finish #{active.id} {active.title} first.")
        return 0

    pending = min(
        (book for book in books if book.status == "to-read"),
        key=lambda book: (datetime.fromisoformat(book.added_at), book.id),
        default=None,
    )
    if pending is None:
        print("No pending books. Add a book with 'shelf add'.")
    else:
        print(pending)
    return 0
