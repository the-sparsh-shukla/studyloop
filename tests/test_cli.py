import io
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from studyloop.cli import main


class CliTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = str(Path(self.tmp.name) / "studyloop.json")
        self.base = ["--db", self.db, "--today", "2026-12-16"]

    def tearDown(self):
        self.tmp.cleanup()

    def run_cli(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = main([*self.base, *args])
        return code, out.getvalue(), err.getvalue()

    def test_full_flow(self):
        code, out, _ = self.run_cli("add", "Process Scheduling", "Operating Systems",
                                    "--exam", "2026-12-17")
        self.assertEqual(code, 0)
        self.assertIn("added Process Scheduling", out)

        code, out, _ = self.run_cli("due")
        self.assertEqual(code, 0)
        self.assertIn("due today", out)

        code, out, _ = self.run_cli("done", "Process Scheduling", "--quality", "4")
        self.assertEqual(code, 0)
        self.assertIn("next in 1d on 2026-12-17", out)

        code, out, _ = self.run_cli("due")
        self.assertIn("all clear", out)

        code, out, _ = self.run_cli("stats")
        self.assertIn("topics: 1 across 1 subject(s)", out)
        self.assertIn("streak: 1 day(s)", out)

        code, out, _ = self.run_cli("remove", "Process Scheduling")
        self.assertEqual(code, 0)
        self.assertIn("removed Process Scheduling", out)

    def test_duplicate_add_reports_error(self):
        self.run_cli("add", "Paging", "Operating Systems")
        code, _, err = self.run_cli("add", "Paging", "Operating Systems")
        self.assertEqual(code, 2)
        self.assertIn("error:", err)

    def test_done_unknown_topic_reports_error(self):
        code, _, err = self.run_cli("done", "Ghost")
        self.assertEqual(code, 2)
        self.assertIn("no topic titled 'Ghost'", err)

    def test_empty_due_is_friendly(self):
        code, out, _ = self.run_cli("due")
        self.assertEqual(code, 0)
        self.assertIn("all clear", out)

    def test_invalid_quality_rejected_by_parser(self):
        with redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit) as ctx:
                main([*self.base, "done", "Paging", "--quality", "9"])
        self.assertEqual(ctx.exception.code, 2)


if __name__ == "__main__":
    unittest.main()
