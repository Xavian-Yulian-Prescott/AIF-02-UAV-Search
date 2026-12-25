"""Offline rehearsal and results page. Run with --mock or --results FILE."""
import argparse
import base64
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / "02_实验代码与结果"))
from policy import METHODS, rank, choose_review, summarize, validate_splits


def fixture():
    return {"schema_version": 2, "is_mock": True, "run_id": "rehearsal",
            "model_id": "无模型", "config": {}, "items": [{
                "id": "demo", "source_image": "demo.jpg", "split": "full_eval",
                "category": "spatial_relation", "img_width": 800, "img_height": 450,
                "query_en": "The dark car closest to the white car",
                "query_zh": "哪辆深色车离白车最近？", "gt_bbox": [420, 160, 510, 310],
                "candidates": [{"label": str(i+1), "bbox": [x, 160, x+90, 310]}
                               for i, x in enumerate((75, 250, 420))],
                "conditions": ["深色", "离白车最近"],
                "checks": [[["match", 1], ["mismatch", 1]],
                           [["match", 1], ["unknown", 0]],
                           [["match", 1], ["match", .5]]],
                "showcase_tag": "opening_candidate",
                "predictions": {key: {"label": "3", "error": None, "seconds": None,
                                      "tokens": None, "reviews": int(key in ("E", "E_fixed"))}
                                for key in METHODS}}]}


def prepare(data):
    if data["schema_version"] != 2:
        raise ValueError("expected schema v2")
    rows = data["items"]
    if data["is_mock"] is False:
        dataset = ROOT / "01_数据与协议"
        manifest = json.loads((dataset / "dataset_manifest.json").read_text(encoding="utf-8"))
        validate_splits(manifest["samples"])
        expected = {r["id"]: r for r in manifest["samples"] if r["split"] != "mve_30"}
        if {r["id"] for r in rows} != set(expected):
            raise ValueError("incomplete held-out set")
        for r in rows:
            for k in ("source_image", "split", "category", "gt_bbox", "query_en",
                      "query_zh", "img_width", "img_height", "thumb_rel_path"):
                if r[k] != expected[r["id"]][k]:
                    raise ValueError("manifest mismatch: "+k)
        summary = summarize(rows)
        if data["summary"] != summary:
            raise ValueError("summary differs from policy.summarize")
        if not data["model_id"] or not data["run_id"] or not data["config"]:
            raise ValueError("missing run metadata")
    else:
        summary = None
    row = next(r for r in rows if r.get("showcase_tag") == "opening_candidate"
               and r["split"] == "full_eval" and len(r["candidates"]) >= 2)
    labels = [c["label"] for c in row["candidates"]]
    if len(row["conditions"]) != len(row["checks"][0]):
        raise ValueError("condition mismatch")
    review = choose_review(labels, row["checks"])
    initial = rank(labels, row["checks"])
    image = None
    if summary is not None:
        path = (dataset / row["thumb_rel_path"]).resolve()
        if not path.is_relative_to((dataset / "thumbs").resolve()) or path.suffix.lower() not in (".jpg", ".jpeg", ".png"):
            raise ValueError("expected local preview in thumbs/")
        mime = "png" if path.suffix.lower() == ".png" else "jpeg"
        image = "data:image/"+mime+";base64,"+base64.b64encode(path.read_bytes()).decode()
        if row["predictions"]["E"]["review"]["label"] != review[0]:
            raise ValueError("review differs from policy")
    return dict(mock=data["is_mock"], run=data["run_id"], model=data["model_id"],
                query=row["query_zh"], id=row["id"], boxes=row["candidates"],
                w=row["img_width"], h=row["img_height"], gt=row["gt_bbox"], image=image,
                conditions=row["conditions"], checks=row["checks"], review=review,
                initial=initial, summary=summary, predictions={
                    k: ("运行失败" if p["error"] is not None else p["label"] or "无匹配")
                    for k, p in row["predictions"].items()})


def main():
    parser = argparse.ArgumentParser()
    modes = parser.add_mutually_exclusive_group(required=True)
    modes.add_argument("--mock", action="store_true")
    modes.add_argument("--results", type=Path)
    args = parser.parse_args()
    data = fixture() if args.mock else json.loads(args.results.read_text(encoding="utf-8"))
    if data["is_mock"] is not args.mock:
        parser.error("release input must have is_mock=false")
    payload = json.dumps(prepare(data), ensure_ascii=False, allow_nan=False).replace("<", "\\u003c")
    html = (HERE / "review.template.html").read_text(encoding="utf-8")
    out = HERE / ("rehearsal.html" if args.mock else "review_offline.html")
    out.write_text(html.replace("/*PAYLOAD*/", payload), encoding="utf-8")
    print(out.name)


if __name__ == "__main__":
    main()
