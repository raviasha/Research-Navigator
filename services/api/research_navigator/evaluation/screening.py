"""M45: compare isolated mini grades without using the final Astra judgments."""

from statistics import mean

from ..models.gateway import digest
from ..workflow.graph import check
from . import hypotheses as h

LOCKED = {"statement", "quote1", "quote2", "conclusion"}
FREEZE = " Keep the question, literature conclusion and verbatim evidence fixed. Refine only the proposed research. Separate the untested prediction from prior findings."


def editable(fields):
    return [k for k in fields if k not in LOCKED]


def choose(scores, eligible):
    if not eligible:
        return None, "withheld"
    fallback = 0 if 0 in eligible else None

    def dominates(i, j):
        return all(scores[i][d] >= scores[j][d] for d in h.W) and any(
            scores[i][d] > scores[j][d] for d in h.W
        )

    # Even when blocked, the old draft is the reference for the required gain.
    candidates = sorted(set(eligible) | {0})
    for i in candidates:
        if all(dominates(i, j) for j in candidates if j != i):
            if i == 0:
                return fallback, "unchanged" if fallback == 0 else "withheld"
            return i, "improved"
    frontier = [i for i in candidates if not any(dominates(j, i) for j in candidates)]
    return fallback, "tie" if all(
        scores[i] == scores[frontier[0]] for i in frontier
    ) else "tradeoff"


def screen(case, prompt, calibrate=None):
    cache = {}

    def compare(items, ask):
        eligible = [i for i, item in enumerate(items) if not item["blocks"]]
        for i, item in enumerate(items):
            if i != 0 and i not in eligible:
                continue
            v = item["proposal"]
            key = digest(v)
            if key not in cache:
                payload = {
                    "statement": case["statement"],
                    "sources": case["sources"],
                    "proposal": v,
                }
                ratings = []
                for _ in range(2):
                    result = ask("m46_assess" if calibrate else "m45_assess", prompt, payload)
                    if calibrate:
                        result = calibrate(result, v)
                    check(h.valid(result["reason"]), "Missing independent reason")
                    points = h.score({k: result[k] for k in h.W})
                    ratings.append({**result, "score": points})
                cache[key] = {
                    "ratings": ratings,
                    "total": mean(a["score"] for a in ratings),
                    "dimensions": {k: mean(a[k] for a in ratings) for k in h.W},
                }
            item["screen"] = cache[key]
        scores = [x.get("screen", {}).get("dimensions") for x in items]
        for item in items:
            if "screen" in item:
                item["delta"] = {k: item["screen"]["dimensions"][k] - scores[0][k] for k in h.W}
        return choose(scores, eligible)

    return compare
