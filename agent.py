"""CiteLedger CLI. Python 3.10+, standard library only."""
import argparse
from collections import Counter
from contextlib import closing
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
import time
import uuid

from model import RoleModel
from notices import DEMO_NOTICE, checked_doi, resolve
from scan import scan

BASE = Path(__file__).resolve().parent
SCHEMA = """
CREATE TABLE IF NOT EXISTS cases(
 id TEXT PRIMARY KEY, notice TEXT NOT NULL, target TEXT NOT NULL, path TEXT NOT NULL,
 line INTEGER NOT NULL, quote TEXT NOT NULL, role TEXT NOT NULL, reason TEXT NOT NULL,
 source TEXT NOT NULL, first_run TEXT NOT NULL, last_run TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS runs(id TEXT PRIMARY KEY, source TEXT, completed TEXT, decisions TEXT);
"""

def utc():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")

def emit(trace_path, event, **fields):
    row = dict(time=utc(), event=event, **fields)
    line = json.dumps(row, ensure_ascii=True)
    with trace_path.open("a", encoding="utf-8") as stream:
        stream.write(line+"\n")
    print(line, flush=True)

def execute(args, trace):
    root, state = args.reports.resolve(), args.state.resolve()
    if not root.is_dir() or root == state or state.is_relative_to(root):
        raise ValueError("Keep the run state outside the report directory")
    notice = checked_doi(args.notice)
    emit(trace, "resolve_notice", notice=notice, mode="live" if args.live else "offline")
    target, mode, url = resolve(notice, args.live)
    emit(trace, "verified_relation", target=target, source=mode, url=url)
    model = RoleModel()
    occurrences = Counter()
    decisions = []
    for path, n, quote, prose, mixed in scan(root, target):
        if len(decisions) >= 1000 or len(quote) > 8000:
            raise ValueError("Citation budget exceeded")
        role, reason, scores = model.classify(prose)
        if mixed:
            role, reason = "ambiguous", "Multiple sources support the same sentence."
        stable = [notice, path, " ".join(quote.split())]
        group = tuple(stable)
        occurrences[group] += 1
        key = hashlib.sha256(json.dumps(stable+[occurrences[group]]).encode()).hexdigest()
        row = dict(id=key, path=path, line=n, quote=quote, role=role, reason=reason, scores=scores)
        decisions.append(row)
        emit(trace, "citation_classified", **row)
        if args.pace:
            time.sleep(args.pace)
    run_id = trace.stem
    with closing(sqlite3.connect(state/"queue.sqlite", timeout=5)) as conn:
        conn.executescript(SCHEMA)
        with conn:
            conn.execute("BEGIN IMMEDIATE")
            created = existing = 0
            for d in decisions:
                if d["role"] == "historical":
                    continue
                key = d["id"]
                known = conn.execute("SELECT 1 FROM cases WHERE id=?", (key,)).fetchone()
                conn.execute("""INSERT INTO cases VALUES(?,?,?,?,?,?,?,?,?,?,?)
                    ON CONFLICT(id) DO UPDATE SET line=excluded.line, role=excluded.role,
                    reason=excluded.reason, last_run=excluded.last_run""",
                    (key, notice, target, d["path"], d["line"], d["quote"], d["role"],
                     d["reason"], url, run_id, run_id))
                if known:
                    existing += 1
                else:
                    created += 1
            conn.execute("INSERT INTO runs VALUES(?,?,?,?)",
                         (run_id, mode, utc(), json.dumps(decisions)))
    emit(trace, "committed", created=created, existing=existing, citations=len(decisions),
         historical=sum(d["role"] == "historical" for d in decisions), run=run_id)

def supervise(args):
    state = args.state.resolve()
    stop = state/"STOP"
    if state.is_relative_to(args.reports.resolve()):
        raise ValueError("State must be outside the input directory")
    state.mkdir(parents=True, exist_ok=True)
    if stop.exists():
        raise ValueError("Stop latch active. Inspect the state, then run resume.")
    trace_dir = state/"traces"
    trace_dir.mkdir(exist_ok=True)
    trace = trace_dir/(uuid.uuid4().hex+".jsonl")
    # The supervisor can terminate a pending network read as well as classification.
    worker = subprocess.Popen([sys.executable, str(Path(__file__).resolve()), *sys.argv[1:],
                               "--worker-trace", str(trace)])
    try:
        while worker.poll() is None:
            if stop.exists():
                break
            time.sleep(.05)
        else:
            return worker.returncode
    except KeyboardInterrupt:
        pass
    finally:
        if worker.poll() is None:
            worker.kill()
        worker.wait()
    # A commit that beat cancellation remains reconstructable in the SQLite run ledger.
    emit(trace, "stopped", run=trace.stem)
    return 130

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["run", "queue", "stop", "resume"])
    parser.add_argument("--state", type=Path, default=Path("runs"))
    parser.add_argument("--reports", type=Path, default=BASE/"examples/reports")
    parser.add_argument("--notice", default=DEMO_NOTICE)
    parser.add_argument("--live", action="store_true", help="Resolve the notice at Crossref")
    parser.add_argument("--pace", type=float, default=0, help="Seconds between decisions for teaching or recording (0-10)")
    parser.add_argument("--worker-trace", type=Path, help=argparse.SUPPRESS)
    a = parser.parse_args()
    if not 0 <= a.pace <= 10:
        parser.error("pace must be 0-10")
    if a.command == "run":
        if a.worker_trace:
            try:
                execute(a, a.worker_trace)
            except (OSError, ValueError, KeyError, TypeError, sqlite3.Error) as err:
                emit(a.worker_trace, "failed", reason=str(err))
                return 1
        else:
            return supervise(a)
    elif a.command == "queue":
        if not (a.state/"queue.sqlite").is_file():
            print("No review cases yet.")
            return 0
        with closing(sqlite3.connect((a.state/"queue.sqlite").resolve().as_uri()+"?mode=ro", uri=True)) as conn:
            conn.row_factory = sqlite3.Row
            for row in conn.execute("SELECT path,line,role,quote,source FROM cases ORDER BY path,line"):
                print(json.dumps(dict(row), ensure_ascii=True))
    elif a.command == "stop":
        a.state.mkdir(exist_ok=True, parents=True)
        (a.state/"STOP").touch()
        print("Stop requested. Writes already committed remain available.")
    else:
        (a.state/"STOP").unlink(missing_ok=True)
        print("Stop latch released.")
    return 0

if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError, sqlite3.Error) as exc:
        print(str(exc), file=sys.stderr)
        sys.exit(1)
