"""Score saved frontiers and aggregate complete task/seed blocks."""
import argparse
import csv
import hashlib
import json
import math
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean

import numpy as np

from run import CATALOG, FULL, SHORT, unpack
from benchmark.recovery import evaluation_data, numeric_verdict, judge_gp

METHODS = dict(zip(FULL, ("EidosSR", "PySR", "Operon", "DSR", "AI Feynman 2.0", "gplearn", "TF4SR")))


def emit(path, rows):
    if not rows:
        return
    with path.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def score(path, target, points):
    result = json.loads(path.read_text())
    if result["data_hashes"] != target["expected_data_hashes"]:
        raise ValueError(f"Split mismatch at {path}")
    valid = result.get("selected_expression") is not None
    test = "test_clean_score" if target["ground_truth_available"] else "test_score"
    for key in ("train_score", "validation_score", test, "test_score"):
        valid &= all(math.isfinite((result.get(key) or {}).get(k, math.inf)) for k in ("mse","nrmse"))
    error = result[test]["nrmse"] if valid else math.inf
    candidates = []
    if points and result.get("full_frontier"):
        data = (path.parent/result["full_frontier"]).read_bytes()
        if hashlib.sha256(data).hexdigest() != result["frontier_sha256"]:
            raise ValueError(f"Frontier mismatch at {path}")
        candidates = [x["expression"] for x in json.loads(data) if x.get("expression")]
    if points and result.get("selected_expression"):
        candidates.append(result["selected_expression"])
    with np.errstate(all="ignore"):
        judge = judge_gp if result["method"] == "gplearn" else numeric_verdict
        checks = [judge(expr, points)["verdict"] for expr in dict.fromkeys(candidates)]
    return dict(status=result["status"], applicable=result["status"] != "not_applicable",
                error=error, recovered="equivalent" in checks, unresolved=checks.count("unresolved"))


def wins(x, y):
    m, q = x["median"], x["q75"]
    n, r = y["median"], y["q75"]
    return (math.isfinite(m) and math.isfinite(q) and max(q,r) > 1e-6
            and (n == math.inf or (n > 0 and m <= .9*n and q <= 1.1*r)))


def aggregate(records, components, seeds):
    groups = defaultdict(list)
    for row in records:
        groups[row["method"], row["seconds"], row["task"], row["seed"]].append(row)
    cases, by_task = [], defaultdict(list)
    for (name, seconds, task, seed), rows in sorted(groups.items()):
        if len(rows) != components[task]:
            raise ValueError(f"Incomplete ODE for {name}, {seconds}, task {task}, seed {seed}")
        error = mean(r["error"] for r in rows)
        case = dict(method=name, seconds=seconds, task=task, seed=seed,
                    applicable=all(r["applicable"] for r in rows), error=error,
                    passed=error <= .1, recovered=all(r["recovered"] for r in rows))
        cases.append(case)
        by_task[name, seconds, task].append(case)
    tasks = {}
    for key, rows in by_task.items():
        if {x["seed"] for x in rows} != set(seeds):
            raise ValueError(f"Incomplete seed block for {key}")
        errors = sorted(x["error"] for x in rows)
        if len(errors) == 10:
            median, q75 = mean(errors[4:6]), .25*errors[6] + .75*errors[7]
        else:
            median = q75 = None
        tasks[key] = dict(method=key[0], seconds=key[1], task=key[2],
                          applicable=all(r["applicable"] for r in rows),
                          passes=sum(r["passed"] for r in rows),
                          recoveries=sum(r["recovered"] for r in rows),
                          median=median, q75=q75, prediction="", recovery_first="")
    for (name, seconds, task), x in tasks.items():
        y = tasks.get(("EidosSR", seconds, task))
        if name == "EidosSR" or not y or not x["applicable"] or len(seeds) != 10:
            continue
        pred = "win" if wins(y,x) else "loss" if wins(x,y) else "tie"
        a,b = y["recoveries"], x["recoveries"]
        x["prediction"] = pred
        x["recovery_first"] = "win" if a>b else "loss" if b>a else "tie" if a else pred
    return cases, list(tasks.values())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("runs/study"))
    parser.add_argument("--seeds", type=int, nargs="+", default=CATALOG[0]["seeds"], choices=CATALOG[0]["seeds"])
    parser.add_argument("--tasks", type=int, nargs="+", help="Require all specified tasks")
    parser.add_argument("--solvers", nargs="+", choices=FULL, default=FULL)
    parser.add_argument("--seconds", nargs="+", type=int, default=[900,600,300])
    args = parser.parse_args()
    selected = [r for r in CATALOG if not args.tasks or r["task"] in args.tasks]
    if args.tasks and set(args.tasks) != {r["task"] for r in selected}:
        parser.error("Task IDs must be between 1 and 324")
    components = Counter(r["task"] for r in selected)
    seeds = sorted(set(args.seeds))
    records = []
    for method in dict.fromkeys(args.solvers):
        for seconds in dict.fromkeys(args.seconds):
            if args.root.name == "study" and seconds != 900 and method not in SHORT:
                continue
            folder = args.root/method/str(seconds)
            for target in selected:
                stem = Path(target["file"]).stem
                data = args.root/method/"inputs"/stem
                points = None
                for seed in seeds:
                    file = folder/stem/str(seed)/"result.json"
                    if not file.is_file():
                        raise FileNotFoundError(f"Missing requested fit: {file}")
                    if points is None and target["reference"]:
                        unpack(target, data)
                        points = evaluation_data(target["key"], data)
                    result = json.loads(file.read_text())
                    if (result["task_id"],result.get("component"),result["seed"],result["method"],
                            result["budget"]["search_seconds"]) != (target["task_id"], target.get("component"),
                                                                   seed,method,seconds):
                        raise ValueError(f"Fit metadata mismatch at {file}")
                    records.append(dict(method=METHODS[method], seconds=seconds, task=target["task"],
                                        component=target.get("component"), seed=seed, **score(file,target,points)))
    if not records:
        parser.error("No method matches the requested study budget")
    cases, tasks = aggregate(records, components, seeds)
    out = args.root/"analysis"
    out.mkdir(exist_ok=True)
    for name, rows in (("scalar",records),("cases",cases),("tasks",tasks)):
        emit(out/(name+".csv"),rows)
    reference = {r["task"] for r in selected if r["reference"]}
    summary = []
    for method,seconds in sorted({(r["method"],r["seconds"]) for r in tasks}):
        group = [r for r in tasks if r["applicable"] and (r["method"],r["seconds"])==(method,seconds)]
        totals = dict(method=method, seconds=seconds, tasks=len(group),
                      references=sum(r["task"] in reference for r in group)*len(seeds),
                      recoveries=sum(r["recoveries"] for r in group), predictions=len(group)*len(seeds),
                      passes=sum(r["passes"] for r in group))
        for rule in ("prediction","recovery_first"):
            for outcome in ("win","tie","loss"):
                totals[rule+"_"+outcome] = sum(r[rule]==outcome for r in group)
        summary.append(totals)
        print(totals)
    emit(out/"totals.csv",summary)
    print("Fit statuses",dict(Counter(r["status"] for r in records)))
    print("Unresolved candidate checks",sum(r["unresolved"] for r in records))


if __name__ == "__main__":
    main()
