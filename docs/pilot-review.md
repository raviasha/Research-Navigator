# H2 pilot source audit

[Architecture](architecture.md) · [Acceptance tests T09–T11](acceptance.md) · PRD §6, lines 192–275

**Reuse the paired retrieval engine and its evidence. Replace the local review and scoring state.** This static inspection predates authorisation. See [the verification report](verification.md) for subsequent measurements. Timing admissibility is pending.

## Input identity and checks

| Input | SHA-256 |
| --- | --- |
| Supplied `Research_Navigator_Codex_Brief.md` and [local snapshot](reference/Research_Navigator_Codex_Brief.md) | `123060897ca74681d95a45ab90b455e8f8dd8c1629374393f2d0e34982ac3222` |
| Supplied `Research_Navigator_Pilot_Source.zip` | `a964a664dc3bdda89a9fb682b3397d35d97964710bb1bf11bc70e85557796d0f` |
| `pilot/data.json` | `d5571242ad5f2b6f733c353c0a26a6be812515c54ea42ca7fff1c50699ab69f8` |
| Compact JSON sample array, in supplied order | `60abae43abce3a77e6ed01b614cd76d264627e7313fc9e67bbc0053d69b50ea2` |
| Full cleaned LongMemEval-S input as declared by the PRD and manifest | `d6f21ea9d60a0d56f34a05b609c79c88a451d2ae03597821ea3d5a9678c3a442` |

- Matched all 11 payload files against the twelfth file, `pilot/SHA256SUMS`. Independently matched the standalone HTML to the template with the four supplied substitutions. Recomputed the sample digest and checked recorded hits against the saved top-five lists.
- The archive contains 20 development questions, 979 session rows and 976 distinct short session hashes across questions. Preserve every question's complete candidate set. Never deduplicate across questions. All 20 gold hashes are distinct. The other 27 eligible cases are absent from the sample.
- The full 500-record dataset is outside the ZIP. The manifest and preparation script report 56 non-abstention assistant questions less one repeated ID and eight incomplete role cases, leaving 47 questions with 2,278 sessions. The upstream count, ordering and original source digest cannot be independently rederived from the ZIP. Verify the supplied sample locally and label upstream counts as manifest-derived. Any optional full preparation belongs in a separate environment outside the demo, with no retrieval on reserved cases.
- Keep the ZIP in the supplied Downloads location until approval. For import verify the ZIP and individual hashes first, record upstream hashes and any changes, retain the original fixtures and include the exact `LICENCE` text for the benchmark data, © 2024 Di Wu. The pilot README leaves the project licence to the team.

## File-level decisions after approval

| Archive path under `pilot/` | Finding | Phase 1 action |
| --- | --- | --- |
| `prepare.py` lines 5–33 | Pins cleaned release `98d7416c24c778c2fee6e6f3006e7a073259d48f`, excludes invalid cases, sorts by SHA-256 of `RN-v1\|question_id`, encodes each question's words separately and hashes session IDs | Preserve as provenance and optional reproducibility utility. Do not fetch the full dataset in the app |
| `data.json`, `LICENCE`, `README.md` lines 28–37 | Transformed sample, counts, exclusions, provenance, hashed references and notice | Stage only the verified sample and notice for execution. Separate scoring labels from ranking input |
| `engine.js` lines 3–28, 40–67 | Paired ranking, alternating order by case/pass, label lookup after ranking, repeated rank checks, projection | Retain in a small versioned Node module. Preserve BM25 and tie handling. Compare every deterministic field to the original |
| `engine.js` lines 29–39, 51, 60 | Trusts supplied aggregate metadata, compares total lengths, checks wall time after each pass | Verify digests, counts and per-session equality independently. Impose a parent-process timeout separate from the adjustable projected budget |
| `engine.js` lines 2, 68–77 | Threshold logic tied to a hardcoded base of 50 | Use as a policy test oracle. Compute the applicable grade and all scores once in the server using the saved rubric |
| `measure.cjs` lines 5–28 and `reference-run.json` | Invalid cap and data checks, thresholds, reversal test, exact case comparison excluding device time | Keep as regression reference. Run upstream checks in a disposable copy after approval because the harness writes `measured.json` |
| `ui.js` lines 7–44, 45–59, 91–128 | Browser storage, cap-only repeat warning, fixed values, mutable decisions, failed attempt shown transiently | Reuse interaction sequence, explanatory language and per-question view. Replace state with server revisions, immutable attempts including failures, separate authorisation and disposition, full configuration identity and controlled replication |
| `template.html` lines 37–116, `build.py`, `Research_Navigator_Pilot.html` | Standalone presentation, method notes, approval dialog and embedded app | Keep as offline reference for parity. Integrate review in the common inspector and results views. Do not embed the standalone as an alternative sign-off path |

## Protocol invariants

For each question use the existing lowercase `[a-z0-9]+` word encoding, distinct query terms, BM25 with k1 = 1.2, b = 0.75, and positive IDF `ln(1 + (N − df + 0.5)/(df + 0.5))`. Order equal scores by the ascending first 12 hex characters of the session ID's SHA-256. For every session set n to the smaller of the user length and the word cap. Arm A takes those first n words. Arm B replaces the tail with the first available assistant words, up to floor(n/2). Assert equal lengths on **each** session. A change of the gold ID may change a hit, never either ranked list.

| Recorded cap | A hits | B hits | Δ in percentage points | Improved / declined / unchanged | Words per arm |
| --- | --- | --- | --- | --- | --- |
| 128 primary | 18/20 | 19/20 | +5 | 2 / 1 / 17 | 104,362 |
| 64 sensitivity | 19/20 | 18/20 | −5 | 1 / 2 / 17 | 58,028 |
| 256 sensitivity | 18/20 | 19/20 | +5 | 2 / 1 / 17 | 169,394 |

These are stored observations on the same 20 questions. The 128-word Node reference projected 33.7–128.4 ms on Linux x64, Node 24.24.0. The PRD reports a separate browser range. Neither is a target for the demo machine. Measure indexing, search and scoring together for five paired passes, alternating order. Project each elapsed time by 2,278/979 and show the range. Exclude download, preprocessing, model calls and review. This is a planning estimate. Five passes do not create 100 observations.

## Proposed integration boundary

The server validates the approved protocol hash, dataset hash, cap, budget, tool version, baseline ID and stop rule. Start one fixed local Node entry point with a typed request and allowlisted inputs. Persist raw timing, environment, paired ranks and failures by attempt ID. Reject mismatched or partial receipts. A labelled import can support inspection and the recorded Z3 example, never a live acceptance check. The reviewer then accepts or withholds evidence. Only accepted timing can change H2's provisional feasibility. The conditional roadmap should recommend comparable costs for H1/H3 and a future paired cap comparison on fresh data if justified. A reversal at 64 words limits generalisation.
