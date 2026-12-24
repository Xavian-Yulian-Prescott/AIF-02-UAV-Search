"""Offline assignment and collection. Never invokes an API. Python 3.10+."""
from pathlib import Path
from collections import defaultdict
from argparse import ArgumentParser
import json
import hashlib
import random

from policy import METHODS, validate_splits, rank, choose_review, summarize


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def save(path, obj):
    with Path(path).open("x", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, allow_nan=False, indent=2)


def assignments(manifest, settings, count):
    if count < 1 or not settings["run_id"] or not settings["model_id"]:
        raise ValueError("invalid workers/run/model")
    cfg = settings["config"]
    for k in ("code_version", "generator", "prompts_version", "resolution",
              "budget", "seed", "crop_size", "retry_limit"):
        if k not in cfg or cfg[k] in (None, ""):
            raise ValueError("missing config: "+k)
    rows = manifest["samples"]
    validate_splits(rows)
    groups = defaultdict(list)
    for r in rows:
        if r["split"] != "mve_30":
            groups[r["source_image"]].append(r)
    if len(groups) < count:
        raise ValueError("too many workers or no held-out images")
    # No labels, target counts, splits, Chinese glosses or showcase tags in jobs.
    digest = hashlib.sha256(json.dumps(rows, ensure_ascii=False, sort_keys=True).encode()).hexdigest()
    tasks = [dict(schema_version=2, run_id=settings["run_id"], model_id=settings["model_id"],
                  config=cfg, manifest_sha256=digest, workers=count, part=i+1, jobs=[])
             for i in range(count)]
    images = sorted(groups)
    random.Random(cfg["seed"]).shuffle(images)
    for name in sorted(images, key=lambda s: -len(groups[s])):
        bucket = min(tasks, key=lambda t: len(t["jobs"]))
        for r in groups[name]:
            bucket["jobs"].append({k: r[k] for k in
                                   ("id", "image_rel_path", "img_width", "img_height", "query_en")})
    return tasks


def check_row(row):
    preds = row["predictions"]
    if set(preds) != set(METHODS):
        raise ValueError("missing or extra method")
    labels = [c["label"] for c in row["candidates"]]
    if any(not isinstance(s, str) or not s or s == "NONE" for s in labels):
        raise ValueError("use nonempty string candidate labels")
    checks = row["checks"]
    if labels and not checks and all(preds[k]["error"] for k in ("C","W","R","D","E","E_fixed")):
        if any(preds[k]["label"] is not None for k in ("C","W","R","D","E","E_fixed")):
            raise ValueError("no guesses after failed verification")
    elif labels and (not checks or not row["conditions"] or
                   len(row["conditions"]) != len(checks[0])):
        raise ValueError("conditions/checks mismatch")
    for key, p in preds.items():
        if p["error"] is not None:
            if p["label"] is not None or not isinstance(p["error"], str) or not p["error"].strip():
                raise ValueError("failed inference needs error text and null label")
        if key in ("C","W","R","D") and p["error"] is None:
            if p["label"] != rank(labels, checks, key)["label"]:
                raise ValueError("score mismatch: "+key)
    for key in ("E","E_fixed"):
        p = preds[key]
        if p["error"] is not None:
            continue
        review = p["review"]
        choice = choose_review(labels, checks, fixed=key=="E_fixed")
        if not choice:
            if review is not None or p["label"] is not None:
                raise ValueError("review without candidate")
            continue
        if not review or review["label"] != choice[0]:
            raise ValueError("wrong review location")
        i = labels.index(choice[0])
        if review["before"] != checks[i] or not review["reason"] or not review["crop_rel_path"]:
            raise ValueError("review provenance missing")
        updated = list(checks)
        updated[i] = review["after"]
        if p["label"] != rank(labels, updated)["label"]:
            raise ValueError("review ranking mismatch")
    a, b = preds["E"], preds["E_fixed"]
    if labels and a["error"] is None and b["error"] is None:
        if a["review"]["label"] == b["review"]["label"] and a["review"]["after"] != b["review"]["after"]:
            raise ValueError("same region: reuse the same observation")


def combine(manifest, settings, count, parts):
    tasks = assignments(manifest, settings, count)
    expected = {t["part"]: t for t in tasks}
    truth = {r["id"]: r for r in manifest["samples"]}
    merged = {}
    for part in parts:
        task = expected.pop(part["part"], None)
        if not task or part["is_mock"] is not False:
            raise ValueError("duplicate, unexpected or mock part")
        if any(part[k] != v for k, v in task.items() if k != "jobs"):
            raise ValueError("inconsistent frozen settings or manifest")
        ids = {r["id"] for r in task["jobs"]}
        for answer in part["items"]:
            rid = answer["id"]
            if rid not in ids:
                raise ValueError("unexpected or duplicate id: "+str(rid))
            ids.remove(rid)
            if set(answer) - {"id","candidates","conditions","checks","evidence","predictions"}:
                raise ValueError("send predictions only, not metadata or truth")
            row = dict(truth[rid], **answer)
            check_row(row)
            merged[rid] = row
        if ids:
            raise ValueError("missing predictions")
    if expected:
        raise ValueError("missing parts")
    rows = [merged[k] for k in truth if k in merged]
    return dict(schema_version=2, is_mock=False, run_id=settings["run_id"],
                model_id=settings["model_id"], config=settings["config"],
                manifest_sha256=tasks[0]["manifest_sha256"], items=rows, summary=summarize(rows))


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["split", "merge"])
    parser.add_argument("manifest", type=Path)
    parser.add_argument("settings", type=Path)
    parser.add_argument("workers", type=int)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--opening", help="optional presentation ID after evaluation")
    args = parser.parse_args()
    dataset, run = read(args.manifest), read(args.settings)
    if args.action == "split":
        tasks = assignments(dataset, run, args.workers)
        args.folder.mkdir(parents=True, exist_ok=False)
        for task in tasks:
            save(args.folder / f"job-{task['part']}.json", task)
            print(task["part"], len(task["jobs"]))
    else:
        parts = [read(p) for p in sorted(args.folder.glob("part-*.json"))]
        result = combine(dataset, run, args.workers, parts)
        if args.opening:
            row = next((r for r in result["items"] if str(r["id"]) == args.opening
                        and r["split"] == "full_eval" and len(r["candidates"]) >= 2
                        and all(p["error"] is None for p in r["predictions"].values())), None)
            if not row:
                parser.error("opening needs a complete single-target case with >=2 candidates")
            row["showcase_tag"] = "opening_candidate"
        save(args.folder / "eval_results.json", result)
        print(result["summary"]["paired"])
