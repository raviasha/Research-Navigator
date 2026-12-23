"""M51 · anonymous, counterbalanced review of frozen public proposals."""

import secrets
from copy import deepcopy
from statistics import mean

from ..workflow.graph import check
from .hypotheses import FIELDS, JUDGE, W, score


def packets(question, anchors, single, researcher):
    check(
        set(anchors) == {"S1", "S2"}
        and all(isinstance(x, str) for x in [*anchors.values(), question]),
        "Two public excerpts required",
    )
    for draft in (single, researcher):
        check(
            set(draft) == set(FIELDS) and all(isinstance(v, str) for v in draft.values()),
            "Invalid proposal fields",
        )
    order = secrets.randbelow(2)
    labels = ["single", "researcher"]
    pair = [{k: d[k] for k in FIELDS} for d in (single, researcher)]
    views = [
        deepcopy(
            {
                "question": question,
                **anchors,
                "judge": JUDGE,
                "weights": W,
                "A": pair[i],
                "B": pair[1 - i],
            }
        )
        for i in (order, 1 - order)
    ]
    return views, [labels[order], labels[1 - order]]


def aggregate(key, ratings):
    check(
        len(key) == 2 and set(key) == {"single", "researcher"} and len(ratings) == 2,
        "Two independent assessments required",
    )
    values = {name: [] for name in key}
    for i, row in enumerate(ratings):
        check(set(row) == {"A", "B"}, "Rate both proposals")
        values[key[i]].append(score(row["A"]))
        values[key[1 - i]].append(score(row["B"]))
    return {name: {"individual": scores, "mean": mean(scores)} for name, scores in values.items()}
