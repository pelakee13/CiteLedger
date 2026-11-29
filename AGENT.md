# Agent design

**Track:** Research & Study. **Trigger:** delivery of a retraction-notice DOI. **Outcome:** persistent, deduplicated review cases that contain the affected passage, its location and source evidence.

1. The supervisor checks the stop latch and starts an isolated worker process. Isolation here provides lifecycle control; this process uses the operating-system permissions of the caller.
2. The source resolver accepts a DOI, fetches metadata from a fixed Crossref host in live mode, or reads a curated publisher relation in offline mode. It checks the returned notice ID, update type and target count. The report cannot provide the source endpoint.
3. The scanner bounds the Markdown workspace, masks citation links before splitting sentences, and matches the exact original-work DOI. Unrelated documents yield no cases.
4. A supervised nearest-example text classifier derives TF-IDF weighted unigram and bigram representations from the 24 labeled English sentences in data/training.tsv. It compares the passage with both citation roles by cosine similarity. It combines the predicted role with lexical cues and a minimum margin. Weak agreement, instruction-like prose, and competing DOIs route to a human reader. Similarities are not calibrated probabilities. No hosted LLM is used at runtime.
5. Evidence-dependent and uncertain passages become SQLite cases. Historical decisions remain available in the run ledger. One transaction stores cases and the completed run. A unique passage key keeps repeated or concurrent events from opening duplicate cases.
6. Live JSONL events expose source, decisions, reasons, scores and observed tool outcomes. The dashboard reads them on loopback. The exported HTML embeds the run and works offline.

**Design choice.** File reads, network destinations, tools and write operations are determined by application code. The model has one decision to make, the role of a citation, and its only possible outcomes are review, historical or ambiguous. The agent updates the team's queue while leaving the scientific text with its authors.

**AI-assisted development:** Codex assisted with the project code, documentation, examples and recording workflow. The runtime model is a locally trained statistical baseline. The training and evaluation sentences are author-designed examples and do not establish field performance.

**Next engineering milestone:** test independently annotated citations from multiple fields, measure missed evidence, and compare the baseline with a stronger language model on the same labels. Add reference-key resolution once a judge can reproduce that comparison.
