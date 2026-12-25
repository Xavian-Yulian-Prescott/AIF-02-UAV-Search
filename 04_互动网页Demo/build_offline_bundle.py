"""AIF-02 v2. Offline packer for Python 3.10+. No network or external packages."""
import argparse
import base64
import hashlib
import json
import math
import random
import re
import struct
import sys
import tempfile
from pathlib import Path
from statistics import mean

HERE = Path(__file__).resolve().parent
DATASET = HERE.parent / "01_数据与协议"
RUN = HERE.parent / "02_实验代码与结果"
METHODS = ("A", "B", "C", "D", "E", "E_fixed", "W", "R")
VALUES = {"match": 1, "mismatch": -1, "unknown": 0}
FIELDS = ("id", "source_image", "split", "category", "img_width", "img_height",
          "thumb_rel_path", "query_en", "query_zh", "gt_bbox")
CONFIG = ("resolution", "budget", "crop_size", "code_version", "generator",
          "prompts_version", "seed", "retry_limit")
SENSITIVE = re.compile(r"(?i)(?:api[_-]?key|password|authorization|bearer\s+|"
                       r"access[_-]?token|secret[_-]?key|sk-[\w-]{16,}|(?<![a-z])[a-z]:[\\/](?!/)|/home/|/Users/)")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read(path):
    if not path.is_file():
        raise ValueError(f"缺少文件 {path}")
    return path.read_text(encoding="utf-8-sig")


def string(x):
    return isinstance(x, str) and bool(x.strip())


def finite(x):
    return type(x) in (float, int) and math.isfinite(x)


def check_box(b, w, h):
    require(isinstance(b, list) and len(b) == 4 and all(map(finite, b))
            and 0 <= b[0] < b[2] <= w and 0 <= b[1] < b[3] <= h,
            f"原图 xyxy 越界或无效 {b}")


def iou(a, b):
    def area(box):
        return (box[2]-box[0])*(box[3]-box[1])
    inter = math.prod(max(0, min(a[i+2], b[i+2])-max(a[i], b[i])) for i in (0, 1))
    return inter / (area(a) + area(b) - inter)


def validate_manifest(samples):
    ids, groups, held = set(), {}, {}
    for row in samples:
        k, split, image = row["id"], row["split"], row["source_image"]
        require(string(k) and k not in ids, f"样本 ID 为空或重复 {k}")
        ids.add(k)
        require(split in ("full_eval", "no_target", "mve_30"), f"{k} 未知划分")
        require(string(image) and groups.setdefault(image, split) == split, f"{k} 源图跨集合")
        w, h = row["img_width"], row["img_height"]
        require(all(type(t) is int and t > 0 for t in (w, h)), f"{k} 原图尺寸无效")
        require((row["gt_bbox"] is None) == (split == "no_target"), f"{k} 真值与划分不符")
        if row["gt_bbox"] is not None:
            check_box(row["gt_bbox"], w, h)
        if split != "mve_30":
            held[k] = row
    require(any(r["split"] == "full_eval" for r in held.values()), "缺少 full_eval 样本")
    return held


def rank(labels, checks, method="D"):
    if not labels:
        return None, [], []
    weights = []
    for col in zip(*checks):
        yes = sum(c[0] == "match" for c in col)
        no = sum(c[0] == "mismatch" for c in col)
        weights.append(1 + 4*yes*no/max(1, yes+no)**2 if method in ("D", "W") else 1)
    scores, veto = {}, set()
    for label, row in zip(labels, checks):
        if ["mismatch", 1] in row:
            veto.add(label)
        scores[label] = sum(w*VALUES[s]*(r if method in ("D", "R") else 1)
                            for w, (s, r) in zip(weights, row))/sum(weights)
    order = sorted(labels, key=lambda k: (k in veto, -scores[k]))
    top = order[0]
    return top if top not in veto and scores[top] > 0 else None, order, weights


def check_cells(row, n):
    require(isinstance(row, list) and len(row) == n, "核验列数不符")
    for state, reliability in row:
        require(state in VALUES and finite(reliability) and reliability in (0, .5, 1)
                and (state == "unknown") == (reliability == 0), "三值证据或可靠度无效")


def check_strategy(r):
    labels = [c["label"] for c in r["candidates"]]
    checks, conditions, preds = r["checks"], r["conditions"], r["predictions"]
    require(isinstance(conditions, list) and all(map(string, conditions)), "条件必须是有序字符串列表")
    require(isinstance(checks, list), "缺少核验数组")
    failed = labels and not checks
    if failed:
        require(all(preds[k]["error"] for k in METHODS[2:]), "核验失败后仍有派生选择")
    else:
        require(len(checks) == len(labels) and (not labels or conditions), "核验行数或条件异常")
        for row in checks:
            check_cells(row, len(conditions))
        for key in ("C", "D", "W", "R"):
            p = preds[key]
            if p["error"] is None:
                require(rank(labels, checks, key)[0] == p["label"], f"{key} 排序不符")
    if not labels or failed:
        require(all(not preds[k].get("review") and not preds[k]["reviews"] for k in ("E", "E_fixed")),
                "没有可用核验记录却执行了复查")
        return
    _, order, weights = rank(labels, checks)
    top = order[:2]
    priorities = []
    for label in top:
        other = top[-1] if label == top[0] else top[0]
        for j, (state, rel) in enumerate(checks[labels.index(label)]):
            uncertain = state == "unknown" or state != checks[labels.index(other)][j][0]
            priorities.append((weights[j]*(1-rel)*(2 if uncertain else 1), label))
    priority, focus = max(priorities, key=lambda pair: pair[0])
    for key, chosen in (("E", focus if priority else top[0]), ("E_fixed", top[0])):
        p = preds[key]
        v = p.get("review")
        if p["error"] and not v:
            continue
        require(v and v["label"] == chosen and string(v["reason"]), f"{key} 复查选区或原因不符")
        idx = labels.index(chosen)
        require(v["before"] == checks[idx], f"{key} 复查前记录不符")
        if not p["error"]:
            check_cells(v["after"], len(conditions))
            updated = checks.copy()
            updated[idx] = v["after"]
            require(rank(labels, updated)[0] == p["label"], f"{key} 复查后排序不符")
    e, f = (preds[k].get("review") for k in ("E", "E_fixed"))
    if e and f and e["label"] == f["label"] and not any(preds[k]["error"] for k in ("E", "E_fixed")):
        require(e["after"] == f["after"], "相同选区的复查结果不一致")


def prepare(row, sample):
    for field in FIELDS:
        require(field not in row or row[field] == sample[field], f"清单字段不一致 {field}")
    r = {key: sample[key] for key in FIELDS}
    require(string(r["query_en"]) and string(r["query_zh"]), "缺少题目")
    r["showcase_tag"] = row.get("showcase_tag")
    r["conditions"], r["checks"] = row["conditions"], row["checks"]
    r["candidates"] = []
    labels = set()
    for c in row["candidates"]:
        k = c["label"]
        require(string(k) and re.fullmatch(r"[1-9][0-9]*", k) and k not in labels, "候选编号须为不重复的正整数字符串")
        labels.add(k)
        check_box(c["bbox"], r["img_width"], r["img_height"])
        r["candidates"].append({"label": k, "bbox": c["bbox"]})
    if row.get("evidence"):
        ev = row["evidence"]
        require(len(ev) == len(r["checks"]) and all(len(a) == len(r["conditions"]) and
                all(v is None or isinstance(v, str) for v in a) for a in ev), "evidence 形状错误")
        r["evidence"] = ev
    r["predictions"] = {}
    for k in METHODS:
        p = row["predictions"][k]
        label, err = p["label"], p["error"]
        require((err is None and (label is None or label in labels)) or (string(err) and label is None),
                f"{k} 非法预测或错误状态")
        expected = int(k in ("E", "E_fixed") and bool(labels))
        require(type(p["reviews"]) is int and (p["reviews"] == expected or (err and p["reviews"] == 0)),
                f"{k} 复查次数不符")
        for key in ("seconds", "tokens"):
            v = p[key]
            require(v is None or (finite(v) and v >= 0), f"{k} 成本无效")
        out = {f: p[f] for f in ("label", "error", "seconds", "tokens", "reviews")}
        if k in ("E", "E_fixed"):
            review = p.get("review")
            out["review"] = None
            if review:
                out["review"] = {f: review.get(f) for f in ("label", "reason", "crop_rel_path", "before", "after")}
            require(err or bool(review) == bool(labels), f"{k} 缺少复查或无候选却有复查")
        r["predictions"][k] = out
    check_strategy(r)
    return r


def summarize(items):
    positive = [r for r in items if r["split"] == "full_eval"]
    negative = [r for r in items if r["split"] == "no_target"]

    def score(r, k):
        p = r["predictions"][k]
        if r["gt_bbox"] is None:
            return p["error"] is None and p["label"] is None, None
        box = next((c["bbox"] for c in r["candidates"] if c["label"] == p["label"]), None)
        value = iou(box, r["gt_bbox"]) if box else 0.
        return value >= .5, value

    def group(rows):
        stats = {}
        for k in METHODS:
            preds = [r["predictions"][k] for r in rows]
            hits, overlaps = zip(*(score(r, k) for r in rows))
            g = dict(n=len(rows), error_rate=mean(p["error"] is not None for p in preds))
            for field in ("seconds", "tokens", "reviews"):
                vals = [p[field] for p in preds]
                g[field] = None if None in vals else mean(vals)
            if overlaps[0] is None:
                g.update(reject=mean(hits), false_alarm=mean(
                    p["error"] is None and p["label"] is not None for p in preds))
            else:
                g.update(acc=mean(hits), miou=mean(overlaps))
            stats[k] = g
        return stats

    counts = dict(gain=0, loss=0, both=0, neither=0)
    clusters = {}
    for r in positive:
        e, f = (int(score(r, k)[0]) for k in ("E", "E_fixed"))
        counts[("neither", "loss", "gain", "both")[2*e+f]] += 1
        clusters.setdefault(r["source_image"], []).append(e-f)
    groups = [(sum(v), len(v)) for v in clusters.values()]
    draws = []
    if len(groups) > 1:
        rng = random.Random(2026)
        for _ in range(2000):
            diffs, sizes = zip(*rng.choices(groups, k=len(groups)))
            draws.append(100*sum(diffs)/sum(sizes))
        draws.sort()
    counts.update(images=len(groups), delta_pp=100*(counts["gain"]-counts["loss"])/len(positive),
                  ci95_pp=[draws[49], draws[1949]] if draws else None)
    return dict(full_eval=group(positive), no_target=group(negative) if negative else {},
                coverage=mean(any(iou(c["bbox"], r["gt_bbox"]) >= .5 for c in r["candidates"])
                              for r in positive), paired=counts,
                by_category={c: group([r for r in positive if r["category"] == c])
                             for c in sorted({r["category"] for r in positive})})


def compare(src, expected, path="summary"):
    if isinstance(expected, dict):
        require(isinstance(src, dict), f"{path} 缺失或格式错误")
        for k, value in expected.items():
            require(k in src, f"缺少 {path}.{k}")
            compare(src[k], value, path+"."+k)
    elif isinstance(expected, list):
        require(isinstance(src, list) and len(src) == len(expected), f"{path} 维度不符")
        for i, value in enumerate(expected):
            compare(src[i], value, f"{path}[{i}]")
    elif finite(expected):
        require(finite(src) and math.isclose(src, expected, rel_tol=1e-10, abs_tol=1e-10), f"{path} 与逐题统计不符")
    else:
        require(src == expected, f"{path} 与逐题统计不符")


def matching_fields(src, expected):
    if isinstance(expected, dict):
        return {k: matching_fields(src[k], v) for k, v in expected.items()}
    return src


def dimensions(raw):
    if raw.startswith(b"\x89PNG\r\n\x1a\n") and raw[12:16] == b"IHDR" and b"IEND" in raw[-16:]:
        return "png", *struct.unpack_from(">II", raw, 16)
    if raw.startswith(b"\xff\xd8") and b"\xff\xd9" in raw[-16:]:
        i = 2
        while i + 8 < len(raw) and raw[i] == 255:
            while i < len(raw) and raw[i] == 255:
                i += 1
            marker = raw[i]
            i += 1
            if marker in (0xc0, 0xc1, 0xc2, 0xc3, 0xc5, 0xc6, 0xc7, 0xc9, 0xca, 0xcb, 0xcd, 0xce, 0xcf):
                h, w = struct.unpack_from(">HH", raw, i+3)
                return "jpeg", w, h
            size = struct.unpack_from(">H", raw, i)[0]
            if size < 2:
                break
            i += size
    raise ValueError("图片无效，需完整 PNG 或 JPEG")


def load_assets(items):
    assets = {}
    sizes = {}

    def embed(root, folder, rel):
        require(string(rel), f"缺少 {folder}/ 图片路径")
        require(not Path(rel).drive and not Path(rel).root and ".." not in Path(rel).parts
                and ":" not in rel, f"图片路径越界 {rel}")
        base, path = (root / folder).resolve(), (root / rel).resolve()
        require(base.is_relative_to(root.resolve()) and path.is_relative_to(base) and
                path.suffix.lower() in (".png", ".jpg", ".jpeg"), f"请使用 {folder}/ 内的 PNG 或 JPEG {rel}")
        require(path.is_file(), f"缺图 {rel}")
        if rel not in assets:
            raw = path.read_bytes()
            mime, w, h = dimensions(raw)
            require(w and h, f"图片尺寸为零 {rel}")
            sizes[rel] = (w, h)
            assets[rel] = "data:image/"+mime+";base64,"+base64.b64encode(raw).decode("ascii")
        return sizes[rel]

    for r in items:
        try:
            w, h = embed(DATASET, "thumbs", r["thumb_rel_path"])
            width, height = r["img_width"], r["img_height"]
            require(abs(w*height-h*width) <= max(width, height), "预览图与原图比例不一致")
            views = {}
            for k in ("E", "E_fixed"):
                p = r["predictions"][k]
                v = p.get("review")
                if not v:
                    continue
                path = v["crop_rel_path"]
                w, h = embed(RUN, "crops", path)
                require(w == h, f"{k} 裁剪不是正方形 {path}")
                views[k] = (v["label"], path)
            if len(views) == 2:
                a, b = views.values()
                require(sizes[a[1]] == sizes[b[1]], "两组复查图尺寸不同")
                if a[0] == b[0]:
                    require(assets[a[1]] == assets[b[1]], "相同选区未复用同一张裁剪")
        except (ValueError, OSError, IndexError, struct.error) as ex:
            raise ValueError(f"{r['id']} · {ex}") from ex
    return assets


def real_bundle():
    files = (DATASET / "dataset_manifest.json", RUN / "eval_results.json")
    missing = [str(f) for f in files if not f.is_file()]
    require(not missing, "缺少文件 " + "、".join(missing))
    manifest, data = [json.loads(read(f)) for f in files]
    require(data["schema_version"] == 2 and data["is_mock"] is False, "正式输入必须为 v2 且 is_mock=false")
    require(string(data["model_id"]) and string(data["run_id"]), "缺少 model_id 或 run_id")
    require(isinstance(data["config"], dict) and data["config"].get("budget") not in (None, ""), "缺少 config.budget")
    samples = manifest["samples"]
    held = validate_manifest(samples)
    if "manifest_sha256" in data:
        digest = hashlib.sha256(json.dumps(samples, ensure_ascii=False, sort_keys=True).encode()).hexdigest()
        require(data["manifest_sha256"] == digest, "manifest_sha256 与清单不符")
    rows = data["items"]
    require(len(rows) == len(held) and {r["id"] for r in rows} == set(held), "留出集 ID 不完整、重复或含开发集")
    items = []
    for r in rows:
        try:
            items.append(prepare(r, held[r["id"]]))
        except (ValueError, TypeError, KeyError, IndexError) as ex:
            raise ValueError(f"{r['id']} · {ex}") from ex
    opening = [r for r in items if r["showcase_tag"] == "opening_candidate"]
    require(len(opening) == 1 and opening[0]["split"] == "full_eval" and len(opening[0]["candidates"]) >= 2
            and all(not p["error"] for p in opening[0]["predictions"].values()),
            "需要唯一、完整且至少有两个候选的 full_eval 开场题 opening_candidate")
    expected = summarize(items)
    compare(data["summary"], expected)
    payload = {k: data[k] for k in ("schema_version", "is_mock", "run_id", "model_id")}
    payload.update({k: manifest.get(k) for k in ("dataset_name", "source_url", "license")})
    payload.update(config={k: data["config"][k] for k in CONFIG if k in data["config"]},
                   items=items, summary=matching_fields(data["summary"], expected))
    meta = json.dumps(payload, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
    require(not SENSITIVE.search(meta), "发现可能的敏感字段或私人路径，请先脱敏")
    assets = json.dumps(load_assets(items), separators=(",", ":"))
    text = meta[:-1] + ',"assets":' + assets + '}'
    text = text.replace("<", "\\u003c").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")
    return "window.AIF02_DATA = " + text + ";\n"


def build(mock):
    bundle = read(HERE / "mock_data_bundle.js") if mock else real_bundle()
    if mock:
        require(re.search(r"\bis_mock\s*:\s*true\b", bundle), "预览包必须声明 is_mock: true")
    html = read(HERE / "index.html")
    for tag, original, source in (
        ("style", '<link rel="stylesheet" href="styles.css">', read(HERE / "styles.css")),
        ("script", '<script src="app.js"></script>', read(HERE / "app.js")),
        ("script", '<script src="data_bundle.js"></script>', bundle),
    ):
        require(html.count(original) == 1, f"入口引用需恰好一次 {original}")
        require("</"+tag not in source.lower(), f"{tag} 内容含未转义的结束标签")
        html = html.replace(original, f"<{tag}>\n{source}\n</{tag}>")
    with tempfile.TemporaryDirectory(dir=HERE) as tmp:
        paths = []
        for name, text in (("data_bundle.js", bundle), ("demo_offline.html", html)):
            path = Path(tmp) / name
            path.write_text(text, encoding="utf-8", newline="\n")
            paths.append(path)
        for path in paths:
            path.replace(HERE / path.name)
    print("MOCK 骨架预览，非真实实验结果" if mock else "离线真实推理记录")
    print("已生成 data_bundle.js 与 demo_offline.html")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mock", action="store_true", help="用合成预览覆盖本目录两个生成文件")
    try:
        build(parser.parse_args().mock)
    except (OSError, ValueError, TypeError, KeyError, IndexError, AttributeError, OverflowError) as exc:
        print("打包失败 ·", exc, file=sys.stderr)
        sys.exit(1)
