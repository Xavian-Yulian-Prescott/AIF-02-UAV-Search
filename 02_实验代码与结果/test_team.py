import unittest
from copy import deepcopy
from team import assignments, combine
from policy import METHODS


class DistributionTests(unittest.TestCase):
    """In-memory test only. No scores are exported."""
    def setUp(self):
        self.run = dict(run_id="test", model_id="fixture",
                        config=dict(code_version="x", generator="test", prompts_version="v",
                                    resolution=100, budget=1, seed=0, crop_size=30, retry_limit=0))
        self.ds = {"samples": [dict(id=str(i), source_image=str(i//2), img_width=100,
                  img_height=100, image_rel_path=str(i//2)+".jpg", query_en="car",
                  category="fine_attribute", split=s, gt_bbox=None if s=="no_target" else [0,0,50,50])
                  for i,s in enumerate(("full_eval","full_eval","no_target","no_target","mve_30"))]}
        self.tasks = assignments(self.ds,self.run,2)
        self.parts = deepcopy(self.tasks)
        for part in self.parts:
            part.update(is_mock=False, items=[])
            for r in part.pop("jobs"):
                checks = [[["match",1]]]
                preds = {}
                for k in METHODS:
                    review = k in ("E","E_fixed")
                    preds[k] = dict(label="1", error=None, seconds=0, tokens=None, reviews=int(review))
                    if review:
                        preds[k]["review"] = dict(label="1", before=checks[0], after=checks[0],
                                                   reason="test",crop_rel_path="crops/test.jpg")
                part["items"].append(dict(id=r["id"], predictions=preds, conditions=["car"],
                                       checks=checks, candidates=[dict(label="1",bbox=[0,0,50,50])]))

    def merge(self):
        return combine(self.ds,self.run,2,self.parts)

    def test_blind_and_paired(self):
        for task in self.tasks:
            self.assertEqual(len(set(x["image_rel_path"] for x in task["jobs"])),1)
            for x in task["jobs"]:
                self.assertFalse({"gt_bbox","split","category"} & x.keys())
        self.parts.reverse()
        data = self.merge()
        self.assertEqual(len(data["items"]),4)
        self.assertEqual(data["summary"]["no_target"]["A"]["false_alarm"],1)

    def test_mixed_runs(self):
        self.parts[0]["model_id"] = "different"
        with self.assertRaises(ValueError):
            self.merge()

    def test_duplicate(self):
        self.parts[0]["items"] *= 2
        with self.assertRaises(ValueError):
            self.merge()

    def test_missing(self):
        self.parts.pop()
        with self.assertRaises(ValueError):
            self.merge()

    def test_mock(self):
        self.parts[0]["is_mock"] = True
        with self.assertRaises(ValueError):
            self.merge()

    def test_early_failure(self):
        r = self.parts[0]["items"][0]
        r["checks"] = []
        for k in ("C","W","R","D","E","E_fixed"):
            r["predictions"][k].update(label=None,error="parse",reviews=0,review=None)
        self.assertEqual(len(self.merge()["items"]),4)

    def test_wrong_region(self):
        self.parts[0]["items"][0]["predictions"]["E"]["review"]["label"] = "2"
        with self.assertRaises(ValueError):
            self.merge()
