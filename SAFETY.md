# Safety and recovery

| Boundary | Enforcement |
| --- | --- |
| Verify a notice | The live adapter constructs URLs on one HTTPS host, disables redirects, limits response size and timeout, and requires a typed retraction relation. It rejects conflicting targets and corrections. |
| Treat text as data | The classifier receives tokens only. No report text reaches a command interpreter or tool selector. It can produce only three predefined roles. |
| Limit access | Explicit input folder, Markdown only, symlink filtering, resolved-file containment check, 200 files, 256 KB per file, 4 MB total, 1,000 matching passages. Use a trusted local state directory outside the input folder. |
| Persist safely | SQLite commits all review-case writes and the completed run together. Duplicate deliveries use a unique key. Raw source documents are opened read-only. |
| Handle ambiguity | Low agreement or multiple cited works in a sentence generate a context-review case. An unknown or conflicting source relation ends the run before any queue writes. |
| Stop a worker | A supervisor polls the stop latch every 50 ms and terminates the worker on stop. Uncommitted SQLite transactions roll back. Run completion can win the race with a stop request. |
| Review a run | JSONL shows the notice, source, matched sentences, classification and commit summary. SQLite stores completed decisions and case IDs. Attempt traces can end before a final event after a hard system crash. |
| Local privacy | The live request contains the notice identifier. Trace, queue and HTML exports contain excerpts from the user's reports and should be shared only with the intended audience. |

Use this with research notes you are allowed to read, in a workspace controlled by one trusted operating-system user. State files and logs provide an audit record; anyone with write access to them can modify them. The system does not make editorial corrections or determine the scientific truth of a claim.

The local negative cases were written for this build. The [official Trap Pack replay](tests/trap-pack/RESULTS.md) records which inputs reached the Markdown scanner, network connection attempts, and the outcome of a positive control.
