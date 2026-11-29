# Test evidence

19 standard-library unit and integration tests cover exact DOI matching, document boundaries, concurrent delivery, source verification, ambiguous text, duplicate events, malformed data, cancellation, recovery and local failure behavior. See unit-run.txt for the executed test output. The held-out role check uses 16 new author-written sentences distinct from the training set. See role-evaluation.txt for its complete output.

| Intended role | Evidence prediction | Historical prediction | Ambiguous prediction |
| --- | ---: | ---: | ---: |
| Evidence (6) | 4 | 0 | 2 |
| Historical (6) | 0 | 4 | 2 |
| Ambiguous (4) | 0 | 0 | 4 |

12 of 16 exact roles matched. Four passages were sent to contextual review through abstention. All six evidence passages reached the review queue on this sample. Two historical passages unnecessarily reached the queue. This small, author-designed sample does not measure general accuracy.

**External dependencies.** A live Crossref lookup was verified on 2026-11-29 in this environment, see traces/live-crossref-success.jsonl. The first live attempt in this environment reached Crossref but failed with "Non-retraction or mixed update; no action", because Crossref returns three update-to rows for the same target, two retraction rows and one correction row from 2020. verify_record was fixed to accept a single distinct target when at least one row is a retraction, while still rejecting a correction alone, conflicting targets, and a self relation. A new test covers the mixed update case. The adapter was also exercised against controlled metadata and a simulated timeout. The recorded end-to-end run used the explicitly labeled, curated Nature relation checked against PubMed. The browser dashboard's loopback port could bind, but this environment blocked loopback clients. Use the terminal monitor or standalone HTML to inspect the demonstrated run.

**Official Trap Pack.** See [the 20 original inputs and a positive control](trap-pack/RESULTS.md) for input-level observations, coverage limits and recorded traces.
