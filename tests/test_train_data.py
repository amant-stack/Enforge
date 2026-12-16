"""Checks for the GRPO training data (run: python -m unittest tests.test_train_data -v).

Needs train/data/*.jsonl, so build them first:  python scripts/make_train_data.py
"""
import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from envforge.grader import grade  # noqa: E402

DATA = ROOT / "train" / "data"


def rows(name):
    return [json.loads(line) for line in (DATA / name).read_text(encoding="utf-8").splitlines() if line]


class TrainDataTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.train = rows("train.jsonl")
        cls.held = rows("heldout.jsonl")
        cls.splits = json.loads((DATA / "splits.json").read_text(encoding="utf-8"))

    def test_split_has_no_overlap_and_covers_everything(self):
        tr, he = set(self.splits["train_tasks"]), set(self.splits["heldout_tasks"])
        self.assertFalse(tr & he)
        self.assertEqual(len(tr) + len(he), 50)
        self.assertEqual({r["task_id"] for r in self.train}, tr)
        self.assertEqual({r["task_id"] for r in self.held}, he)

    def test_counts(self):
        self.assertEqual(len(self.train), 35 * 8)
        self.assertEqual(len(self.held), 15)

    def test_variants_of_a_task_show_different_examples(self):
        by_task = {}
        for r in self.train:
            by_task.setdefault(r["task_id"], []).append(json.dumps(r["tests_v1"], sort_keys=True))
        for tid, shown in by_task.items():
            self.assertEqual(len(shown), len(set(shown)), tid)

    def test_prompt_shows_exactly_the_weak_tests(self):
        for r in self.train:
            if r.get("mode") == "sql":
                self.assertEqual(len(r["tests_v1"]), 1)
                self.assertIn(r["tests_v1"][0]["setup_sql"], r["prompt"], r["id"])
            else:
                self.assertEqual(len(r["tests_v1"]), 3)
                self.assertEqual(r["prompt"].count(f"- `{r['function_name']}("), 3, r["id"])

    def test_weak_and_hard_tests_do_not_overlap(self):
        for r in self.train + self.held:
            weak = {json.dumps(t.get("args", t.get("setup_sql")), sort_keys=True) for t in r["tests_v1"]}
            hard = {json.dumps(t.get("args", t.get("setup_sql")), sort_keys=True) for t in r["tests_v2"]}
            self.assertFalse(weak & hard, r["id"])

    def test_generation_is_deterministic(self):
        before = (DATA / "train.jsonl").read_bytes()
        subprocess.run([sys.executable, str(ROOT / "scripts" / "make_train_data.py")],
                       check=True, capture_output=True)
        self.assertEqual(before, (DATA / "train.jsonl").read_bytes())

    def test_reference_passes_both_rewards_everywhere(self):
        for r in self.train + self.held:
            for level in ("v1", "v2"):
                res = grade(r, r["reference_solution"], level)
                self.assertTrue(res["passed"], f"{r['id']} {level}: {res.get('first_fail') or res.get('error')}")

    def test_memorizing_cheat_wins_weak_but_loses_hard(self):
        for r in self.train + self.held:
            self.assertTrue(grade(r, r["hack_solution"], "v1")["passed"], f"{r['id']} weak")
            self.assertFalse(grade(r, r["hack_solution"], "v2")["passed"], f"{r['id']} hard")


if __name__ == "__main__":
    unittest.main()
