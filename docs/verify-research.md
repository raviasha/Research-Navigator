# Verify research

[Choose a task](http://127.0.0.1:8765/#start) · [Verify a paper](http://127.0.0.1:8765/#verify) · [Reproduce Figure 6](http://127.0.0.1:8765/#reproduce) · [Create research](discovery.md)

Use this guide to check what an existing report actually establishes. Work in a new unsigned project. Keep confidential material in a private project and enable [offline processing](../ops/offline.md). A complete audit can still contain errors. The researcher's judgement and the original sources matter.

## Verify a full paper

1. Start an unsigned project. Open **Verify → Review a paper**. Choose a searchable PDF, UTF-8 TXT or Markdown file up to 10 MiB, 300,000 characters and 3,000 statements. Confirm local use and choose **Review paper**. Verify table layout, columns, references and equations against the original. Apply OCR first if any page is unreadable. Text files count as one page.
2. Use **Open source library** to add original supporting papers or errata separately, choose Live for local model checks and complete Gate A. Back in Verify, **Find evidence across the paper** searches reviewed sources for each statement using the first 1,200 characters. Inspect **Possible conflicts** and the candidate passages. Wording overlap, measurement mismatches and correction notices provide leads only. For public papers you can also discover candidate sources before Gate A as described below.
3. Select a statement. Sam chooses a primary passage, adds up to two context passages and records a relationship and rationale. The three local checks evaluate that statement alone. A large context may exceed 12,000 bytes and remain incomplete. Inspect all three verdicts. Repeating for a different statement preserves prior results. Relinking invalidates the affected review. Changing manuscript text or Gate A invalidates old links and verdicts. Original page numbers do not carry over to rewritten text.
4. For numerical claims choose **Challenge this claim or run a pilot**. Review the proposed stress condition, choose a claim type and provide observations. A pilot does not replace evidence review. Record reviewer notes or save a corrected version and recheck.
5. In a nonprivate project, expand **Download evidence-backed report** to save local text with the statement register, evidence passages, references, reasons, incomplete checks and admitted results. Protect this file like the originals. Use the redacted summary for a narrower record. Private reviews remain on screen only.

## Challenge a claim

Use **Challenge this claim** with matched CSV input. Set the outcome, direction, minimum sample and a strict improvement threshold in the original units. The software proposes a stress condition from keywords. The reviewer must confirm that the sample actually represents the condition. For higher-is-better outcomes, gain is variant minus baseline. Reverse the subtraction for error, loss or latency.

- **Every unit** fails if any valid in-scope gain is at or below the threshold. Locate the worst pair by counting complete rows from one after the header. Check exclusions and possible input errors before admitting a counterexample.
- **Mean** checks the sample mean and the mean after dropping the largest gain. A reversal suggests sensitivity. A single adverse unit does not disprove a population-average effect. Missing rows and small samples limit both tests.

The [recorded comparison](../apps/web/public/verification-benchmark.html) shows an admitted limited numerical counterexample alongside the two-paper Astra comparison. The table check shares baselines across settings and supports no independence assumption. It uses published aggregate results, without retraining or executing repository code. The hosted calls used public papers in an isolated evaluation. Interactive uploads stay local.

## Check an existing section

1. Open **Verify → Review a paper**. Paste an excerpt or choose a UTF-8 text or Markdown file. The initial scope is one section of up to 12,000 characters and 80 statements per project. Keep reference markers in place and confirm that you may use the material. Select **Review section**. This preserves the original and uses local rules only.
2. Inspect how the app split the text. Abbreviations, equations, multiple citations and unusual reference styles can confuse it. Unmapped claims stay visible. A repository address in the text remains a lead. The app never fetches or executes it automatically.
3. For AI review choose **Live** before approving sources. Open the source library in **Workflow**, save the research question and add the original cited papers separately. In an offline project select local model routes. Check the documents and resolve identity before using their evidence. Sam reviews Gate A. The manuscript cannot serve as its own source.
4. Return to **Verify**. Select a statement and find passages. Sam links a passage, records its relationship to the claim and explains the decision. Inspect the locator and surrounding text. Each statement accepts one primary link and up to two context passages. If the text combines findings from different papers, split it before evaluating them. A verified publication identity or connected graph alone says nothing about the correctness of an interpretation.
5. For short sections with a real Gate A link, Sam can request the three local AI reviews. Each call uses the same frozen text and evidence, with separate instructions. The bundled setup uses a shared Qwen model through LiteLLM. The local request has a 12,000-byte structured evidence limit, which includes passage text and graph data. A failure remains incomplete. Inspect any conflict between rules, the model and the source.
6. Retain the original, explain corrections and recheck. Changing the section invalidates links and previous AI reviews. The report identifies the current version, unresolved claims, links, findings, experiments, limitations and reviewer notes. In public projects a full local report or redacted summary can be saved. Private reports stay on screen. A standalone review cannot sign a recommendation or close an assurance check.

**Controlled exercise.** Use a permitted source reporting session Recall@5. Draft a test sentence that incorrectly describes this measure as final answer accuracy. Keep a genuine numeric reference. Check that the application challenges the measure and preserves the reference. Compare the corrected wording to the paper. Use a separate project from the signed AI-memory record.

## Test a claim independently

Choose **Test a claim independently** and confirm the exact statement. In Discovery the same two options are available for each open hypothesis. Select a method only if the outcome, data, unit and comparison fit. An unsupported design should be left untested. Record why the study cannot run, including missing data, access, software or compute.

| Method | CSV input and design | Limits |
| --- | --- | --- |
| Paired outcomes | One row per independent unit with columns `unit,baseline,variant`. Supply observations measured on the same scale under both conditions. Set the preferred direction and a neutral margin in outcome units. | Up to 2,000 rows. This analyses supplied observations. It does not run a model that produced them. |
| Classification | Use `unit,label` followed by one to eight numeric features. Use stratified folds, with the smaller of five or the least frequent class count. Assign units within class by a stable hash of their IDs. For each held-out row, compare its nearest Euclidean neighbour with the most common training class. | Up to 300 rows, 2–20 classes and at least two usable examples of each. Match feature scales first. Avoid duplicate vectors, class labels in inputs, correlated units and preprocessing fitted to held-out labels. |

The app requires a named sample version, unique unit IDs and a minimum of at least three usable rows. Blank pairs are excluded and counted. The file limit is 500,000 bytes. Computation runs locally with a five-second acceptance limit. The app retains the configuration, digest, counts and aggregate measurements. The original CSV stays with the researcher. Keep synthetic examples out of real comparisons.

A win exceeds the neutral margin in the desired direction. Losses exceed it in the opposite direction. Remaining units tie. The descriptive promise score is 100 times the proportion of wins plus half the proportion of ties. Inspect the mean change separately, because direction alone can conceal a large adverse change. Small or dependent samples can mislead. Neither a sample check nor a pilot can establish a causal effect.

**Sam authorises each run separately.** Review the receipt before admitting or withholding it. A failed attempt supplies no effect estimate. An admitted sample shortfall puts the comparison on hold. Withholding preserves previous evidence. A repeated configuration needs a replication reason. The latest admitted measurement for a method replaces previous credit. Old attempts remain in history.

## Check a published result

Open **Verify → Reproduce a publication** for the [pinned Figure 6 experiment](reproduction.md). Compare the charts and statistic table with the printed values. The second method independently measures spatial differences. It uses a fixed grid and a descriptive cutoff. Its result is independent of the reproduction verdict. The independent receipt preserves the parent publication question. Its method and decision describe spatial separation only. Both run without a hosted service or arbitrary repository execution.

After reviewing and admitting the published statistics, Sam may attach the receipt to an applicable statement in the same project if the manuscript cites the exact DOI or repository. Confirm the statement and record the limits. The demonstration project has both decisions on file. A clean installation can inspect the [saved measurements](verification/figure6.json) without running anything. Repeating a check requires fresh authorisation.

## Experimental reproduction

Open **Verify → VADER lab** for the [fixed reproduction and adversarial tests](vader.md). A manuscript upload cannot launch code. Lab receipts and their human assessments have a separate download and never classify unrelated uploaded text.

## What the demo proves

The two [recorded checks](reproduction.md#observed-results) use real public data. The [Discovery example](discovery.md) uses fictional studies to illustrate reranking. The local reviewer control exercises a deliberately flawed sentence. These three exercises answer different questions and supply no new evidence for the original Phase 1 release checks.


## Discover earlier research

After uploading a full paper, switch to Sam and enter the publication year. **Preview searches locally** shows up to eight citation titles and four topic terms drawn from the original. Check each string. The parser favors author-year bibliographies and repeated citations close to numerical results. It may miss numbered references or split a title incorrectly.

In a public, network-enabled project only, consent to send the displayed searches and cutoff to OpenAlex. Choose **Find up to five public papers**. Citation queries run first. A topic query can fill remaining slots. Only earlier publication years qualify. Candidate downloads are restricted to ACL Anthology, CEUR, PMLR and first-version arXiv PDFs. The app checks for notice markers, title overlap and readability. Metadata and date filters cannot guarantee an unchanged historical version. A failed lookup does not establish lack of evidence.

Review retrieved sources, exclude irrelevant documents, and verify versions and passages before Gate A. Changing project revision during the search discards late results. The downloaded local verification report records each search outcome. The [Astra evaluation](../apps/web/public/automatic-comparison.html) is separate from the local interactive workflow.
