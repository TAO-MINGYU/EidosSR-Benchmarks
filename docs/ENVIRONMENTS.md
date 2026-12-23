# Native solvers

Use separate Linux environments under .venvs with the names in the table.
For each, activate its environment, run `python -m pip install -r environments/NAME.txt`
from the repository root, then follow the additional steps. The files specify
key dependencies. They are not complete operating-system locks.

| Name | Python | Additional steps |
| --- | --- | --- |
| eidossr | 3.11 | Run `python -c "import eidossr"` to initialize Julia and the pinned EidosSRCore revision. |
| pysr | 3.11 | Run `python -c "import pysr"` to initialize a separate Julia environment. |
| operon | 3.11 | Run `bash environments/operon64.sh` with a modern C++ compiler and an x86-64-v3 CPU. The study used GCC 16.2 and pyoperon 0.6.1. The build disables single precision. The adapter checks the native dtype. |
| dsr | 3.10 | Run `bash environments/sources.sh dsr`. The adapter imports the pinned PyTorch implementation and supports the Python executor without a compiled Cython extension. |
| tf4sr | 3.10 | Run `bash environments/sources.sh tf4sr`. The script verifies the pretrained weights. Install Git LFS before cloning if needed. |
| ai_feynman_2 | 3.10 | Install a Fortran compiler, then run `bash environments/sources.sh ai_feynman_2`. The package is built without dependency resolution because its metadata names the obsolete sklearn distribution. |
| gplearn | 3.11 | No additional steps. The checker implements the native protected operators. |

The scripts download dependencies from the authors' repositories. Solver
and weight licenses apply independently. Julia imports and synthetic compilation
are outside the search budget. First use may take several minutes. Reserve a
physical core per concurrent fit and avoid its sibling logical threads.
For distributed execution assign disjoint task IDs via --tasks.

The 900 s comparison in the paper used an earlier development build of EidosSR.
Fresh runs use 0.1.0 at all budgets. Wall-clock scheduling and native stopping
rules can also affect outputs. The stored results are the source for the article.
