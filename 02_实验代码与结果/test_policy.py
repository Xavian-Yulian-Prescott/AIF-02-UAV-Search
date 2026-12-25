import copy
import sys
import unittest
from pathlib import Path

from policy import choose_review, rank, score, summarize, validate_splits

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "04_互动网页Demo"))
from build_review import fixture, prepare


class PolicyTests(unittest.TestCase):
    def setUp(self):
        self.row = fixture()["items"][0]
        self.labels = ["1", "2", "3"]

    def test_selection(self):
        checks = self.row["checks"]
        self.assertEqual(rank(self.labels, checks)["label"], "3")
        self.assertEqual(choose_review(self.labels, checks), ("2", 1))
        self.assertEqual(choose_review(self.labels, checks, True), ("3", None))
        self.assertEqual(choose_review([], []), None)

    def test_ablation(self):
        m, u, n = ("match", 1), ("unknown", 0), ("mismatch", .5)
        checks = [[m, n], [m, m]]
        self.assertEqual(rank(["1","2"], checks, "C")["scores"]["1"], 0)
        self.assertGreater(rank(["1","2"], checks, "R")["scores"]["1"], 0)
        self.assertEqual(rank(["1","2"], checks, "W")["weights"], [1,2])
        self.assertIsNone(rank(["1"], [[u]])["label"])
        self.assertIsNone(rank(["1"], [[m, m, ("mismatch", 1)]])["label"])
        with self.assertRaises(ValueError):
            rank(["1"], [[("unknown", 1)]])

    def test_pair(self):
        b = copy.deepcopy(self.row)
        b.update(id="b", source_image="b")
        b["predictions"]["E_fixed"]["label"] = "1"
        s = summarize([self.row,b])
        self.assertEqual(s["paired"]["delta_pp"], 50)
        self.assertEqual(s["paired"]["gain"], 1)
        self.assertEqual(s["coverage"], 1)
        b["predictions"]["E"]["reviews"] = 0
        with self.assertRaises(ValueError):
            summarize([self.row,b])

    def test_error_is_not_rejection(self):
        b = copy.deepcopy(self.row)
        b.update(id="b", source_image="b", gt_bbox=None, split="no_target")
        b["predictions"]["A"].update(label=None,error="timeout")
        b["predictions"]["B"]["label"] = None
        s = summarize([self.row,b])["no_target"]
        self.assertEqual(s["A"]["reject"], 0)
        self.assertEqual(s["B"]["reject"], 1)
        self.assertEqual(s["D"]["false_alarm"], 1)

    def test_threshold(self):
        self.row["gt_bbox"] = [420,160,465,310]
        self.assertEqual(score(self.row, "A"), (True,.5))

    def test_leakage(self):
        with self.assertRaises(ValueError):
            validate_splits([self.row,dict(self.row,id="other",split="mve_30")])

    def test_rehearsal(self):
        self.assertIsNone(prepare(fixture())["summary"])
