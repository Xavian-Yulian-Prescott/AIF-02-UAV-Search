"""AIF-02 v2. Fixed candidate set, transparent policy and paired evaluation."""
import math
import random
from collections import defaultdict
from statistics import mean

METHODS = ("A", "B", "C", "D", "E", "E_fixed", "W", "R")
VALUE = {"match": 1, "mismatch": -1, "unknown": 0}


def rank(labels, checks, method="D"):
    """No ground truth input. Preserve vetoed candidates for possible review."""
    if method not in ("C", "D", "W", "R"):
        raise ValueError(method)
    if len(set(labels)) != len(labels) or len(labels) != len(checks):
        raise ValueError("candidate mismatch")
    if not labels:
        return {"label": None, "order": [], "weights": [], "scores": {}}
    if not checks[0] or any(len(row) != len(checks[0]) for row in checks):
        raise ValueError("non-rectangular checks")
    weights = []
    for column in zip(*checks):
        for state, r in column:
            if state not in VALUE or r not in (0, .5, 1) or (r == 0) != (state == "unknown"):
                raise ValueError("invalid evidence")
        yes = sum(s == "match" for s, _ in column)
        no = sum(s == "mismatch" for s, _ in column)
        # Gini impurity scaled to [0,1], ignoring unknown votes.
        weights.append(1 + 4*yes*no/max(1, yes+no)**2 if method in ("D", "W") else 1)
    scores = {}
    veto = set()
    for label, row in zip(labels, checks):
        if ("mismatch", 1) in map(tuple, row):
            veto.add(label)
        scores[label] = sum(w * VALUE[s] * (r if method in ("D", "R") else 1)
                            for w, (s, r) in zip(weights, row)) / sum(weights)
    order = sorted(labels, key=lambda k: (k in veto, -scores[k]))
    top = order[0]
    return {"label": top if top not in veto and scores[top] > 0 else None,
            "order": order, "weights": weights, "scores": scores}


def choose_review(labels, checks, fixed=False):
    """Return candidate and zero-based condition index. Only location varies."""
    result = rank(labels, checks)
    top = result["order"][:2]
    if not top:
        return None
    if fixed:
        return top[0], None
    options = []
    for label in top:
        row = checks[labels.index(label)]
        other = checks[labels.index(top[-1] if label == top[0] else top[0])]
        for j, (state, r) in enumerate(row):
            relevant = state != other[j][0] or state == "unknown"
            priority = result["weights"][j] * (1-r) * (2 if relevant else 1)
            options.append((priority, label, j))
    priority, label, j = max(options, key=lambda x: x[0])
    return (label, j) if priority else (top[0], None)


def iou(a, b):
    def area(box):
        x, y, u, v = box
        return max(0, u-x)*max(0, v-y)
    common = area([max(a[0], b[0]), max(a[1], b[1]), min(a[2], b[2]), min(a[3], b[3])])
    return common/(area(a)+area(b)-common)


def validate_splits(rows):
    ids, images = set(), {}
    for row in rows:
        split = row["split"]
        if split not in ("mve_30", "full_eval", "no_target"):
            raise ValueError("unexpected split")
        if row["id"] in ids or images.setdefault(row["source_image"], split) != split:
            raise ValueError("duplicate ID or source image leakage")
        ids.add(row["id"])
        if (row["gt_bbox"] is None) != (split == "no_target"):
            raise ValueError("invalid target count")
        for box in [row["gt_bbox"]] + [x["bbox"] for x in row.get("candidates", [])]:
            if box is not None:
                x, y, u, v = box
                if not (0 <= x < u <= row["img_width"] and 0 <= y < v <= row["img_height"]):
                    raise ValueError("invalid xyxy")


def score(row, key):
    boxes = {c["label"]: c["bbox"] for c in row["candidates"]}
    p = row["predictions"][key]
    if len(boxes) != len(row["candidates"]) or None in boxes:
        raise ValueError("invalid candidate labels")
    if p["label"] is not None and p["label"] not in boxes:
        raise ValueError("map parse failure to null label with error")
    box = boxes.get(p["label"])
    if row["gt_bbox"] is None:
        return (p["error"] is None and box is None), None
    overlap = iou(box, row["gt_bbox"]) if box and p["error"] is None else 0.
    return overlap >= .5, overlap


def summarize(rows):
    validate_splits(rows)
    positives = [r for r in rows if r["split"] == "full_eval"]
    negatives = [r for r in rows if r["split"] == "no_target"]
    if not positives or len(rows) != len(positives)+len(negatives):
        raise ValueError("held-out evaluation only")
    for row in rows:
        for key in METHODS:
            p = row["predictions"][key]
            expected = int(bool(row["candidates"]) and key in ("E", "E_fixed"))
            if p["reviews"] != expected and not (
                    p["error"] and p["reviews"] == 0 and expected == 1):
                raise ValueError("review budget mismatch")
            for field in ("seconds", "tokens"):
                n = p[field]
                if n is not None and (not math.isfinite(n) or n < 0):
                    raise ValueError(field)

    def aggregate(group):
        stats = {}
        for key in METHODS:
            preds = [r["predictions"][key] for r in group]
            hits, overlaps = zip(*(score(r, key) for r in group))
            s = {"n": len(group), "error_rate": mean(p["error"] is not None for p in preds)}
            for field in ("seconds", "tokens", "reviews"):
                vals = [p[field] for p in preds]
                s[field] = None if None in vals else mean(vals)
            if overlaps[0] is None:
                s.update(reject=mean(hits), false_alarm=mean(
                    p["error"] is None and p["label"] is not None for p in preds))
            else:
                s.update(acc=mean(hits), miou=mean(overlaps))
            stats[key] = s
        return stats

    counts = dict.fromkeys(("gain", "loss", "both", "neither"), 0)
    clusters = defaultdict(list)
    for row in positives:
        e, f = (score(row, k)[0] for k in ("E", "E_fixed"))
        counts[("neither", "loss", "gain", "both")[2*int(e)+int(f)]] += 1
        clusters[row["source_image"]].append(int(e)-int(f))
    delta = 100*(counts["gain"]-counts["loss"])/len(positives)
    rng = random.Random(2026)
    groups = [(sum(v), len(v)) for v in clusters.values()]
    draws = []
    if len(groups) > 1:
        for _ in range(2000):
            diffs, sizes = zip(*rng.choices(groups, k=len(groups)))
            draws.append(100*sum(diffs)/sum(sizes))
        draws.sort()
    counts.update(delta_pp=delta, images=len(groups),
                  ci95_pp=[draws[49], draws[1949]] if draws else None)
    return {"full_eval": aggregate(positives),
            "no_target": aggregate(negatives) if negatives else {},
            "paired": counts,
            "coverage": mean(any(iou(c["bbox"], r["gt_bbox"]) >= .5
                                 for c in r["candidates"]) for r in positives),
            "by_category": {cat: aggregate([r for r in positives if r["category"] == cat])
                            for cat in sorted({r["category"] for r in positives})}}
