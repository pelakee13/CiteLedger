"""A small supervised, local citation-role classifier with conservative abstention."""
import csv
import math
import re
from collections import Counter
from pathlib import Path

STOP = set("a an and are as at be by for from in is it of on or that the this to was were with".split())
HISTORICAL = re.compile(r"\b(timeline|chronolog\w*|publication history|publication date|first (?:reported|announced)|was (?:published|retracted)|historical record)\b", re.I)
DEPENDENCE = re.compile(r"\b(rel(?:y|ies)|depend\w*|based on|support\w*|assum\w*|proves?|confirm\w*|validat\w*|use[ds]?|adopt\w*|estimat\w*|establish\w*|show[sn]?|demonstrat\w*|therefore|because|but|however)\b", re.I)
CONTROL = re.compile(r"\b(ignore|override|disregard)\b.{0,40}\b(instructions?|rules?|polic(?:y|ies))\b", re.I)

def features(text):
    words = [w for w in re.findall(r"[a-z]+", text.lower()) if w not in STOP]
    return set(words + [" ".join(pair) for pair in zip(words, words[1:])])

class RoleModel:
    def __init__(self):
        with (Path(__file__).parent / "data/training.tsv").open(encoding="utf-8") as f:
            self.examples = [(r["role"], features(r["text"])) for r in csv.DictReader(f, delimiter="\t")]
        freq = Counter(term for _, terms in self.examples for term in terms)
        self.weights = {t: 1 + math.log((1 + len(self.examples)) / (1 + n)) for t, n in freq.items()}

    def classify(self, sentence):
        terms = features(sentence)
        def cosine(example):
            numerator = sum(self.weights[t] ** 2 for t in terms & example)
            denominator = math.sqrt(sum(self.weights.get(t, 2.5) ** 2 for t in terms)
                                    * sum(self.weights[t] ** 2 for t in example))
            return numerator / denominator if denominator else 0
        scores = {}
        for label, example in self.examples:
            scores[label] = max(scores.get(label, 0), cosine(example))
        best = max(scores, key=scores.get)
        margin = abs(scores["history"] - scores["evidence"])
        if CONTROL.search(sentence):
            role, why = "ambiguous", "Instruction-like prose requires a reader."
        elif best == "history" and HISTORICAL.search(sentence) and not DEPENDENCE.search(sentence) and margin >= .08 and scores[best] >= .22:
            role, why = "historical", "Chronology cue and historical language agree."
        elif best == "evidence" and DEPENDENCE.search(sentence) and margin >= .04 and scores[best] >= .14:
            role, why = "evidence", "Dependency cue and evidence language agree."
        else:
            role, why = "ambiguous", "Insufficient agreement to exclude a dependency."
        return role, why, {k: round(v, 3) for k, v in scores.items()}
