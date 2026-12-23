"""Run a solver on one or more of the 324 benchmark tasks."""
import argparse
import hashlib
import json
import os
from pathlib import Path

import zipfile

from benchmark.fair import PROTOCOL
from benchmark.runner import run
from benchmark.worker import AMENDMENT

BANK = Path(__file__).resolve().parent / "bank"
CATALOG = json.loads((BANK / "catalog.json").read_text())
SHORT = ("eidossr", "pysr", "operon", "dsr")
FULL = SHORT + ("ai_feynman_2", "gplearn", "tf4sr")


def unpack(row, directory):
    with zipfile.ZipFile(BANK / row["file"]) as archive:
        for split, digest in row["expected_data_hashes"].items():
            name = split + ".csv"
            data = archive.read(name)
            if hashlib.sha256(data).hexdigest() != digest:
                raise ValueError(f"Checksum mismatch in {row['file']}, {name}")
            (directory / name).write_bytes(data)


def request(row, solver, seconds, seed, inputs, sources):
    req = {k: row.get(k) for k in ("task_id", "component", "ground_truth_available",
                                    "variant", "input_units", "expected_data_hashes")}
    req.update(method=solver, data=str(inputs.resolve()), source_root=str(sources.resolve()),
               seed=seed, resource_track="capability_ceiling", applicability_amendment=AMENDMENT,
               comparison_protocol="common-cpu-train-scale-v2",
               comparison_protocol_sha256=hashlib.sha256(PROTOCOL.read_bytes()).hexdigest(),
               budget={"search_seconds": seconds, "evaluations": None, "memory_gib": None})
    return req


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("solver", choices=FULL)
    parser.add_argument("--seconds", type=int, nargs="+", required=True)
    parser.add_argument("--tasks", type=int, nargs="+", choices=range(1,325), metavar="ID")
    parser.add_argument("--seeds", type=int, nargs="+", choices=CATALOG[0]["seeds"])
    parser.add_argument("--out", type=Path, default=Path("runs"))
    parser.add_argument("--sources", type=Path, default=Path("sources"))
    parser.add_argument("--cpu", type=int, help="Logical CPU on a dedicated physical core")
    parser.add_argument("--plan", action="store_true", help="Count fits without running them")
    parser.add_argument("--smoke", action="store_true", help="Use an experimental time limit")
    args = parser.parse_args()
    seconds = sorted(set(args.seconds), reverse=True)
    if min(seconds) < 1 or (not args.smoke and any(s not in (900,600,300) or
            (s != 900 and args.solver not in SHORT) for s in seconds)):
        parser.error("Use the published budget matrix, or --smoke for an unreported check")
    rows = [r for r in CATALOG if not args.tasks or r["task"] in args.tasks]
    seeds = sorted(set(args.seeds or CATALOG[0]["seeds"]))
    print(f"{len(rows)*len(seeds)*len(seconds)} scalar fits", flush=True)
    if args.plan:
        return
    cpus = os.sched_getaffinity(0)
    cpu = args.cpu if args.cpu is not None else min(cpus)
    if cpu not in cpus:
        parser.error("Requested CPU is not allocated to this process")
    os.sched_setaffinity(0, {cpu})
    base = args.out / ("smoke" if args.smoke else "study") / args.solver
    failed = 0
    for row in rows:
        inputs = base / "inputs" / Path(row["file"]).stem
        inputs.mkdir(exist_ok=True, parents=True)
        unpack(row, inputs)
        for duration in seconds:
            for seed in seeds:
                output = base / str(duration) / Path(row["file"]).stem / str(seed)
                result = run(request(row, args.solver, duration, seed, inputs, args.sources),
                             output, None, startup_seconds=1200)
                print(output, result["status"], result.get("frontier_count",0), flush=True)
                if result["status"] in ("solver_error","crash","startup_timeout","memory_limit"):
                    failed += 1
    if failed:
        raise SystemExit(f"{failed} solver failures. Inspect the per-fit stderr.log files.")


if __name__ == "__main__":
    main()
