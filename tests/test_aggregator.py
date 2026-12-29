import contextlib
import io
import tempfile
import unittest
from pathlib import Path

from aggregator import OUTPUT_FILE, aggregate_code, generate_tree


class AggregatorTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / "project"
        self.root.mkdir()

    def write(self, name, content):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        return path

    def export(self):
        with contextlib.redirect_stdout(io.StringIO()):
            return aggregate_code(self.root).read_text(encoding="utf-8")

    def test_sorted_and_repeatable_output(self):
        self.write("z/b.py", "B")
        self.write("a/c.py", "C")
        self.write("a/a.py", "A")
        first = self.export()
        self.assertLess(first.index("PROGRAM: a/a.py"), first.index("PROGRAM: a/c.py"))
        self.assertLess(first.index("PROGRAM: a/c.py"), first.index("PROGRAM: z/b.py"))
        self.assertEqual(first, self.export())
        self.assertTrue((self.root / OUTPUT_FILE).is_file())

    def test_excludes_snapshots_secrets_and_data(self):
        for name in (
            "Code.txt", OUTPUT_FILE, "Data/private.txt", ".streamlit/secrets.toml",
            "secrets.toml", ".venv/lib.py", ".pytest_cache/log.txt",
        ):
            self.write(name, "DO_NOT_EXPORT")
        self.write("README.md", "safe")
        result = self.export()
        self.assertNotIn("DO_NOT_EXPORT", result)
        self.assertNotIn("Code.txt", generate_tree(self.root))
        self.assertIn("PROGRAM: README.md", result)

    def test_does_not_follow_symlinks(self):
        outside = Path(self.temp.name) / "outside"
        outside.mkdir()
        private = outside / "private.txt"
        private.write_text("OUTSIDE_CONTENT", encoding="utf-8")
        try:
            (self.root / "linked.txt").symlink_to(private)
            (self.root / "linked_dir").symlink_to(outside, target_is_directory=True)
        except (OSError, NotImplementedError):
            self.skipTest("Symbolic links unavailable")
        self.assertNotIn("OUTSIDE_CONTENT", self.export())
        self.assertNotIn("linked", generate_tree(self.root))


if __name__ == "__main__":
    unittest.main()
