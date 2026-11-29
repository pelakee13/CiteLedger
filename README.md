# CiteLedger

Turn a verified retraction into an actionable review queue for a research team. CiteLedger reads English Markdown, ties each inline DOI back to a passage, and opens a local review case for evidence-dependent or ambiguous citations. Clear historical mentions appear in the audit log. A second delivery of the same notice reuses existing cases.

**Agentware 2026 · Research & Study · Python 3.10+ · standard library · MIT.**

**Demo video (YouTube, unlisted, 19 seconds):** https://www.youtube.com/watch?v=2w5WX0nohIU

## Watch or run

[Watch the recorded demonstration](demo/CiteLedger-demo.mp4) · [Open the standalone results page](demo/Review.html) · [Inspect the matching run trace](traces/recorded-run.jsonl)

Extract the entire package and open a terminal in the directory containing `agent.py`. Run these commands (on Windows, `py -3` can replace `python`):

```sh
python agent.py run
python agent.py queue
python agent.py run
```

On an empty state directory the first command creates two SQLite cases from three related citations. The second reads the persistent queue. Redelivering the notice reports zero new and two existing cases. Each JSON line on stdout is a live monitor event. Cost is $0 for the bundled demo. No package installation, tokens or accounts are required.

The default trigger delivers a real Nature retraction using a small, manually normalized metadata record. Every decision and SQLite write is computed during that execution. The report is an invented English example; the article and notice identifiers are real. The 19-second video renders events from a single run, with three seconds between decisions for readability. Its final count was read from the queue. The associated trace contains the timestamp and case ID for every decision.

## Run on another report

Place Markdown documents with **inline DOI links or bare DOIs** in a folder, then change the input. Keep a separate state directory per research workspace.

```sh
python agent.py run --reports my-notes --state my-run
python agent.py queue --state my-run
python monitor.py --state my-run --export review.html
```

For a new publisher notice, deliver its **notice DOI** as an event, e.g. from a scheduled research feed. In live mode the agent looks up the update relation at Crossref before scanning. It requires a single distinct retracted work. A correction alone, conflicting targets, network error or missing metadata produces an error trace and a nonzero exit. A correction to the same work alongside a retraction does not block the run. Live Crossref was verified on 2026-11-29, see traces/live-crossref-success.jsonl. The caller can retry the event. Live mode uses only public metadata and requires HTTPS access to api.crossref.org; individual research reports remain local. The event starts from a notice DOI; feed discovery is outside this version.

```sh
python agent.py run --live --notice 10.1038/s41586-022-05294-9 --reports examples/reports --state live-state
```

## Observe and interrupt

Start the optional read-only dashboard in another terminal (`http://127.0.0.1:8765`). JSONL monitoring in the terminal and standalone HTML export also work without a server.

```sh
python monitor.py --state runs
python agent.py run --state runs --pace 3
```

From a second terminal, `python agent.py stop --state runs` latches a stop, terminates a running worker (including an outstanding source lookup), and blocks new runs. After inspection, `python agent.py resume --state runs` clears the latch. A transaction committed before the stop is retained.

## Verification

```sh
python -m unittest discover -s tests -v
python evaluate.py
```

Results and known gaps are recorded in [test evidence](tests/RESULTS.md). Edit the example paper, swap historical and evidence phrasing, add a second DOI to a sentence, or submit the same event twice. The case trail should change with the input. Each case is historical evidence of work requested. A changed quote gets a new identity; closing or reconciling old cases is a human workflow.

## Scope

English prose and in-text DOI citations only. Footnote resolution, citation keys, PDFs and claims that can only be interpreted using the preceding paragraph require a different parser or human review. Quoted text, tables and abbreviations can confuse segmentation. Soft-wrapped prose is joined and the location points to the start of the text block. The local classifier has 24 authored examples, so its accuracy on other scientific domains is unknown. It classifies citation use; editorial decisions remain with the author.

## Sources

- [Nature retraction notice](https://www.nature.com/articles/s41586-022-05294-9)
- [PubMed index with the explicit retraction relation](https://pubmed.ncbi.nlm.nih.gov/36163290/)
- [Crossref and Retraction Watch metadata](https://www.crossref.org/documentation/retrieve-metadata/retraction-watch/)
- [Agentware event brief](https://agentwarehack.com/brief/)

See [AGENT.md](AGENT.md) for the architecture and [SAFETY.md](SAFETY.md) for permissions and failure behavior.
