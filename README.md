# EidosSR Benchmarks

Data and analysis for *Extensible Genetic Programming for Symbolic Regression with EidosSR* by Mingyu Tao.

The bank covers 324 public tasks, 367 scalar targets and ten common seeds.
Each scalar target has one ZIP in [bank](bank) and an entry in [catalog.json](bank/catalog.json).
The catalog maps every component to its task, hashes, units, reference equation
when available, and seeds.

| Time per scalar fit | Solvers |
| --- | --- |
| 900 s | EidosSR (development version in the article), PySR, double-precision Operon, DSR, AI Feynman 2.0, gplearn and TF4SR |
| 600 s and 300 s | EidosSR 0.1.0, PySR, double-precision Operon and DSR |

Only 600 and 300 s are paired for the budget analysis. Recovery uses the
310 reference tasks subject to solver eligibility. Prediction uses all
applicable tasks. TF4SR applies to 269 tasks. The original comparison excluded tasks used for initial configuration selection. Of the retained tasks, 22 share an underlying equation with a development task.

## Check the reported results without fitting

Use Python 3.11 on Linux. Run from the repository root.

```bash
python -m pip install numpy matplotlib
python check_bank.py
python results/check-results.py
python results/plot-benchmark.py --out plots --preview
python -m unittest discover -s tests
```

The [result files](results) contain task counts, votes, matched EidosSR and PySR
seed outcomes and the data for the [benchmark figures](results/EidosSR-Benchmark-Figures.pdf).
The checker recomputes the table counts, task votes, intersections and paired retention.
See [Data](docs/DATA.md) for sources, transformations and scoring criteria.

## Run new experiments

See [environment setup](docs/ENVIRONMENTS.md) for all seven solvers.
For EidosSR alone use the following commands.

```bash
python3.11 -m venv .venvs/eidossr
source .venvs/eidossr/bin/activate
python -m pip install -r environments/eidossr.txt
python -c "import eidossr"
python run.py eidossr --tasks 1 --seeds 860 --seconds 300
python analyze.py --tasks 1 --seeds 860 --seconds 300 --solvers eidossr
```

Run `bash study.sh --plan` to count the full study without running a solver.
With all seven environments prepared, `bash study.sh` executes the matrix
sequentially and `python analyze.py` scores the complete study. It is a
substantial compute job. For a subset preview use `bash study.sh --plan --tasks 324 --seeds 860`.
For a paired comparison on one task use the following commands.

```bash
.venvs/eidossr/bin/python run.py eidossr --tasks 1 --seconds 600 300
.venvs/pysr/bin/python run.py pysr --tasks 1 --seconds 600 300
python analyze.py --tasks 1 --seconds 600 300 --solvers eidossr pysr
```

New fits retain native logs, frontiers, costs, status and predictions under
runs/study. The analysis directory contains scalar results, task–seed cases,
per-task votes and solver totals. Votes require all ten seeds. A search timeout
can still return a valid checkpoint. Inspect status and unresolved counts.
The optional --smoke flag allows other time limits in runs/smoke, separate from
the study. The supplied results do not include all historical candidates.
