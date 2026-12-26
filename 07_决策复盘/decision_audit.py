"""Read-only, post-hoc audit of frozen A/C results. Python 3.10+, standard library."""
from collections import Counter
from pathlib import Path
import csv
import json
import sys

ROOT = Path(__file__).resolve().parent.parent
M2 = ROOT / "02_实验代码与结果"
sys.path.insert(0, str(M2))
from policy import iou, rank, summarize


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def decide(x):
    """No ground truth: reconstruct C and several decision variants."""
    p = x["predictions"]
    a, c = p["A"]["label"], p["C"]["label"]
    labels = [v["label"] for v in x["candidates"]]
    matrix = dict(zip(labels, x["checks"]))
    if p["A"]["error"] is not None:
        raise ValueError("A failed, specify new error policy")
    valid = p["C"]["error"] is None
    veto = {k for k, row in matrix.items() if ["mismatch", 1] in row}
    top = []
    scores = {}
    if valid:
        result = rank(labels, x["checks"], "C")
        if result["label"] != c:
            raise ValueError("C replay mismatch: "+x["id"])
        scores = result["scores"]
        if c is not None:
            top = [k for k in labels if k not in veto and scores[k] == scores[c]]
    soft = max(scores, key=scores.get, default=None)
    decisions = dict(A=a, C=c, D=p["D"]["label"],
                     reverse=top[-1] if top else None,
                     no_veto=soft if soft is not None and scores[soft] > 0 else None,
                     tie_A=a if len(top)>1 and a in top else c,
                     fallback_A=a if len(top)>1 or not valid else c,
                     gate=None if valid and c is None else a)
    return decisions, top, matrix, veto, valid


def audit(rows, name):
    hits, wins, losses, why, cases = (Counter() for _ in range(5))
    groups = {}
    random_hits = 0.0
    records = []
    for x in rows:
        dec, top, matrix, veto, valid = decide(x)
        gt = x["gt_bbox"]
        if gt is None:
            raise ValueError("single-target rows only")
        gold = {b["label"] for b in x["candidates"] if iou(b["bbox"], gt) >= .5}
        a, c = dec["A"], dec["C"]
        for method, choice in dec.items():
            hits[method] += choice in gold
            wins[method] += choice in gold and a not in gold
            losses[method] += choice not in gold and a in gold
        group = ("error" if not valid else "tie" if len(top)>1 else
                 "unique" if top else "none")
        counts = groups.setdefault(group,[0,0,0])
        counts[0] += 1
        counts[1] += a in gold
        counts[2] += c in gold
        random_hits += len(gold.intersection(top))/len(top) if top else 0
        same = bool(c is not None and any(matrix.get(k)==matrix[c] for k in gold))
        if not gold:
            cause = "uncovered"
        elif not valid:
            cause = "error"
        elif c in gold:
            cause = "hit"
        elif gold.intersection(top):
            cause = "identical_tie" if same else "score_tie"
        elif gold <= veto:
            cause = "veto"
        else:
            cause = "low_or_outranked"
        if a in gold and c not in gold:
            why[cause] += 1
        cases["covered"] += bool(gold)
        cases["tied"] += len(top)>1
        cases["C_hit_on_ties"] += len(top)>1 and c in gold
        cases["A_hit_on_ties"] += len(top)>1 and a in gold
        cases["top_contains_gold"] += bool(gold.intersection(top))
        cases["C_errors"] += not valid
        cases["C_rejects_A_choice"] += valid and c is None and a is not None
        cases["A_incorrect_C_rejects"] += valid and c is None and a is not None and a not in gold
        cases["any_C_D_W_R_E_fixed_or_E_hit"] += any(x["predictions"][m]["label"] in gold
                                                      for m in ("C","D","W","R","E_fixed","E"))
        records.append(dict(split=name,id=x["id"],A=a,C=c,group=group,top=" ".join(top),
                            gold=" ".join(sorted(gold)),cause=cause,gate=dec["gate"]))
    print(name,len(rows),dict(cases))
    print("group [n, A hits, C hits]",groups)
    print("A hit -> C miss",dict(why),"uniform tie expected hits",round(random_hits,3))
    print("rule   hits  gain_vs_A  loss_vs_A")
    for k in hits:
        print(k,hits[k],wins[k],losses[k])
    return records


def main():
    data = read(M2/"eval_results.json")
    if data["is_mock"] is not False or summarize(data["items"]) != data["summary"]:
        raise ValueError("not a reproducible release")
    print(data["run_id"])
    rows = data["items"]
    records = audit([x for x in rows if x["split"]=="full_eval"], "full_eval")
    neg = [x for x in rows if x["split"]=="no_target"]
    for key in ("A","C","gate"):
        print("no_target",key,Counter("error" if key=="C" and not valid else
              "reject" if dec[key] is None else "false_alarm"
              for dec,_,_,_,valid in map(decide,neg)))
    dev = read(M2/"mve30_results.json")
    metadata = read(ROOT/"01_数据与协议"/"dataset_manifest.json")["samples"]
    lookup = {x["id"]:x for x in metadata if x["split"]=="mve_30"}
    if dev["is_mock"] is not False or len(lookup)!=len(dev["items"]) or set(lookup)!={x["id"] for x in dev["items"]}:
        raise ValueError("development set mismatch")
    extra = [dict(x,gt_bbox=lookup[x["id"]]["gt_bbox"],source_image=lookup[x["id"]]["source_image"])
             for x in dev["items"]]
    if {x["source_image"] for x in extra} & {x["source_image"] for x in rows}:
        raise ValueError("source overlap")
    records.extend(audit(extra, "dev_only"))
    print("A hits lost to gate", [x["id"] for x in records if x["A"] != x["gate"] and x["A"] in x["gold"].split()])
    if "--csv" in sys.argv:
        with Path("decision_audit.csv").open("x",encoding="utf-8-sig",newline="") as fp:
            writer = csv.DictWriter(fp,fieldnames=records[0].keys())
            writer.writeheader()
            writer.writerows(records)


if __name__ == "__main__":
    main()
