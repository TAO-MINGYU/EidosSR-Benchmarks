# Data sources and preprocessing

The 324 tasks follow the original comparison. Use task_id to join records across editions, as numerical task indices were reassigned. Start a fresh runs directory when changing editions.

The bank contains the three numerical splits used for each scalar target.
The software license does not relicense third-party data. Retain the attribution
and applicable licenses of the source collections.

| IDs | Source | Preparation |
| --- | --- | --- |
| 1–39 | [Equation Recovery Benchmark](https://equation-discovery.ti2.fmi.uni-jena.de/), revision 95bf15c27de68c3f170ca6140d2e4a811c60344f | Generated 800 training, 200 validation and 1,000 test rows per equation by sampling the specified domains for the Keijzer, Korns, Nguyen and Vladislavleva suites. |
| 40–147 | [SRSD benchmark](https://github.com/omron-sinicx/srsd-benchmark) | Added irrelevant variables to SRSD–Feynman using mixer revision 7d00b45d56250717ac08a256dc9f79b836d61027 and seed 20250925. |
| 148–257 | SRSD–Feynman by Matsubara et al. | Normalized column names. Both SRSD groups use the data below under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). |
| 258–310 | [ODEBench](https://github.com/GPBench/ODEBench/tree/4cab6369135be24a6b15444f12671861fd32fd44) | Generated clean trajectories with seed 42. Split the first initial condition into 70% training and 30% validation. Test on a second clean trajectory. Take derivatives separately within each split and discard edge points. The 96 derivative targets belong to 53 systems. |
| 311–324 | [PMLB](https://github.com/EpistasisLab/pmlb/tree/7c1f4bdc00136dc2e55c87fa6b8ba6e8af6d1a68) via [SRBench](https://github.com/cavalab/srbench/tree/dc3f6daa93bf10955df8775256a6f8644f38fd93) | Six black-box and eight first-principles datasets, split and serialized to the common numeric format. Each catalog ID identifies the PMLB dataset. See the [PMLB notice](PMLB-LICENSE.txt) and original source metadata. Prediction only. |

SRSD–Feynman snapshots are [easy](https://huggingface.co/datasets/yoshitomo-matsubara/srsd-feynman_easy/tree/78a2026e61eaa000fb7ed5e30f0639329e912f9d), [medium](https://huggingface.co/datasets/yoshitomo-matsubara/srsd-feynman_medium/tree/de7af9e2638494678ebe18d1174bbc6a02037eec) and [hard](https://huggingface.co/datasets/yoshitomo-matsubara/srsd-feynman_hard/tree/159f9b0986ae71ddaae37486b12860e7001eb5ab).
The SRSD code revision was 7a002b4919f910976573ad43174a67517891c52a.

## Files and scoring

Each ZIP holds train.csv, validation.csv and test.csv. Columns x_0, x_1, ...
are input variables. The response is target. Scaling divides each column by its
maximum absolute training value, using one for all-zero columns and radian-valued
inputs. Only training data enter search. Reference expressions are excluded
from solver requests.

We score recovery anywhere in the frontier. A candidate must agree on all
observations and valid probes from two designs of 1,024 points each, within the
greater of 1% relative error and 0.0001 times the 95th percentile of the absolute
training reference. An ODE requires every component to match within the same
seed. This numerical test does not establish symbolic identity.

Validation MSE selects the expression for prediction. Complexity and expression
text break ties. The test NRMSE threshold is 0.1. Use clean targets where
available on reference tasks. Divide the root mean squared error by the target
population standard deviation floored at 1e-15. Average component errors per
system. Invalid predictions receive infinite error.

Each task has one vote. Prediction ties when both upper quartiles are at most
1e-6. Otherwise a solver with finite median and upper quartile wins against an
infinite median or, for a positive finite opposing median, with a median at most
90% and upper quartile at most 110% of its opponent's. Other pairs tie.
Recovery first compares counts of successful seeds. Equal positive counts tie.
With no recovery on either side or no reference, the prediction rule decides.
Votes are from the EidosSR perspective.
