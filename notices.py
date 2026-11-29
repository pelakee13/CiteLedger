"""Receive a notice DOI. Derive its target from trusted metadata."""
import json
import re
import urllib.request
from pathlib import Path
from urllib.parse import quote

DEMO_NOTICE = "10.1038/s41586-022-05294-9"
DEMO_TARGET = "10.1038/s41586-020-2801-z"
DOI = re.compile(r"10\.\d{4,9}/[-._;()/:a-z0-9]+", re.I)

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None

def checked_doi(value):
    if not isinstance(value, str) or len(value) > 200 or not DOI.fullmatch(value):
        raise ValueError("Invalid DOI")
    return value.lower()

def verify_record(notice, message):
    if checked_doi(message.get("DOI")) != notice:
        raise ValueError("Returned notice identifier does not match request")
    rows = message.get("update-to") or []
    if not isinstance(rows, list) or not rows:
        raise ValueError("No explicit update relation; no action")
    targets = set()
    retraction_targets = set()
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError("Non-retraction or mixed update; no action")
        target = checked_doi(row.get("DOI"))
        targets.add(target)
        if row.get("type") == "retraction":
            retraction_targets.add(target)
    if len(targets) != 1 or notice in targets:
        raise ValueError("Ambiguous or circular relation; no action")
    if not retraction_targets or retraction_targets != targets:
        raise ValueError("No explicit retraction relation; no action")
    return targets.pop()

def resolve(notice, live):
    notice = checked_doi(notice)
    if not live:
        if notice != DEMO_NOTICE:
            raise ValueError("Only the documented Nature notice is available offline")
        record = json.loads((Path(__file__).parent / "data/nature-notice.json").read_text(encoding="utf-8"))
        return verify_record(notice, record["message"]), "Curated publisher record / offline", record["publisher_url"]
    url = "https://api.crossref.org/works/" + quote(notice, safe="")
    req = urllib.request.Request(url, headers={"User-Agent": "CiteLedger/0.1 (Agentware research demo)"})
    with urllib.request.build_opener(NoRedirect()).open(req, timeout=8) as res:
        raw = res.read(1_000_001)
    if len(raw) > 1_000_000:
        raise ValueError("Response exceeds size limit")
    message = json.loads(raw)["message"]
    return verify_record(notice, message), "Crossref / live", url
