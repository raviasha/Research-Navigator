# Reproduce the H2 development pilot

M6 · T09–T11 · R01–R09

Use this procedure to check retrieval and estimate local cost for the original assistant-reply indexing comparison. The [system benchmark](reproduce-benchmark.md) measures draft quality separately.

## Verify the sample

Follow [setup](setup.md) and review the [data provenance](../packages/h2/README.md) and [licence](../packages/h2/LICENCE). The packaged LongMemEval-S cleaned sample has 20 development questions and 979 competing sessions. The upstream manifest reports 56 eligible-type records before one repeated ID and eight incomplete histories were excluded. Its 47 eligible questions account for 2,278 sessions. The other 27 questions are sealed and absent. Do not download the original release into the demo or run the provenance preparation script.

From the repository root, use Node 24. The first command checks paired ranking against the supplied reference at 128, 64 and 256 words. Run it only with development-sample execution approval. Its timings are regression data. The second command exercises the server policy with controlled receipts, including cancellation, thresholds, smaller budgets, label independence from scoring direction, replay, failure, duplicate credit and withholding after acceptance.

```sh
node --test packages/h2/parity.test.cjs
uv run --frozen pytest tests/unit/test_ros.py tests/integration/test_pilot.py -v
```

## Run a reviewed measurement

1. Open **Opportunities**. The worked comparison starts at H1 53.75, H2 50.00 and H3 41.25. Expand the criteria to inspect the sources and weights. Wu Table 9 gives H3 a direct prior test and zero novelty points. Changing H1 unresolved evidence from 2 to 1 creates a 50.00 tie. Restore the intended judgement before testing the original comparison.
2. A project recommendation requires source links to the current synthesis. Check each passage and record the rationale. As Sam, review the three hypotheses, six grades per hypothesis and rubric. Select **Approve grades**. A replacement hypothesis resets its grades to unknown. Replacing the original H2 disables this fixed tool.
3. Finish other workloads. Open **Protocol, coverage and exclusions** and choose 128 words and a 10,000 ms paired-pass allowance for the reference setting. Select **Review proposal**. Check the frozen inputs, word cap, resource allowance, 20% reserve and separate ten-second hard stop. **Cancel** starts no measurement. **Authorise one run** permits one local attempt only.
4. The worker verifies the pinned bytes, roles, references and candidate counts. Arm A takes the first available user words up to the cap. Arm B replaces up to half with reply words. Each session has equal word counts in both arms. Lowercase English alphanumeric words are a storage proxy. Model-token parity remains unknown. BM25 uses distinct query terms, k1 of 1.2, b of 0.75 and ascending hashed session ID for ties. Reference labels enter scoring only after ranking.
5. Inspect paired ranks and top-five hits. Five alternating passes measure indexing, retrieval and scoring. Each measured millisecond value is multiplied by 2,278 / 979. The range is a rough planning estimate for one eligible paired pass. Download, preparation, model inference and review are excluded. Five repeats still represent 20 questions. Save the receipt locally, including IDs, hashes, environment, timings and both top-five lists.
6. Decide on admissibility separately. Check machine load, sample integrity and every projection. **Withhold** preserves the prior ranking and evidence decision. **Admit timing** replaces the H2 feasibility term, recalculates all three scores from the saved grades and opens a child recommendation. Inspect rank history, affected points and the revised roadmap. Recheck the candidate and all three auditors before Gate C. No signature authorises a study.
7. For separately authorised sensitivity checks use 64 or 256 words and repeat the review. The recorded development hits for user-only and mixed indexing were 18 and 19 at 128 and 256 words, and 19 and 18 at 64. Verify these counts locally. The reversal limits generalisation. Repeating identical inputs requires a replication reason. Retain failures and adverse outcomes.

## Interpret the cost policy

| Reviewed projected range at 10,000 ms | H2 feasibility | Score from the example baseline |
| --- | --- | --- |
| Maximum at most 8,000 ms | Rating 2, indirect evidence | 57.50 |
| Minimum above 8,000 and maximum at most 10,000 ms | Rating 1, indirect evidence | 53.75 |
| Crosses either threshold | Unknown, repeat under controlled load | 50.00 |
| Entirely above budget | No credit, investigate alternatives and verify any hard failure | 50.00 |

The ten-second worker stop applies to all five measured passes together. This prevents a full set of projections above 8,000 ms at the default allowance. Exercise those policy branches using controlled tests or a separately approved smaller scoring allowance. A timeout or malformed receipt earns no credit. Hit direction never changes the timing grade. A saved JSON receipt can be inspected through **Import receipt for replay**. Imports cannot become live evidence. Compare H1 and H3 costs before committing to a project.
