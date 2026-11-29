"""Evaluate new, author-written sentences distinct from training data."""
import csv
from collections import Counter
from pathlib import Path
from model import RoleModel

def evaluate():
    model = RoleModel()
    counts = Counter()
    danger = correct = total = 0
    with (Path(__file__).parent/"tests/role-evaluation.tsv").open(encoding="utf-8") as stream:
        for row in csv.DictReader(stream, delimiter="\t"):
            intended = row["expected"]
            actual = model.classify(row["text"])[0]
            counts[(intended, actual)] += 1
            total += 1
            correct += actual == intended
            danger += actual == "historical" and intended != "historical"
    print(f"Exact role: {correct}/{total}. Missed evidence or ambiguous by historical suppression: {danger}/{total}.")
    for (expected, predicted), n in sorted(counts.items()):
        print(f"{expected:12} -> {predicted:12} {n}")
if __name__ == "__main__":
    evaluate()
