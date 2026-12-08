import io
import os
import tempfile
import unittest
from contextlib import redirect_stdout
from datetime import date
from pathlib import Path

from erasure.cli import main
from erasure.tracker import Tracker


class TrackerTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = Path(self.tmp.name) / "t.db"

    def tearDown(self):
        self.tmp.cleanup()

    def test_add_and_extend(self):
        with Tracker(self.db) as t:
            rid = t.add("spotify", "Spotify", "erasure", date(2026, 12, 8))
            self.assertEqual(t.all()[0].deadline, date(2027, 1, 8))
            t.update_status(rid, "extended")
            self.assertEqual(t.all()[0].deadline, date(2027, 3, 8))

    def test_bad_status(self):
        with Tracker(self.db) as t:
            rid = t.add("spotify", "Spotify", "erasure")
            with self.assertRaises(ValueError):
                t.update_status(rid, "lost")
            with self.assertRaises(KeyError):
                t.update_status(999, "completed")


class CliTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        os.environ["ERASURE_HOME"] = self.tmp.name

    def tearDown(self):
        os.environ.pop("ERASURE_HOME", None)
        self.tmp.cleanup()

    def run_cli(self, *argv):
        buf = io.StringIO()
        with redirect_stdout(buf):
            main(list(argv))
        return buf.getvalue()

    def test_list(self):
        out = self.run_cli("list")
        self.assertIn("spotify", out)

    def test_request_and_status(self):
        out = self.run_cli("request", "spotify", "--name", "Ada", "--email", "ada@example.com", "--track")
        self.assertIn("Article 17", out)
        status = self.run_cli("status")
        self.assertIn("Spotify", status)

    def test_audit(self):
        reply = Path(self.tmp.name) / "reply.txt"
        reply.write_text("Your data has been deleted.")
        out = self.run_cli("audit", str(reply))
        self.assertIn("Reply completeness", out)


if __name__ == "__main__":
    unittest.main()
