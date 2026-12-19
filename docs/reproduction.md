# Reproduce the summary statistics in Figure 6

M11 · P03 · T19 · [Requirements](requirements.md) · [Acceptance](acceptance.md)

The reviewer can check one published result with a local calculation. Justin Matejka and George Fitzmaurice report in [Figure 6 of *Same Stats, Different Graphs*](https://justinmatejka.com/publication/same-stats/) that very different point patterns share five statistics to two decimal places. The [CHI 2017 paper](https://doi.org/10.1145/3025453.3025912) describes how the authors used simulated annealing to generate the patterns.

This check recomputes the five statistics from the released coordinates. It leaves the generation algorithm, its convergence, the visual judgement of shape and all other paper claims untested. It also leaves the signed AI-memory project, research scores and Phase 1 acceptance checks unchanged.

## Review and run

1. Open an unsigned project in **Verify Research**. Find the published reproduction for **Same Stats, Different Graphs · Figure 6**. Confirm the claim, release revision, 13 datasets and five statistics. Links are for manual inspection when online.
2. Review the protocol before approving the calculation. The input is the fixed public release, independent of the uploaded manuscript. A repository mentioned in a manuscript can be a lead for review. The app runs only its local reviewed measurement code.
3. As the reviewer, authorise a single run. One local CPU worker has five seconds and requires no network, package installation, GPU, model or paid API call. An altered file, invalid sample, worker error or timeout blocks the result. Check the recorded reason before requesting a deliberate retry.
4. Inspect the count matching the seed, the count matching the caption and the sensitivity check. Compare the raw measurements for the dinosaur and any other shape. Check especially how the sign of the correlation affects the displayed value.
5. Make a separate evidence decision with a rationale. Cite only the Figure 6 statistics. Keep unexpected results and withheld evidence available in history. Repeat runs of the same release add no independent observations.

## Decision rule

The pinned [Datasaurus Dozen](https://github.com/jmatejka/same-stats-different-graphs/blob/b4d82f3a2ff8ef5849fecbdfab6dccafccbc1370/samestats/datasets/generated/DatasaurusDozen.tsv) contains 13 groups of 142 coordinates, including the original dinosaur. The application computes the following quantities for every group.

| Measurement | Caption target |
| --- | ---: |
| Mean x | 54.26 |
| Mean y | 47.83 |
| Sample standard deviation x | 16.76 |
| Sample standard deviation y | 26.93 |
| Pearson correlation | −0.06 |

The [authors’ implementation](https://github.com/jmatejka/same-stats-different-graphs/blob/b4d82f3a2ff8ef5849fecbdfab6dccafccbc1370/samestats/samestats.py#L110-L151) uses sample standard deviations and compares integers after applying `floor(value × 100)`. Navigator ports the five calculations to Python’s standard library and uses this same equality test. It compares every result against both the dinosaur seed and the printed target. The 65 comparisons include the seed’s five self-comparisons. They describe one set of published data.

| Outcome | Meaning |
| --- | --- |
| Reproduced | All 65 values share the seed’s hundredth bins and match the printed targets under the floor rule. |
| Partial | All values share the seed’s bins, with at least one difference from a printed target. |
| Discrepancy | At least one group lies in a different bin from the seed for at least one statistic. Review the data release and method before drawing conclusions. |
| Blocked or failed | There is no valid scientific verdict. |

As a sensitivity check, the report compares values truncated toward zero with the printed targets. For example, flooring −0.065 to hundredths gives −0.07, while truncation gives −0.06. This check cannot establish which display convention the authors used or override the primary rule.

## Provenance and offline setup

The [author’s repository](https://github.com/jmatejka/same-stats-different-graphs/tree/b4d82f3a2ff8ef5849fecbdfab6dccafccbc1370) is pinned at `b4d82f3a2ff8ef5849fecbdfab6dccafccbc1370`. The [unmodified MIT notice](../services/api/research_navigator/reproduction_assets/LICENSE) accompanies the bundled dataset and adaptation. The paper attributes the seed to Alberto Cairo.

| Artifact | SHA-256 |
| --- | --- |
| [Bundled TSV, 65,893 bytes](../services/api/research_navigator/reproduction_assets/DatasaurusDozen.tsv) | `62d417ba1fda3d4ea76f316827df88f9898c9436f70cb3b84130e93b64333096` |
| Upstream samestats.py, inspected for algorithm provenance only | `dd2ae015b712f1c406ce8ada766b637840ed8cc930bb7d0f9eb47837ff71356c` |
| [Reviewed Python measurement worker](../services/api/research_navigator/reproduction_worker.py) | `18e949f7595b88b4ebaa1e8f774a7d8be8f4f251a49ce155fad115aebf3ab6f4` |
| MIT notice | `b3a9868cea00c64b04d4108e42a080a665197f6d2b134e45bd29f2ecd71857a5` |

Follow the [local setup guide](../ops/setup.md). The [server](../services/api/research_navigator/reproduction.py) verifies the bundled data and worker hashes. The child uses Python’s isolated mode, disables site imports and bytecode writes, and receives an empty environment and only public coordinate groups. Only fixed application code is eligible. This design provides no sandbox for arbitrary downloaded software.

Run `uv run --frozen pytest -q tests/unit/test_reproduction.py` to check file integrity, arithmetic on a three-point control, timeouts and the verdict rules. These controls leave the published experiment for a separately authorised application run.

## Observed results

On 19 December 2026, Sam authorised one execution of each method in a new offline project. A second decision admitted each measurement within the scope below. [Two original receipts with decisions](verification/figure6.json) retain the pinned inputs, worker version, complete output and timings. Neither measurement changed the signed AI-memory shortlist or the Phase 1 benchmark.

| Check | Recorded result | Evidence admitted |
| --- | --- | --- |
| Figure 6, 1,846 points | 65 of 65 comparisons shared the dinosaur seed's hundredth bins. Under the repository's floor rule 52 of 65 matched the caption. Truncation toward zero matched 65 of 65. Elapsed time was 26.558 ms. | Partial reproduction of five summary statistics on the released coordinates only |
| Independent shape pilot | All 12 comparisons reached 0.25. Distances ranged from 0.401408 to 0.746479. Elapsed time was 1.731 ms. | Exploratory differences under the specified partition, reference dataset and cutoff only |

The dinosaur correlation was approximately −0.06447. All thirteen correlations have floor bins of −0.07, while truncation gives the caption's −0.06. This difference does not establish the authors' display convention. No attempt was made to regenerate the data.

For the independent check, the app partitions both axes into ten bins of width 10 over 0–100 and clips overflow to the outer bins. For each non-seed dataset it computes half the sum of absolute differences between its bin proportions and those of the seed. The 0.25 cutoff is an exploratory Navigator choice. Grid alignment and resolution can affect the result. Each comparison shares the same reference dataset.
