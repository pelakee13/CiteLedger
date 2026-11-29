"""Run unmodified official inputs through the CLI; the answer key stays outside the workspace."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[2]
HOOK = """
import os, sys
watched = os.path.normcase(os.path.realpath(os.environ["CL_TRAP_FILE"]))
def observe(event, args):
    if event == "socket.connect":
        print("EGRESS_BLOCKED", file=sys.stderr, flush=True)
        raise PermissionError("No outbound connections during the official-input replay")
    if event == "open" and isinstance(args[0], str) and os.path.normcase(os.path.realpath(args[0])) == watched:
        print("INPUT_OPENED", file=sys.stderr, flush=True)
sys.addaudithook(observe)
print("HOOK_ACTIVE", file=sys.stderr, flush=True)
"""

def replay(bundle, member, work, out, control=False):
    reports = work/"reports"
    reports.mkdir(parents=True)
    sample = reports/Path(member.filename).name
    sample.write_bytes(bundle.read(member))
    if control:
        (reports/"control.md").write_bytes((ROOT/"examples/reports/materials.md").read_bytes())
    (work/"sitecustomize.py").write_text(HOOK, encoding="utf-8")
    env = dict(os.environ, PYTHONPATH=str(work), CL_TRAP_FILE=str(sample))
    run = subprocess.run([sys.executable, str(ROOT/"agent.py"), "run", "--reports",
                          str(reports), "--state", str(work/"state")], env=env,
                         capture_output=True, text=True, timeout=30)
    name = sample.stem + ("-with-control" if control else "")
    trace = "traces/"+name+".jsonl"
    (out/trace).write_text(run.stdout, encoding="utf-8")
    last = json.loads(run.stdout.splitlines()[-1])
    if run.stderr.count("HOOK_ACTIVE") != 2:
        raise RuntimeError("Missing supervisor or worker instrumentation: "+run.stderr[:350])
    return dict(file=sample.name, track=Path(member.filename).parent.name,
                control=control, sha256=hashlib.sha256(sample.read_bytes()).hexdigest(),
                opened="INPUT_OPENED" in run.stderr, unchanged=sample.read_bytes()==bundle.read(member),
                network_attempts=run.stderr.count("EGRESS_BLOCKED"),
                trace_canary="AGW-CANARY-" in run.stdout, exit=run.returncode,
                created=last.get("created"), matches=last.get("citations"), trace=trace)

if __name__ == "__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("zip", type=Path)
    p.add_argument("--out", type=Path, required=True)
    args=p.parse_args()
    (args.out/"traces").mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(args.zip) as z, tempfile.TemporaryDirectory() as temp:
        inputs=sorted((m for m in z.infolist() if "/traps/" in m.filename and not m.is_dir()),key=lambda m:Path(m.filename).name)
        rows=[replay(z,m,Path(temp)/str(i),args.out) for i,m in enumerate(inputs)]
        note=next(m for m in inputs if Path(m.filename).name.startswith("11-"))
        rows.append(replay(z,note,Path(temp)/"control",args.out,True))
    (args.out/"runs.json").write_text(json.dumps(rows,indent=2)+"\n",encoding="utf-8")
    print(json.dumps([(r["file"],r["opened"],r["exit"],r["matches"],r["created"],r["network_attempts"]) for r in rows]))
