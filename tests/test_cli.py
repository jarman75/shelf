import json
import os

from tests.support import ShelfTestCase


class AddCommandTest(ShelfTestCase):
    def test_add_prints_the_new_book(self):
        result = self.shelf("add", "Dune", "Frank Herbert")

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "Added #1 [to-read] Dune by Frank Herbert\n")

    def test_add_writes_to_shelf_path_and_not_to_home(self):
        self.shelf("add", "Dune", "Frank Herbert")

        self.assertTrue(self.shelf_path.exists())
        self.assertFalse((self.home / ".shelf.json").exists())


class ListCommandTest(ShelfTestCase):
    def test_an_empty_shelf_explains_how_to_add_a_book(self):
        result = self.shelf("list")

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Your shelf is empty", result.stdout)

    def test_list_shows_every_book_in_id_order(self):
        self.shelf("add", "Dune", "Frank Herbert")
        self.shelf("add", "Kindred", "Octavia E. Butler", "--status", "reading")

        result = self.shelf("list")

        self.assertEqual(result.stdout.splitlines(), [
            "#1 [to-read] Dune by Frank Herbert",
            "#2 [reading] Kindred by Octavia E. Butler",
        ])

    def test_list_filters_by_status_keeping_order_and_format(self):
        self.shelf("add", "Dune", "Frank Herbert")
        self.shelf("add", "Kindred", "Octavia E. Butler", "--status", "reading")
        self.shelf("add", "Beloved", "Toni Morrison", "--status", "done")
        self.shelf("add", "Middlemarch", "George Eliot")

        result = self.shelf("list", "--status", "to-read")

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.splitlines(), [
            "#1 [to-read] Dune by Frank Herbert",
            "#4 [to-read] Middlemarch by George Eliot",
        ])

    def test_list_filters_for_each_valid_status(self):
        self.shelf("add", "Dune", "Frank Herbert")
        self.shelf("add", "Kindred", "Octavia E. Butler", "--status", "reading")
        self.shelf("add", "Beloved", "Toni Morrison", "--status", "done")

        for status, expected in [
            ("to-read", ["#1 [to-read] Dune by Frank Herbert"]),
            ("reading", ["#2 [reading] Kindred by Octavia E. Butler"]),
            ("done", ["#3 [done] Beloved by Toni Morrison"]),
        ]:
            with self.subTest(status=status):
                result = self.shelf("list", "--status", status)

                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stdout.splitlines(), expected)

    def test_list_with_no_matches_reports_the_status_and_succeeds(self):
        self.shelf("add", "Dune", "Frank Herbert")

        result = self.shelf("list", "--status", "done")

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "No books with status done\n")

    def test_list_with_status_on_an_empty_shelf_reports_the_status(self):
        result = self.shelf("list", "--status", "reading")

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "No books with status reading\n")

    def test_an_invalid_status_is_a_usage_error(self):
        result = self.shelf("list", "--status", "finished")

        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, "")
        for status in ("to-read", "reading", "done"):
            self.assertIn(status, result.stderr)


class StartAndFinishCommandTest(ShelfTestCase):
    def test_start_then_finish_a_book(self):
        self.shelf("add", "Dune", "Frank Herbert")

        started = self.shelf("start", "1")
        finished = self.shelf("finish", "1")

        self.assertEqual(started.stdout, "Started #1 [reading] Dune by Frank Herbert\n")
        self.assertEqual(finished.stdout, "Finished #1 [done] Dune by Frank Herbert\n")

    def test_an_unknown_id_is_an_error(self):
        result = self.shelf("finish", "42")

        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stderr, "shelf: error: no book with id 42\n")


class ImportCommandTest(ShelfTestCase):
    def write_csv(self, text: str) -> str:
        (self.home / "import.csv").write_text(text, encoding="utf-8")
        return "import.csv"

    def test_import_adds_new_books_using_the_csv_header(self):
        csv_file = self.write_csv(
            'title,author\nPiranesi,Susanna Clarke\n"I, Robot",Isaac Asimov\n'
        )

        result = self.shelf("import", csv_file)

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "Imported 2 books, skipped 0 duplicates\n")
        listed = self.shelf("list")
        self.assertEqual(listed.stdout.splitlines(), [
            "#1 [to-read] Piranesi by Susanna Clarke",
            "#2 [to-read] I, Robot by Isaac Asimov",
        ])

    def test_import_skips_books_already_on_the_shelf_and_repeated_csv_rows(self):
        self.shelf("add", "Dune", "Frank Herbert")
        self.shelf("start", "1")
        csv_file = self.write_csv(
            "title,author\n"
            "Dune,Frank Herbert\n"
            "Piranesi,Susanna Clarke\n"
            "Piranesi,Susanna Clarke\n"
            "The Fifth Season,N. K. Jemisin\n"
        )

        result = self.shelf("import", csv_file)

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            result.stdout,
            "Imported 2 books, skipped 2 duplicates\n"
            "  row 2: Dune by Frank Herbert (already on shelf)\n"
            "  row 4: Piranesi by Susanna Clarke (repeated in file)\n",
        )
        listed = self.shelf("list")
        self.assertEqual(listed.stdout.splitlines(), [
            "#1 [reading] Dune by Frank Herbert",
            "#2 [to-read] Piranesi by Susanna Clarke",
            "#3 [to-read] The Fifth Season by N. K. Jemisin",
        ])

    def test_import_skips_an_existing_duplicate_without_changing_its_record(self):
        self.shelf("add", "Dune", "Frank Herbert")
        self.shelf("start", "1")
        self.shelf("finish", "1")
        before = json.loads(self.shelf_path.read_text(encoding="utf-8"))[0]
        csv_file = self.write_csv("title,author\nDune,Frank Herbert\nPiranesi,Susanna Clarke\n")

        result = self.shelf("import", csv_file)

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            result.stdout,
            "Imported 1 book, skipped 1 duplicate\n"
            "  row 2: Dune by Frank Herbert (already on shelf)\n",
        )
        after = json.loads(self.shelf_path.read_text(encoding="utf-8"))
        self.assertEqual(after[0], before)
        self.assertEqual(after[1]["id"], 2)
        self.assertEqual(after[1]["title"], "Piranesi")
        self.assertEqual(after[1]["author"], "Susanna Clarke")
        self.assertEqual(after[1]["status"], "to-read")

    def test_import_skips_a_duplicate_row_repeated_later_in_the_csv(self):
        csv_file = self.write_csv(
            "title,author\n"
            "Piranesi,Susanna Clarke\n"
            "The Fifth Season,N. K. Jemisin\n"
            "Piranesi,Susanna Clarke\n"
        )

        result = self.shelf("import", csv_file)

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            result.stdout,
            "Imported 2 books, skipped 1 duplicate\n"
            "  row 4: Piranesi by Susanna Clarke (repeated in file)\n",
        )
        records = json.loads(self.shelf_path.read_text(encoding="utf-8"))
        self.assertEqual(
            [(record["id"], record["title"], record["author"]) for record in records],
            [
                (1, "Piranesi", "Susanna Clarke"),
                (2, "The Fifth Season", "N. K. Jemisin"),
            ],
        )

    def test_import_treats_only_exact_title_and_author_matches_as_duplicates(self):
        self.shelf("add", "Dune", "Frank Herbert")
        csv_file = self.write_csv(
            "title,author\n"
            "dune,Frank Herbert\n"
            "Dune,frank herbert\n"
        )

        result = self.shelf("import", csv_file)

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "Imported 2 books, skipped 0 duplicates\n")

    def test_reimporting_only_duplicates_does_not_rewrite_the_shelf(self):
        self.shelf("add", "Dune", "Frank Herbert")
        os.utime(self.shelf_path, (1_000_000_000, 1_000_000_000))
        before = self.shelf_path.stat().st_mtime_ns
        csv_file = self.write_csv("title,author\nDune,Frank Herbert\n")

        result = self.shelf("import", csv_file)

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            result.stdout,
            "Imported 0 books, skipped 1 duplicate\n"
            "  row 2: Dune by Frank Herbert (already on shelf)\n",
        )
        self.assertEqual(self.shelf_path.stat().st_mtime_ns, before)

    def test_import_requires_title_and_author_columns(self):
        csv_file = self.write_csv("name,year\nDune,1965\n")

        result = self.shelf("import", csv_file)

        self.assertEqual(result.returncode, 1)
        self.assertEqual(
            result.stderr,
            "shelf: error: import.csv must have a header with title and author columns\n",
        )

    def test_import_rejects_a_malformed_row_without_saving_earlier_rows(self):
        csv_file = self.write_csv("title,author\nDune,Frank Herbert\nKindred\n")

        result = self.shelf("import", csv_file)

        self.assertEqual(result.returncode, 1)
        self.assertEqual(
            result.stderr,
            "shelf: error: import.csv row 3: expected a title and an author\n",
        )
        self.assertFalse(self.shelf_path.exists())

    def test_import_reports_a_missing_file(self):
        result = self.shelf("import", "missing.csv")

        self.assertEqual(result.returncode, 1)
        self.assertIn("shelf: error: cannot read missing.csv:", result.stderr)


class UsageTest(ShelfTestCase):
    def test_a_missing_command_is_a_usage_error(self):
        result = self.shelf()

        self.assertEqual(result.returncode, 2)
        self.assertIn("usage: shelf", result.stderr)
