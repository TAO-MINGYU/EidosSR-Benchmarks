"""Recompute benchmark summaries from the supplied task and seed records."""
from pathlib import Path
from collections import Counter
import csv
import math

def read(name):
    with Path(__file__).with_name(f"benchmark-{name}.csv").open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))

def check(condition, context):
    if not condition:
        raise ValueError(context)

catalog = read("catalog")
reference = {row["task"] for row in catalog if row["reference"] == "1"}
ode = {row["task"] for row in catalog if row["family"] == "ode"}
ids = {row["task_id"]: row["task"] for row in catalog}
check((len(ids), len(reference), len(ode), sum(int(r["scalar_targets"]) for r in catalog))
      == (324, 310, 53, 367), "Task counts")

rows = read("comparisons")
runs = {(x["method"], x["seconds"], x["task"]): x for x in rows}
check(len(runs) == len(rows) == 4860, "Task records")
methods = {"EidosSR", "PySR", "DSR", "Operon"}
full = methods | {"gplearn", "TF4SR", "AI Feynman 2.0"}
expected = {(m, b, i) for b in ("300", "600", "900")
            for m in (full if b == "900" else methods) for i in ids.values()}
check(set(runs) == expected, "Solver, budget and task coverage")
for key, row in runs.items():
    check(int(row["references"]) == int(key[2] in reference), key)
    if key[0] != "TF4SR":
        check(row["applicable"] == "1", key)
eligible = {i for i in ids.values() if runs["TF4SR","900",i]["applicable"] == "1"}
check((len(eligible), len(eligible & reference)) == (269, 266), "TF4SR coverage")
plot_rows = read("tasks")
check({(x["method"], x["seconds"], x["task"]) for x in plot_rows} == expected
      and len(plot_rows) == len(expected), "Plot coverage")
for x in plot_rows:
    row = runs[x["method"], x["seconds"], x["task"]]
    check((x["recoveries"], x["passes"], x["applicable"]) ==
          (row["successes"], row["passes"], row["applicable"]), x)
for name, solvers in [("errors", methods), ("endpoints", methods - {"DSR"})]:
    records = read(name)
    keys = {(x["method"], x["task"]) for x in records}
    check(keys == {(m, i) for m in solvers for i in ids.values()}
          and len(records) == len(keys), name)
    for x in records:
        row = runs[x["method"], "900", x["task"]]
        if name == "errors":
            check(sum(float(x[f"error{k}"]) <= .1 for k in range(1,11))
                  == int(row["passes"]), x)
        else:
            check(x["recovered"] == row["successes"], x)
totals = {}

def wins(a, b):
    m, q, n, r = map(float, (a["median"], a["q75"], b["median"], b["q75"]))
    return (math.isfinite(m) and math.isfinite(q) and max(q, r) > 1e-6
            and (n == math.inf or (n > 0 and m <= .9*n and q <= 1.1*r)))

votes = Counter()
for (solver, budget, task), x in runs.items():
    if solver == "EidosSR" or x["applicable"] == "0":
        continue
    y = runs["EidosSR", budget, task]
    pred = "win" if wins(y, x) else "loss" if wins(x, y) else "tie"
    a, b = int(y["successes"]), int(x["successes"])
    first = "win" if a > b else "loss" if b > a else "tie" if a else pred
    for metric, verdict in (("prediction", pred), ("recovery_first", first)):
        check(verdict == x[metric], (solver, budget, task, metric))
        votes[solver, budget, metric, verdict] += 1

for x in read("votes"):
    for key in ("win", "tie", "loss"):
        check(votes[x["method"], x["seconds"], x["criterion"], key] ==
              int(x[{"win":"wins", "tie":"ties", "loss":"losses"}[key]]), x)

for x in read("totals"):
    m, b = x["method"], x["seconds"]
    group = [runs[m,b,i] for i in ids.values() if runs[m,b,i]["applicable"] == "1"]
    rec = [int(y["successes"]) for y in group if y["task"] in reference]
    hits = sum(int(y["passes"]) for y in group)
    check((sum(rec), hits, sum(n > 0 for n in rec), rec.count(10)) ==
          tuple(int(x[k]) for k in ("recoveries","passes","any","all")), x)
    totals[m,b] = sum(rec)/(10*len(rec)), hits/(10*len(group))
    print(b, m, f"recovery {sum(rec)}/{10*len(rec)}, prediction {hits}/{10*len(group)}")

for x in read("stability"):
    m = x["method"]
    a, b = ({i for i in reference if int(runs[m,s,i]["successes"]) == 10}
            for s in ("600","300"))
    check((len(a),len(b),len(a & b),len(a-b),len(b-a)) ==
          tuple(int(x[k]) for k in ("complete600","complete300","both","lost","gained")), x)
    print(m, "recovered in every run at both budgets", len(a & b))

pairs = read("pairs")
check(len({(x["task"],x["method"],x["seed"]) for x in pairs}) == len(pairs) == 6480, "Paired seeds")
for x in read("retention"):
    m = x["method"]
    metric = "pass" if x["criterion"] == "prediction" else "recovery"
    a,b = ({(ids[y["task"]],y["seed"]) for y in pairs if y["method"]==m and y[metric+s]=="1"}
           for s in ("600","300"))
    check((len(a), len(b), len(a & b), len(a-b), len(b-a)) ==
          tuple(int(x[k]) for k in ("count600","count300","both","lost","gained")), x)
    for budget, success in (("600",a),("300",b)):
        counts = Counter(i for i,_ in success)
        col = "passes" if metric=="pass" else "successes"
        check(all(counts[i] == int(runs[m,budget,i][col]) for i in ids.values()), (m,budget,col))
    print(m, metric, "retained", len(a & b), "of", len(a))

for k, metric in enumerate(("recovery","prediction")):
    highest = max(totals[m,"600"][k] for m in ("PySR","Operon","DSR"))
    print(metric, "300 s lead over best alternative at 600 s (pp)",
          round(100*(totals["EidosSR","300"][k]-highest),1))
for key in ("successes","passes"):
    print("900 s ODE",key,"EidosSR minus Operon",
          sum(int(runs["EidosSR","900",i][key])-int(runs["Operon","900",i][key]) for i in ode))
