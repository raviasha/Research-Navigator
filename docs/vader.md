# Reproduce and challenge VADER

[Recorded demo](../submission/Demo.html) · [Hutto & Gilbert, ICWSM 2014, Table 4](https://eegilbert.org/papers/icwsm14.vader.hutto.pdf#page=8) · [Pinned source and data](https://github.com/cjhutto/vaderSentiment/tree/44fc044cd877310ee8278a0eadf34bcd50d41d06)

## Present the comparison

Change the apostrophe. The archived model flips from −0.3412 to +0.4404. Expand the details to inspect the coverage rubric, the four-corpus follow-up and the evidence download. The same GPT-6.3 Astra model reviewed both sets of experiments. Navigator used a fixed battery and one call ($0.18334). Astra selected all twelve operations from the same menu and added 24 synthetic pairs in a three-call process ($0.37934). Neither used literature search here. Each covered 8/8 criteria on one tweet study, scored by one operator. This measures evidence coverage. It cannot establish a general advantage in accuracy or cost.

## Run locally

Use the [standard setup](../ops/setup.md) on macOS. On a new machine, provision the optional checkout while connected, then run offline. The app never downloads or runs a supplied repository.

```sh
git clone https://github.com/cjhutto/vaderSentiment.git .local/vader
git -C .local/vader checkout --detach 44fc044cd877310ee8278a0eadf34bcd50d41d06
RN_TEST_VADER=1 uv run --frozen pytest -q tests/integration/test_vader.py
```

1. Open **Verify → VADER lab** in a separate unsigned project and switch to Sam. Authorise one local execution. The worker checks the archive and file digests, uses a minimal Python 3 port of the archived scoring function and runs in a temporary directory under sandbox-exec with network, writes and child processes denied. The computation has a 30-second timeout. A failed attempt supplies no evidence.
2. Compare the original 4,200 tweet means divided by four with archived compound scores at inclusive ±0.05 cutoffs. Pearson r was 0.881166 (paired row bootstrap interval 0.873994–0.888404). Weighted F1 was 0.905845. Unscaled means gave 0.957756, consistent with printed 0.96. The original convention and superiority to humans remain unresolved.
3. Inspect the later reconstruction on 23,703 texts using raw means and support-weighted classification metrics. Seven values match at printed precision. Nine differ. A separate warning groups 199 same-ID means that differ by more than 0.000001 across two files. The run uses means embedded with the tweets.
4. Inspect the paired stress tests. The archived model reversed 19 of 20 synthetic cases. Among 291 tweets with negated contractions, the archived and modern implementations reversed 34 and 31 respectively. Doubling spaces changed zero scores. This tests sensitivity without assigning new labels. The lab also repeats Astra’s repeated-word pair separately from the original score.
5. Review the two model warnings first. Compare the highlighted characters and the control scores side by side. Each finding covers one behavior across the displayed examples. It does not imply an error in the paper. Nine metric differences and one data warning bring the total to twelve. Earlier VADER-1 receipts retain their original scope.
6. Download the JSON receipt. Decide whether to admit or withhold it, stating why. For each admitted warning, compare versions, definitions and preprocessing before confirming an explanation, inconclusive finding or error. Cite the evidence in the rationale. A decision is final for that receipt. A new run preserves older reviews. Download again to include decisions. Keep reviewer notes private.

Sam is a local demo role. These decisions neither sign Gate C nor update the read-only tour. The lab is specific to this publication. It does not execute arbitrary paper code or repeat hosted model calls.
