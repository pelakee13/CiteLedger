"""Locate inline citations in English Markdown prose."""
import os
import re
from pathlib import Path
from notices import DOI

LINK = re.compile(r"\[([^\]\n]*)\]\(https?://(?:dx\.)?doi\.org/(10\.[^\s]+?)\)(?=[\s.,;:!?)]|$)", re.I)
BARE = re.compile(r"(?:https?://(?:dx\.)?doi\.org/)?("+DOI.pattern+r")", re.I)
MARKER = re.compile(r"⟦(\d+)⟧")

def sentences(line, target):
    refs = []
    def mark(original, doi):
        refs.append((original, doi.lower()))
        return "⟦%d⟧" % (len(refs)-1)
    def bare(m):
        doi = m[1].rstrip(".,;:")
        while doi.endswith(")") and doi.count(")") > doi.count("("):
            doi = doi[:-1]
        tail = m[1][len(doi):]
        return mark(m[0][:-len(tail)] if tail else m[0], doi) + tail
    if "⟦" in line or "⟧" in line:
        raise ValueError("Reserved citation marker in report")
    masked = LINK.sub(lambda m: mark(m[0], m[2]), line)
    masked = BARE.sub(bare, masked)
    for part in re.split(r"(?<=[.!?])\s+", masked.strip()):
        ids = [int(x) for x in MARKER.findall(part)]
        cited = {refs[i][1] for i in ids}
        if target in cited:
            quote = MARKER.sub(lambda m: refs[int(m[1])][0], part)
            yield quote, MARKER.sub("", part), len(cited) > 1

def prose_lines(text):
    """Join soft-wrapped prose and retain its first physical line."""
    fragment = []
    start = 0
    fence = ""
    for number, line in enumerate(text.splitlines(), 1):
        stripped = line.strip()
        fm = re.match(r"(`{3,}|~{3,})", stripped)
        if fence:
            if stripped.startswith(fence) and not stripped[len(fence):].strip():
                fence = ""
            continue
        boundary = not stripped or fm or re.match(r"^(?:#{1,6}\s|[-*+]\s|\d+\.\s)", stripped)
        if boundary and fragment:
            yield start, " ".join(fragment)
            fragment = []
        if fm:
            fence = fm[1]
            continue
        if not stripped:
            continue
        if not fragment:
            start = number
        fragment.append(stripped)
        if stripped.endswith((".", "?", "!")) or stripped.startswith("#"):
            yield start, " ".join(fragment)
            fragment = []
    if fragment:
        yield start, " ".join(fragment)

def scan(root, target):
    if not root.is_dir():
        raise ValueError("A reports directory is required")
    count = total = 0
    for base, dirs, names in os.walk(root, followlinks=False, onerror=lambda err: (_ for _ in ()).throw(err)):
        dirs[:] = sorted(d for d in dirs if not d.startswith(".") and not (Path(base)/d).is_symlink())
        for name in sorted(names):
            path = Path(base)/name
            if name.startswith(".") or path.suffix.lower() != ".md" or path.is_symlink() or not path.is_file():
                continue
            if not path.resolve().is_relative_to(root.resolve()):
                raise ValueError("Report path escapes the workspace")
            count += 1
            with path.open("rb") as report:
                raw = report.read(256_001)
            total += len(raw)
            if count > 200 or len(raw) > 256_000 or total > 4_000_000:
                raise ValueError("Report budget exceeded")
            for n, line in prose_lines(raw.decode("utf-8-sig")):
                for quote, prose, mixed in sentences(line, target):
                    yield path.relative_to(root).as_posix(), n, quote, prose, mixed
