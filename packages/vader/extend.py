"""Isolated entry point. The server stages only verified files."""

import hashlib
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tarfile

import numpy as np
from lab import classify, corr, data, engines, lab, metrics, paired, templates

targets = {
    "tweets": [0.881, 0.99, 0.94, 0.96],
    "movieReviewSnippets": [0.451, 0.70, 0.55, 0.61],
    "amazonReviewSnippets": [0.565, 0.78, 0.55, 0.63],
    "nytEditorialSnippets": [0.492, 0.69, 0.49, 0.55],
}


def evaluate(y, x, div):
    a = np.asarray(y) / div
    p = np.array(x)
    z = np.select([a <= -0.05, a >= 0.05], [-1, 1], 0)
    q = np.select([p <= -0.05, p >= 0.05], [-1, 1], 0)
    cm = np.zeros((3, 3), int)
    np.add.at(cm, (z + 1, q + 1), 1)
    tp = cm.diagonal()
    counts = cm.sum(1)
    byclass = 2 * tp / (counts + cm.sum(0))
    weights = counts / len(z)
    wp = float(weights @ (tp / np.maximum(cm.sum(0), 1)))
    rec = float(tp.sum() / len(q))
    wf = float(weights @ byclass)
    m = metrics(z.tolist(), q.tolist())
    assert m["matrix"] == cm.tolist() and m["weighted"] == round(wf, 6)
    assert m["macro"] == round(float(np.mean(byclass)), 6) and m["micro"] == round(rec, 6)
    return dict(weighted_precision=round(wp, 6), weighted_recall=round(rec, 6), **m)


out = {}
with tarfile.open("upstream/additional_resources/hutto_ICWSM_2014.tar.gz") as t:
    for name, target in targets.items():
        raw = t.extractfile("hutto_ICWSM_2014/" + name + "_GroundTruth.txt").read()
        rows = [line.split("\t") for line in raw.decode().splitlines()]
        a = [float(row[1]) for row in rows]
        b = [engines["archive"](row[2]) for row in rows]
        r = corr(a, b)
        assert abs(np.corrcoef(a, b)[0, 1] - r) < 1e-6
        un = evaluate(a, b, 1)
        norm = evaluate(a, b, 4)
        observed = [r, un["weighted_precision"], un["weighted_recall"], un["weighted"]]
        out[name] = {
            "published": target,
            "hash": hashlib.sha256(raw).hexdigest(),
            "observed": observed,
            "unscaled": un,
            "divided": norm,
            "matches": [round(v, 3 if i == 0 else 2) == target[i] for i, v in enumerate(observed)],
        }
# Paired counterfactual substitutions on released human-rated text. No filtering on original predictions.
out["interventions"] = {}
for key, pattern in [
    ("all_contractions", r"(?i)\b[a-z]+'[a-z]+\b"),
    ("negated_contractions", r"(?i)\b[a-z]+n't\b"),
]:
    rows = [(float(v), s) for _, v, s in data if re.search(pattern, s)]
    changes = {}
    for name, fn in engines.items():
        orig = [fn(s) for v, s in rows]
        alt = [fn(re.sub(pattern, lambda m: m.group().replace("'", "’"), s)) for v, s in rows]
        ctrl = [fn(s.replace(" ", "  ")) for v, s in rows]
        y = classify([v / 4 for v, s in rows])
        p, q = map(classify, [orig, alt])
        changes[name] = {
            "n": len(rows),
            "score_change": sum(u != v for u, v in zip(orig, alt)),
            "class_change": sum(u != v for u, v in zip(p, q)),
            "opposite": sum(u * v == -1 for u, v in zip(p, q)),
            "space_change": sum(u != v for u, v in zip(orig, ctrl)),
            "lost": sum(u == g and v != g for u, v, g in zip(p, q, y)),
            "gained": sum(u != g and v == g for u, v, g in zip(p, q, y)),
            "original": metrics(y, p),
            "curly": metrics(y, q),
        }
    out["interventions"][key] = changes
primary = lab(
    {
        "operations": [
            "archive",
            "current",
            "thresholds",
            "integrity",
            "bootstrap",
            *templates,
            "paper_example",
        ]
    }
)
stress = out.pop("interventions")["negated_contractions"]
# Fixed follow-up from Astra's second round, outside the original coverage score.
pair = paired(
    [
        [
            "The screen is good but the battery is good.",
            "The screen is good but the battery is not good.",
        ]
    ]
)[0]
print(
    json.dumps(
        {
            "primary": primary,
            "table": out,
            "stress": stress,
            "astra_pair": pair,
            "integrity": primary["integrity"]["different_mean_by_same_id_tol_1e6"],
        },
        allow_nan=False,
    )
)
