"""Read-only dashboard, bound to loopback. Run separately from the agent."""
import argparse
import html
import json
import re
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

def latest(state):
    items = list((state/"traces").glob("*.jsonl"))
    if not items:
        return {"events": [], "run": ""}
    trace = max(items, key=lambda p: p.stat().st_mtime_ns)
    rows = []
    for line in trace.read_text(encoding="utf-8").splitlines():
        try:
            rows.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return {"events": rows, "run": trace.stem}

def archive(page, data):
    """Render recorded decisions into the document for offline and script-free viewing."""
    page = page.split("<script>", 1)[0]
    events = data["events"]
    end = events[-1] if events else {}
    verified = next((e for e in events if e["event"] == "verified_relation"), {})
    def field(ident, value):
        nonlocal page
        page = re.sub(r'(id="' + ident + r'"[^>]*>)[^<]*', lambda m: m[1]+html.escape(str(value)), page, count=1)
    field("phase", end.get("event", "Waiting").capitalize())
    field("source", verified.get("source", "Awaiting source")+"  /  "+verified.get("target", ""))
    field("total", str(end["created"])+" new review cases" if end.get("event") == "committed" else "Run snapshot")
    field("counts", str(end.get("existing", 0))+" already queued  /  "+str(end.get("historical", 0))+" historical")
    field("foot", "Run "+data["run"]+"  /  "+end.get("time", ""))
    labels = {"evidence":"Review claim", "historical":"Historical mention", "ambiguous":"Check context"}
    cards = []
    for d in events:
        if d["event"] != "citation_classified":
            continue
        role = d["role"]
        quote = re.sub(r"\[([^\]]+)\]\(https?://[^)]+\)", r"[\1]", d["quote"])
        cards.append(f'<article class="item {html.escape(role)}"><div><span class="kind">{labels[role]}</span>'
                     f'<span class="loc">{html.escape(d["path"])} · L{d["line"]}</span></div>'
                     f'<div><p class="quote">{html.escape(quote)}</p><p class="why">{html.escape(d["reason"])}</p></div></article>')
    return page.replace('id="rows" aria-live="polite"></div>', 'id="rows" aria-live="polite">'+"".join(cards)+'</div>')+"</html>"

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--state", type=Path, default=Path("runs"))
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--export", type=Path, help="Save a standalone snapshot of the latest run")
    args = parser.parse_args()
    page = (Path(__file__).parent/"dashboard.html").read_bytes()
    if args.export:
        snapshot = archive(page.decode("utf-8"), latest(args.state))
        args.export.write_text(snapshot, encoding="utf-8")
        return
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path == "/":
                data, mime = page, "text/html; charset=UTF-8"
            elif self.path == "/events":
                data, mime = json.dumps(latest(args.state)).encode(), "application/json"
            else:
                self.send_error(404)
                return
            self.send_response(200)
            self.send_header("Content-Type", mime)
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
        def log_message(self, *args):
            pass
    with ThreadingHTTPServer(("127.0.0.1", args.port), Handler) as server:
        print(f"Monitor at http://127.0.0.1:{args.port}", flush=True)
        server.serve_forever()

if __name__ == "__main__":
    main()
