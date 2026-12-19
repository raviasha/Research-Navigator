# Can we trust a 15.7-point gain?

Open **Compare** in the [recorded demo](../submission/Demo.html). Choose **Match the units**, expand the source calculations and select **Download evidence**. The file contains the public source paths, seven comparisons, paper results and redacted model records. The recorded demo runs offline. The publication links below require internet access.

## How often did the known issue appear in the first three flags?

| GPT-6.3 Astra condition | Language | Sentiment | Hits | Calls | USD |
|---|---|---|---:|---:|---:|
| One prompt, original only | Second | Missed | 1/2 | 2 | 0.32762 |
| Navigator with earlier papers | Second | First | 2/2 | 8 | 1.45695 |
| Same Navigator run plus numerical challenges | 3.0 F1 discrepancy | 6/7 reversals | 2/2 inherited | 10 | 1.92507 |
| Control, one prompt with the same earlier sources | Found | Found | 2/2 | 2 | 0.49981 |

The first two conditions differ in evidence access. The matched control tied Navigator. The three auditors reviewed reasoning, style and graph structure after screening. Only the language issue received full corroboration. The sentiment reasoning check lacked the methods passage and returned insufficient evidence. A flag is a lead for review.

The investigators withheld corrections and target labels from model inputs. For each paper the retrieval condition added 16 passages from three earlier papers. Two further model calls chose claims to challenge. The operator used local arithmetic to test them. The third row reuses eight calls from the second, so adding all rows would double-count them. The downloadable records label the paper-only run “alone”, the retrieved screen “nav”, the challenges “stress” and the matched control “single”. Hashes identify retained records. They cannot independently authenticate model behavior without the private originals.

## Check 1 · Could rounding explain the discrepancy?

[Language paper, Tables 3 and 4](https://aclanthology.org/W16-6212.pdf#page=7) · [Earlier leaderboard](https://ceur-ws.org/Vol-1228/tweetlid-0-overview.pdf#page=8)

The implied score is 75.3 − 2.7 = 72.6. Three values rounded to tenths allow up to 3 × 0.05 = 0.15 points of disagreement. The reported 75.6 differs by 3.0. The earlier result of 0.726 supports 72.6. Internal arithmetic alone cannot identify which entry is wrong.

## Check 2 · Does the comparison survive matching the unit?

[Sentiment paper, Table 2](https://aclanthology.org/C18-1230.pdf#page=8) · [Paragraph Vector](https://proceedings.mlr.press/v32/le14.pdf#page=5) · [Earlier baseline results, Table 1](https://aclanthology.org/D13-1170.pdf#page=7)

51.3% sentence error minus 35.6% all-phrase error gives 15.7 percentage points across unlike units. For seven **other** baselines the quoted errors match the sentence-root column. Convert accuracy to error with 100 − accuracy. Subtract the shared EDD-LG error of 35.6 from each error. Positive differences favor EDD-LG.

| Baseline | Root error % | All phrases % | Original difference (pp) | Matched difference (pp) |
|---|---:|---:|---:|---:|
| NB | 59.0 | 32.8 | 23.4 | -2.8 |
| SVM | 59.3 | 35.7 | 23.7 | 0.1 |
| BiNB | 58.1 | 29.0 | 22.5 | -6.6 |
| VecAvg | 67.3 | 26.7 | 31.7 | -8.9 |
| RNN | 56.8 | 21.0 | 21.2 | -14.6 |
| MV-RNN | 55.6 | 21.3 | 20.0 | -14.3 |
| RNTN | 54.3 | 19.3 | 18.7 | -16.3 |

Six signs reverse. This sensitivity test cannot recover a matched Paragraph Vector result. Splits may differ and no models were retrained.

## What remains uncertain

Two deliberately selected errors, one run per condition, an operator who knew the targets and possible model memory limit interpretation. No clean controls were tested. False-positive rates and general superiority remain unknown. The [correction-assisted example](../apps/web/public/verification-benchmark.html) and the separate [synthesis evaluation](verification.md) answer different questions.
