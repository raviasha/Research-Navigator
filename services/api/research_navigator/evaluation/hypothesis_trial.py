"""M34 opt-in CLI. Only the frozen public corpus, using the existing ledger."""

import argparse
import hashlib
import json
import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from ..assurance.catalogue import snapshot
from ..models import gateway as g
from ..workflow.graph import check
from . import hypotheses as h

CORPUS = "f1d0529e74fc171f957b971a5cc6f986da79b349fcdd164b60afa48960e948fc"
MODEL = "gpt-4o-mini-2024-07-18"


def corpus(path):
    raw = path.read_bytes()
    check(hashlib.sha256(raw).hexdigest() == CORPUS, "Unexpected public corpus")
    return json.loads(raw)


def question(topic):
    return {
        "statement": topic["question"],
        "sources": {f"S{i}": paper["abstract"] for i, paper in enumerate(topic["papers"], 1)},
    }


def record(path, value):
    with path.open("x") as f:
        json.dump(value, f, ensure_ascii=False, allow_nan=False, indent=2)


def trial(source, folder, home):
    topics = corpus(source)
    check((home / "cost.sqlite3").is_file(), "Missing existing cost ledger")
    gw = g.Gateway(home)
    check(g.access.key() and os.getenv("RN_OFFLINE") != "1", "Hosted calls disabled")
    # This entry point runs in a dedicated process, never the project server.
    g.MODELS["mini"] = "gpt-4o-mini"
    g.SNAPSHOTS["mini"] = MODEL
    g.RATES["mini"] = (0.15, 0.60)
    before = gw.summary()
    gw.limit = min(gw.limit, gw.total() + 0.60, 37)
    folder.mkdir(parents=True, exist_ok=False)
    design = {
        "before": before,
        "cap": gw.limit,
        "corpus": CORPUS,
        "model": MODEL,
        "weights": h.W,
        "policy": snapshot(),
        "rules": h.RULES,
        "prompts": [h.PLAN, h.CLARIFY, h.WRITE, h.REVISE, h.JUDGE],
        "planned": len(topics),
        "ratings": 2,
        "primary": "C minus A, mean of two blinded ratings per distinct proposal. Missing generations score zero. Missing grades block reporting. Paired bootstrap over topics. No inference of superiority.",
        "ablation": "B has no draft feedback. Compare C with each safeguard removed, holding draft fixed. Reuse identical requests. Unrecovered invalid plan scores zero without clarification.",
    }
    record(folder / "design.json", {"design": design, "hash": g.digest(design)})

    def process(i):
        case = question(topics[i])
        calls = []

        def ask(task, prompt, payload):
            receipts = []
            answer = None
            try:
                answer = gw.ask("mini", task, prompt, payload, False, receipts)
                return answer
            finally:
                record(
                    folder / f"{i}-{len(calls):02}.json",
                    {"receipts": receipts, "answer": answer, "prompt": prompt, "payload": payload},
                )
                calls.extend(receipts)
                if not receipts or receipts[-1]["status"] != "complete":
                    raise RuntimeError("Hosted call failed or budget unavailable")

        row = h.experiment(case, ask, i)
        row["ratings"] = {}
        unique = {g.digest(a): a for a in row["arms"].values() if a}
        for key in sorted(unique):
            row["ratings"][key] = h.assess(case, unique[key], ask)
        row.update(index=i, calls=len(calls), cost=sum(c["cost"] for c in calls))
        record(folder / f"topic-{i}.json", row)
        print(i, len(calls), flush=True)

    process(0)
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(process, range(1, len(topics))))
    record(folder / "after.json", gw.summary())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("source", "folder", "home"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--approved-public-trial", action="store_true", required=True)
    args = parser.parse_args()
    trial(args.source, args.folder, args.home)
