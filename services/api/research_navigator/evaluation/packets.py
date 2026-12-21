"""M33. Two offline, shuffled packets. Only a local coordinator may join the keys."""

import json
import secrets
from collections import defaultdict
from pathlib import Path
from statistics import mean

from ..models.gateway import digest
from ..workflow.graph import check
from . import paired


def packets(result):
    packets = []
    maps = []
    for _ in range(2):
        keys = {}
        items = []
        for row in result["rows"]:
            if row["status"] != "complete":
                continue
            key = secrets.token_hex(12)
            case = result["cases"][row["case"]]
            keys[key] = {
                "arm": row["arm"],
                "task": row["task"],
                "case": row["case"],
                "repeat": row["repeat"],
                "hash": row["hash"],
            }
            items.append({"key": key, "case": case, "answer": row["answer"]})
        secrets.SystemRandom().shuffle(items)
        packets.append({"id": digest(items), "items": items, "rubric": result["rubric"]})
        maps.append({"id": digest(items), "keys": keys})
    return packets, {
        "trial": result["id"],
        "planned": result["planned"],
        "mapping": maps,
        "rubric": result["rubric"],
    }


def score(mapping, reviews):
    check(
        len(reviews) == 2
        and all(isinstance(r.get("reviewer"), str) and r["reviewer"].strip() for r in reviews)
        and len({r["reviewer"].strip().casefold() for r in reviews}) == 2,
        "Two distinct reviewers required",
    )
    rubric = mapping["rubric"]
    records = defaultdict(list)
    for index, (batch, reply) in enumerate(zip(mapping["mapping"], reviews, strict=True)):
        check(
            reply["id"] == batch["id"] and reply["items"].keys() == batch["keys"].keys(),
            "Incomplete or wrong packet",
        )
        for key, item in reply["items"].items():
            ref = batch["keys"][key]
            dims = (
                rubric["dimensions"]
                if ref["task"] == "discovery"
                else dict.fromkeys(rubric["verification"], 1)
            )
            marks = item["marks"]
            check(
                marks.keys() == dims.keys()
                and all(type(n) is int and 0 <= n <= 2 for n in marks.values()),
                "Invalid scores",
            )
            check(isinstance(item["reason"], str) and item["reason"].strip(), "Evidence required")
            check(type(item.get("unsupported")) is bool, "Assess the focal claim")
            value = 50 * sum(w * marks[k] for k, w in dims.items()) / sum(dims.values())
            records[(ref["arm"], ref["case"], ref["repeat"])].append(
                {**item, "score": value, "reviewer": index + 1}
            )
    open_items = []
    summary = {}
    for k, pair in records.items():
        if any(pair[0][f] != pair[1][f] for f in ("marks", "unsupported")):
            open_items.append({"slot": k, "ratings": pair})
    for arm in sorted({k[0] for k in records}):
        for task in ("discovery", "verification"):
            selected = [
                v
                for (a, i, _), v in records.items()
                if a == arm
                and next(
                    ref["task"]
                    for ref in mapping["mapping"][0]["keys"].values()
                    if ref["case"] == i
                )
                == task
            ]
            if selected:
                summary[arm + " " + task] = {
                    "assessed": len(selected),
                    "provisional_mean": mean(x["score"] for pair in selected for x in pair),
                    "unsupported_votes": sum(x["unsupported"] for pair in selected for x in pair),
                    "votes": 2 * len(selected),
                }
    return {
        "trial": mapping["trial"],
        "planned": mapping["planned"],
        "assessed": len(records),
        "summary": summary,
        "disagreements": open_items,
        "releasable": False,
    }


def generate(folder):
    result = paired.report(*paired.read(folder))
    check(not result["incomplete"], "Wait for all pairs")
    copies, coordinator = packets(result)
    template = Path(__file__).with_name("packet.html").read_text()
    with (folder / "coordinator.json").open("x") as f:
        json.dump(coordinator, f)
    for i, packet in enumerate(copies, 1):
        with (folder / f"reviewer-{i}.html").open("x") as f:
            f.write(template.replace("__DATA__", json.dumps(packet).replace("<", r"\u003c")))


if __name__ == "__main__":
    import sys

    root = Path(sys.argv[1])
    if len(sys.argv) == 2:
        generate(root)
    else:
        results = score(
            json.loads((root / "coordinator.json").read_text()),
            [json.loads(Path(p).read_text()) for p in sys.argv[2:]],
        )
        with (root / "independent.json").open("x") as f:
            json.dump(results, f, indent=2)
