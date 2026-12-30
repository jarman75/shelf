import json

from shelf.models import Book
from tests.support import ShelfTestCase


NO_PENDING = "No pending books. Add a book with 'shelf add'."
ADDED_AT = "2026-05-11T10:00:00+00:00"


class NextCommandTest(ShelfTestCase):
    def write_books(self, *books):
        data = [book.to_dict() for book in books]
        self.shelf_path.write_text(json.dumps(data), encoding="utf-8")

    def assert_next(self, expected):
        original = self.shelf_path.read_bytes() if self.shelf_path.exists() else None
        for _ in range(2):
            result = self.shelf("next")

            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stderr, "")
            self.assertEqual(result.stdout, expected + "\n")
            if original is None:
                self.assertFalse(self.shelf_path.exists())
            else:
                self.assertEqual(self.shelf_path.read_bytes(), original)

    def test_active_reading_takes_priority_over_an_earlier_pending_entry(self):
        self.write_books(
            Book(1, "Dune", "Frank Herbert"),
            Book(2, "Kindred", "Octavia E. Butler", status="reading"),
        )
        self.assert_next("Finish #2 Kindred first.")

    def test_lowest_active_id_wins_even_without_pending_books(self):
        self.write_books(
            Book(10, "Dune", "Frank Herbert", status="reading"),
            Book(2, "Kindred", "Octavia E. Butler", status="reading"),
        )
        self.assert_next("Finish #2 Kindred first.")

    def test_oldest_pending_instant_wins_regardless_of_id_or_position(self):
        self.write_books(
            Book(1, "Dune", "Frank Herbert", status="done",
                 added_at="2026-05-01T10:00:00+00:00", finished_at=ADDED_AT),
            Book(2, "Kindred", "Octavia E. Butler", added_at=ADDED_AT),
            # 11:00 at UTC+02:00 is earlier than 10:00 UTC.
            Book(3, "I, Robot", "Isaac Asimov", added_at="2026-05-11T11:00:00+02:00"),
        )
        self.assert_next("#3 [to-read] I, Robot by Isaac Asimov")

    def test_equal_timestamps_use_the_lowest_numeric_id(self):
        self.write_books(
            Book(10, "Dune", "Frank Herbert", added_at=ADDED_AT),
            Book(2, "Kindred", "Octavia E. Butler", added_at=ADDED_AT),
        )
        self.assert_next("#2 [to-read] Kindred by Octavia E. Butler")

    def test_pending_copy_of_a_finished_book_is_eligible(self):
        self.write_books(
            Book(1, "Dune", "Frank Herbert", status="done",
                 added_at="2026-05-01T10:00:00+00:00", finished_at=ADDED_AT),
            Book(2, "Dune", "Frank Herbert", added_at=ADDED_AT),
            Book(3, "Kindred", "Octavia E. Butler", added_at=ADDED_AT),
        )
        self.assert_next("#2 [to-read] Dune by Frank Herbert")

    def test_missing_file(self):
        self.assert_next(NO_PENDING)

    def test_empty_list(self):
        self.write_books()
        self.assert_next(NO_PENDING)

    def test_only_finished_books(self):
        self.write_books(
            Book(1, "Dune", "Frank Herbert", status="done",
                 added_at="2026-05-01T10:00:00+00:00", finished_at=ADDED_AT),
        )
        self.assert_next(NO_PENDING)
