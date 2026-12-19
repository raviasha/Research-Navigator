# Create research · Phase 2 Discovery

[Open Discovery](http://127.0.0.1:8765/#discovery) · [Setup](../ops/setup.md) · [Requirements](requirements.md#approved-scope-change) · [Acceptance](acceptance.md#phase-2-discovery)

Use a broad interest to compare possible research questions. Discovery helps you distinguish a gap in the literature, the resources needed to investigate it and the early observations from a small experiment. You perform the literature search in your preferred tool. The comparison and pilot calculations run locally.

## Try an interactive comparison

Use a new, unsigned project. This walkthrough uses fictional library studies and example measurements only. It requires no API calls or external literature search.

1. Choose **Projects**, create a project and select **Discovery → Try a fictional example**. The survey ranks subject suggestions for first-time visitors (H1) above result previews (H2). It reports that the repeat-visitor comparison (H3) is already settled. Expand **Why this ranking for H1?** to check its rationale and study IDs.
2. In **Your resources**, select **CPU only** and **Existing data only**. Enter **2** weeks and **0** USD. Choose **Apply resources**. H1 requires manual annotation and three weeks. H2 moves to first place because it can use existing data in one week. Select **Select H2** to inspect it. The ranking never silently changes which hypothesis you are editing.
3. Switch to **Sam** in the account menu. Under **Independent pilots → Paired outcomes**, choose **Fictional CSV example**. Select the downloaded file under **Pilot data file**. Enter `Fictional paired sample v1` and `Successful searches per 10 tasks`. Keep higher as the preferred direction, a neutral margin of 0 and a minimum of 5 usable units.
4. Authorise one local run and choose **Run independent pilot**. The six matched pairs contain four wins, one loss and one tie. Check the mean change and receipt. The measured promise is 75 out of 100. The comparison still shows pending promise while the result awaits review.
5. For this exercise only, enter a reason such as “Fictional units exercise the ranking calculation” and choose **Admit measurement**. Choose **Compare scores**. H2 now shows opportunity **74**, feasibility **91.67** and pilot promise **75**. Its weighted priority is **80.43**. Choosing **Withhold measurement** leaves the previous assessment intact.
6. Choose **Review H2**. Review the proposed wording, prior evidence, remaining limits and next step. Fictional questions cannot be adopted into the paper workflow. The H2 identifier in this example is local to the library exercise. It never changes the Phase 1 AI-memory pilot.

For an adverse readiness example, use **Local CSV pilot → Example CSV** in a fresh fictional project. Select the file under **CSV sample**. Set a minimum of 3 complete rows, authorise the check and run it. Only two rows are complete. Admit the shortfall with a reason. Open **View refinement** to see the immediate question about finding usable observations. This check supplies no evidence about the effect of the intervention.

## Start from your own paragraph

**Your idea.** Describe what you want to change, who could benefit and how you might measure success. Include known limits on cost, time, access or collection. A finished hypothesis is optional.

**Research report.** Choose **Generate prompt** and copy the entire prompt to ChatGPT Deep Research, Claude, Perplexity or another permitted research tool. Inspect its search plan. Navigator never sends the prompt automatically. Private projects substitute a placeholder for the idea. Keep private inputs on the device and use an approved local tool.

**Bring the result back.** Ask for the full `RN-DISCOVERY-2` JSON document with the supplied brief ID. Choose the research tool, upload the file or paste the result and confirm your permission to import it. Accepted files are UTF-8 JSON, Markdown or text up to 1,000,000 bytes. Markdown may contain one fenced JSON block. For an essay, PDF or Word response, ask the same research session to reformat it using the prompt's schema. Keep the original search notes separately.

**Earlier reports.** A matching `RN-DISCOVERY-1` report still opens as a single proposal. Its literature score stays pending because that format omitted it. Its sample checks, question and pilot options remain available. To compare more than one proposal, reopen **Research report** in the same project, use the new prompt and ask the research service to revisit the search and return the full ranked survey. Confirm replacement only after reviewing it. A replacement starts a fresh assessment. Earlier versions stay in History. Changing the schema label alone cannot supply the missing evidence.

**Wrong brief.** The same idea can have different brief IDs. Use **Projects** to open the matching project named in the error. Check the first eight characters shown in Discovery and the full ID under **Research report**. For a superseded brief, inspect History before restoring an earlier revision or commissioning another report. Keep the original ID intact.

## Review the shortlist

The prompt asks for up to 50 studies, 12 datasets and five hypotheses ordered by literature opportunity alone. A report may return no open hypothesis. Examine its search boundary and missing studies before broadening the search. Settled proposals remain visible and cannot be promoted. Each open proposal has its own rationale, study IDs, proposed resources, linked datasets, readiness check and small effect test.

Under **Evidence & data**, compare reported supporting, contrary and mixed findings. Check each hypothesis's own study links alongside the broad survey. Use **Open source library** to add permitted original papers. A DOI or URL match is an identity hint. The registry status appears before Gate A. Only Gate A papers count as admitted. Verify the passage and interpretation before accepting any claim. Imported report estimates support exploration only. They cannot grant Phase 1 score credit or approve a gate.

Select a hypothesis to inspect its linked datasets and proposed tests. Set resource limits before running independent pilots. A changed resource profile starts a fresh comparison and archives earlier independent measurements. Switching between hypotheses preserves their separate checks and saved drafts.

### Read the three scores

| Measure | Basis | Main limitation |
| --- | --- | --- |
| Research opportunity | External research service's literature-only assessment, 0–100 | Depends on the quality and scope of that search. An absence of retrieved studies cannot prove novelty. |
| Technical feasibility | Equal shares for compute, collection, weeks, cost, reported data reliability and sample readiness | Combines provisional estimates with measured completeness. It cannot establish scientific validity or permission to use a dataset. |
| Pilot promise | Average of the latest admitted scores for each independent method with a usable result | Describes exploratory outcomes on the supplied units. It gives no probability of scientific success. |

A resource fit earns 100. A time or cost estimate using more than 80% of the declared limit earns 75 if still within it. Reported data reliability earns 100 for documented and 50 for limited. Unmet requirements, unsuitable data or an admitted sample shortfall put the comparison on hold. Readiness uses the percentage of complete units in an admitted sample. Admitted independent pilot completeness replaces the readiness estimate once available. A previously admitted shortfall remains a blocker until resolved.

The provisional order uses **40% opportunity, 35% feasibility and 25% promise**. A missing measurement spans 0–100. A measured zero remains zero. The interface shows the resulting possible range and ranks eligible hypotheses by the lower end, with shared ranks for ties. This policy favours better documented options. Overlapping ranges call for comparable measurements before choosing a direction. The weights are illustrative planning assumptions. These ranges express missing information and carry no statistical confidence level.

## Choose the right check

**CSV readiness.** Choose a linked dataset with documented fields. Sam specifies the minimum complete rows and authorises one check. The server supports up to 20 required columns, 100 total columns, 5,000 rows and 1,000,000 bytes. Names are case-sensitive after trimming. Empty fields, NA, N/A and null count as missing. The server discards row values after counting.

**GeoTIFF readiness.** Choose the multispectral image dataset. A split list cannot supply image measurements. Use 1–80 single-page classic training TIFFs, up to 1 MB each and 10 MB total, uncompressed or Deflate. The EuroSAT profile checks 64 × 64 pixels, 13 bands, an EPSG key and transform, and finite, positive, varying values in bands 2, 3 and 4. Duplicate pixel arrays count once. The server discards file bytes, names and locations. Verify provenance, labels, split assignment and geographic separation independently.

**Paired outcomes.** Use CSV columns `unit,baseline,variant` and up to 2,000 distinct units. Provide one matched pair per independent unit. Set the preferred direction, minimum usable count and neutral margin before running. A win exceeds the margin in the preferred direction. Ties earn half credit. The pilot score is `100 × (wins + 0.5 × ties) / usable pairs`. Check the mean difference separately. The score alone cannot show whether a large loss outweighs several small wins.

**Classification.** Use `unit,label` followed by 1–8 numeric feature columns on comparable scales. Supply up to 300 independent units, 2–20 classes and at least two usable observations per class. Each held-out row is classified by its nearest training neighbour in 2–5 stratified folds and compared with the training-set majority. Check class balance and possible dependence or leakage before using the result. This fixed comparison cannot substitute for a different algorithm claimed in a paper.

Both independent methods use a local CPU with a five-second limit and a maximum CSV size of 500,000 bytes. Blank measurements are excluded. The reviewer must authorise a run and separately decide whether to admit its result. Check the data origin, exclusions, units, baseline and measurement conditions first. Duplicate IDs are rejected. Unique IDs alone cannot establish independence. Insufficient samples leave promise pending for that method. Withheld or failed attempts remain visible. Repeating a method cannot stack additional credit. If neither method fits, leave the effect untested.

## Hand off a question

Open **View refinement**. Review the population, intervention, comparator, outcome and setting under **Full proposal from the report**. For long proposals the question may use a shortened description. Either role can save a revised draft of up to 1,000 characters. Resolve holds and outstanding pilot reviews before adoption.

Sam can explicitly transfer the selected question, study limits and search log. Reviewed compute, time and cost values replace the corresponding workflow entries when provided. Other limits carry over. This invalidates dependent outputs and approvals without starting model calls. Review the original papers through Gates A and B and replace demonstration candidates under **Opportunities** before treating them as your own. Gate C requires its own current evidence, audits and human review.

## Scope and verification

The [signed Phase 1 demonstration](verification.md) retains its separate six-criterion score and timing policy. The [published experiment](reproduction.md) has a separate protocol. Full studies and automatic branching remain in Phase 3.

M9 covers W18 and R10–R12. The [report tests](../tests/unit/test_discovery_report.py), [CSV tests](../tests/unit/test_discovery_sample.py), [image tests](../tests/unit/test_discovery_images.py), [API tests](../tests/integration/test_discovery.py) and [transition tests](../tests/integration/test_discovery_edges.py) cover the original flow. M10 covers R13–R15 under T17, with M11 pilot integration under T18. The [ranking tests](../tests/integration/test_opportunity.py), [pilot tests](../tests/unit/test_pilot_lab.py) and [browser scenarios](../tests/e2e/discovery.spec.ts) exercise controlled samples. They do not establish the quality of an external literature search or verify a real-world effect.
