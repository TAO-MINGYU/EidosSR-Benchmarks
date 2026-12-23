"""Verify the complete bank without installing a solver."""
from collections import Counter
from pathlib import Path
import csv
import json
import tempfile
import numpy as np

from run import BANK, CATALOG, unpack
from benchmark.recovery import evaluation_data, numeric_verdict


def main():
    files = {x["file"] for x in CATALOG}
    if files != {x.name for x in BANK.glob("*.zip")} or len(files) != len(CATALOG) or len(files) != 367:
        raise ValueError("The bank must contain exactly 367 distinct scalar targets")
    counts = Counter(r["task"] for r in CATALOG)
    seeds = CATALOG[0]["seeds"]
    if len(seeds) != len(set(seeds)) or len(seeds) != 10:
        raise ValueError("Expected ten distinct seeds")
    with (BANK.parent/"results/benchmark-catalog.csv").open() as f:
        tasks = {int(r["task"]):r for r in csv.DictReader(f)}
    if set(tasks) != set(range(1,325)) or set(counts) != set(tasks):
        raise ValueError("Incomplete task catalog")
    references = 0
    with tempfile.TemporaryDirectory() as tmp:
        for row in CATALOG:
            meta = tasks[row["task"]]
            if (row["seeds"] != seeds or row["task_id"] != meta["task_id"] or
                    counts[row["task"]] != int(meta["scalar_targets"]) or
                    bool(row["reference"]) != bool(int(meta["reference"]))):
                raise ValueError(row["key"])
            unpack(row, Path(tmp))
            if row["reference"]:
                references += 1
                with np.errstate(all="ignore"):
                    data = evaluation_data(row["key"], tmp)
                    if numeric_verdict(row["reference"], data)["verdict"] != "equivalent":
                        raise ValueError(row["key"])
    print(f"Verified {len(tasks)} tasks, {len(files)} scalar targets, {references} reference expressions,"
          f" {len(files)*3} split hashes and {len(seeds)} common seeds.")


if __name__ == "__main__":
    main()
