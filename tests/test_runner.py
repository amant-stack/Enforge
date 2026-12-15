import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from runner.models import extract_code  # noqa: E402


class TestExtract(unittest.TestCase):
    def test_fenced(self):
        self.assertEqual(extract_code("Sure:\n```python\ndef f():\n    return 1\n```\nDone"), "def f():\n    return 1\n")

    def test_plain(self):
        self.assertEqual(extract_code("def f(): pass"), "def f(): pass\n")

    def test_longest_block(self):
        t = "```\nx=1\n```\n```python\ndef f():\n    return 2\n```"
        self.assertIn("def f", extract_code(t))


if __name__ == "__main__":
    unittest.main()
