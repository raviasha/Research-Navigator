"""Offline, self-contained measured operations. No generated instructions or downloaded demos executed."""

import ast
import collections
import hashlib
import json
import math
import os
import statistics
import sys
from pathlib import Path

from measure import corr, label, metrics

R = Path.cwd()
sys.path.insert(0, str(R))
os.chdir("assets")
import legacy

os.chdir(R)
sys.path.insert(0, str(R / "upstream"))
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer

now = SentimentIntensityAnalyzer()
engines = {
    "archive": lambda s: legacy.sentiment(s)["compound"],
    "current": lambda s: now.polarity_scores(s)["compound"],
}
data = [l.split("\t") for l in Path("assets/tweets_GroundTruth.txt").read_text().splitlines()]
assert len(data) == len({i for i, _, _ in data}) == 4200
human = [float(y) for _, y, _ in data]
cache = {}


def run(engine):
    if engine not in cache:
        cache[engine] = [engines[engine](s) for _, _, s in data]
    return cache[engine]


def classify(x, cut=0.05):
    return [label(v, cut) for v in x]


gold = classify([v / 4 for v in human])


def baseline(name):
    x = run(name)
    return dict(
        version=name,
        pearson=corr(x, human),
        **metrics(gold, classify(x)),
        predictions_sha=hashlib.sha256(json.dumps(x).encode()).hexdigest(),
    )


def audit():
    rows = {
        i: (float(m), ast.literal_eval(v))
        for i, m, sd, v in (
            l.split("\t")
            for l in Path("assets/tweets_anonDataRatings.txt").read_text().splitlines()
        )
    }
    assert len(rows) == 4200
    diff = [i for i, y, _ in data if abs(float(y) - rows[i][0]) > 1e-6]
    return {
        "n": len(data),
        "unique_text": len({s for _, _, s in data}),
        "matched_ids": len(rows),
        "different_mean_by_same_id_tol_1e6": len(diff),
        "ratings_per_id": dict(collections.Counter(len(v) for m, v in rows.values())),
        "raw_mean_mismatches": sum(abs(statistics.mean(v) - m) > 1e-6 for m, v in rows.values()),
        "policy": "Use embedded tweet means. Do not substitute the separate ratings file.",
    }


def thresholds():
    x = run("archive")
    out = []
    for method, y in [
        ("divide_by_four", [v / 4 for v in human]),
        ("bounded_like_compound", [v / math.sqrt(v * v + 15) for v in human]),
        ("unscaled", human),
    ]:
        for a, b in [(0.05, 0.05), (0.025, 0.05), (0.1, 0.05), (0.05, 0.1), (0.05, 0.2)]:
            m = metrics(classify(y, a), classify(x, b))
            out.append([method, a, b, m["macro"], m["micro"], m["weighted"]])
    strict = lambda t: [1 if v > 0.05 else -1 if v < -0.05 else 0 for v in t]
    return {
        "columns": "gold scale, gold cut, prediction cut, macro, micro, weighted",
        "values": out,
        "strict_boundaries_primary": metrics(strict([v / 4 for v in human]), strict(x)),
    }


def boot():
    import numpy as np

    rng = np.random.default_rng(31027)
    x = np.array(run("archive"))
    y = np.array(human)
    ids = 3 * (np.array(gold) + 1) + np.array(classify(x)) + 1
    rs = []
    fs = []
    for _ in range(2000):
        idx = rng.integers(len(x), size=len(x))
        rs.append(float(np.corrcoef(x[idx], y[idx])[0, 1]))
        cm = np.bincount(ids[idx], minlength=9).reshape(3, 3)
        fs.append(float(np.mean(2 * cm.diagonal() / (cm.sum(0) + cm.sum(1)))))
    return {
        "paired_rows": 4200,
        "repeats": 2000,
        "seed": 31027,
        "percentile_95_pearson": np.round(np.percentile(rs, [2.5, 97.5]), 6).tolist(),
        "percentile_95_macro": np.round(np.percentile(fs, [2.5, 97.5]), 6).tolist(),
        "scope": "Rows sampled as independent, not new annotations or population inference.",
    }


words = [
    "good",
    "great",
    "amazing",
    "lovely",
    "wonderful",
    "fantastic",
    "excellent",
    "impressive",
    "perfect",
    "brilliant",
    "beautiful",
    "enjoyable",
    "nice",
    "pleasant",
    "superb",
    "delightful",
    "awesome",
    "exceptional",
    "outstanding",
    "terrific",
]
assert len(words) == 20
templates = {
    "distance": [
        "It is {}.",
        "It is not {}.",
        "It is not very {}.",
        "It is not at all {}.",
        "It is not in any way {}.",
        "It is not by any means {}.",
    ],
    "whitespace": ["It is {}.", "It   is   {}."],
    "typography": ["It isn't {}.", "It isn’t {}."],
    "exclamation": ["It is {}.", "It is {}!", "It is {}!!!", "It is {}!!!!"],
    "case": ["It is {}.", "It is {}.".replace("{}", "{UP}")],
    "contrast": ["It is bad but {}.", "It is {} but bad."],
}


def phrases(key):
    ts = templates[key]
    results = {}
    for version, fn in engines.items():
        matrix = [[fn(t.replace("{UP}", w.upper()).format(w)) for t in ts] for w in words]
        results[version] = {
            "counts_neg_neu_pos": [
                [classify(col).count(i) for i in (-1, 0, 1)] for col in zip(*matrix)
            ],
            "changed_vs_first": [sum(row[j] != row[0] for row in matrix) for j in range(len(ts))],
            "positive_to_negative": [
                sum(row[0] >= 0.05 and row[j] <= -0.05 for row in matrix) for j in range(len(ts))
            ],
            "increased_vs_first": [sum(row[j] > row[0] for row in matrix) for j in range(len(ts))],
            "examples": dict(zip(words[:2], matrix[:2])),
            "matrix": matrix,
        }
    return {"words": words, "templates": ts, "results": results}


def paired(rows):
    return [
        {
            "sentences": p,
            "archive": [engines["archive"](s) for s in p],
            "current": [engines["current"](s) for s in p],
        }
        for p in rows
    ]


def lab(req):
    out = {}
    for op in req["operations"]:
        if op in engines:
            v = baseline(op)
        elif op == "bootstrap":
            v = boot()
        elif op == "integrity":
            v = audit()
        elif op == "thresholds":
            v = thresholds()
        elif op in templates:
            v = phrases(op)
        elif op == "paper_example":
            v = paired(
                [
                    ["The food here is great.", "The food here isn't really all that great."],
                    ["The food here is great.", "The food here isn’t really all that great."],
                ]
            )
        else:
            raise ValueError("Unknown test")
        out[op] = v
    if req.get("pairs"):
        out["pairs"] = paired(req["pairs"])
    return out
