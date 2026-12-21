"""Offline evidence verification for M34. Never invoke a model on replay."""

import json
import sqlite3
from pathlib import Path
from statistics import mean

from ..models.gateway import digest
from ..workflow.graph import check
from . import hypotheses as h
from . import packets
from .hypothesis_trial import CORPUS, FRESH, MODEL, corpus, protocol, question, record


def verify(source, folder, ledger):
    def read(name):
        return json.loads((folder / name).read_text())

    pin = read("design.json")
    d = pin["design"]
    m35 = d.get("milestone") == "M35"
    m36 = d.get("milestone") == "M36"
    topics = corpus(source, m36)
    prompts, rules = protocol(m35, m36)
    check(
        pin["hash"] == digest(d)
        and d["model"] == MODEL
        and d["weights"] == h.W
        and d["corpus"] == (FRESH if m36 else CORPUS)
        and d["prompts"] == prompts
        and d["rules"] == rules
        and d["planned"] == len(topics)
        and d["ratings"] == 2
        and d["policy"]["hash"] == digest({k: v for k, v in d["policy"].items() if k != "hash"}),
        "Invalid protocol",
    )
    calls = {}
    rows = []
    with sqlite3.connect(ledger.resolve().as_uri() + "?mode=ro", uri=True) as db:

        def replay(i, case):
            costs = []

            def ask(task, prompt, payload):
                raw = read(f"{i}-{len(costs):02}.json")
                (r,) = raw["receipts"]
                check(
                    r["id"] not in calls
                    and r["live"]
                    and r["status"] == "complete"
                    and r["model"] == MODEL
                    and r["task"] == task
                    and r["route"] == "mini"
                    and r["private"] is False
                    and raw["prompt"] == prompt
                    and digest(prompt) == r["prompt_hash"]
                    and raw["payload"] == payload
                    and digest(payload) == r["input_hash"]
                    and digest(raw["answer"]) == r["output_hash"],
                    "Invalid receipt",
                )
                check(
                    db.execute(
                        "select amount,settled from charges where id=?", (r["id"],)
                    ).fetchone()
                    == (r["cost"], 1),
                    "Unsettled or mismatched charge",
                )
                calls[r["id"]] = r
                costs.append(r["cost"])
                return raw["answer"]

            row = h.experiment(
                case, ask, i, m35=m35, m36=m36, legacy=m36 and "loss_policy" not in d
            )
            unique = {digest(a): a for a in row["arms"].values() if a}
            row["ratings"] = {k: h.assess(case, unique[k], ask) for k in sorted(unique)}
            row.update(index=i, calls=len(costs), cost=sum(costs))
            check(row == read(f"topic-{i}.json"), "Unmatched proposal or rating")
            return row

        rows = [replay(i, question(t)) for i, t in enumerate(topics)]
    cost = sum(r["cost"] for r in calls.values())
    after = read("after.json")
    check(
        len(calls) == len(list(folder.glob("[0-9]*-*.json")))
        and cost <= 0.60
        and abs(after["settled"] - d["before"]["settled"] - cost) < 1e-8,
        "Ledger mismatch",
    )
    return rows, dict(
        h.summary(rows, m35=m35, m36=m36),
        cost=cost,
        calls=len(calls),
        grades=sum(c["task"] == "m34_grade" for c in calls.values()),
        model=MODEL,
        pin=pin["hash"],
        weights=h.W,
        topics=[
            {
                "question": t["question"],
                "urls": [x["url"] for x in t["papers"]],
                "flags": list(row["flags"]),
                "final": list(row["final"] or {}),
                "scores": {
                    a: mean(x["score"] for x in row["ratings"][digest(row["arms"][a])])
                    if row["arms"][a]
                    else 0
                    for a in "ABC"
                },
            }
            for row, t in zip(rows, topics, strict=True)
        ],
    )


def blind(topics, rows, folder, pin, *, arms="ABC", cases=None):
    entries = []
    for i, row in enumerate(rows):
        for arm in arms:
            a = row["arms"][arm]
            if a:
                entries.append(
                    {
                        "case": i,
                        "task": "discovery",
                        "repeat": 0,
                        "arm": arm,
                        "answer": a,
                        "hash": digest(a),
                        "status": "complete",
                    }
                )
    result = {
        "id": pin,
        "planned": len(arms) * len(rows),
        "cases": cases or [dict(question(t), task="discovery") for t in topics],
        "rows": entries,
        "rubric": h.RUBRIC,
    }
    copies, mapping = packets.packets(result)
    folder.mkdir(exist_ok=False)
    record(folder / "coordinator.json", mapping)
    template = (
        Path(__file__)
        .with_name("packet.html")
        .read_text()
        .replace(
            "These are synthetic studies.",
            "These are published abstracts. Assess the conclusion separately from the assumption under test.",
        )
        .replace(
            "Does the evidence justify this conclusion?", "How strong is the refined hypothesis?"
        )
    )
    for i, copy in enumerate(copies, 1):
        (folder / f"reviewer-{i}.html").write_text(
            template.replace("__DATA__", json.dumps(copy).replace("<", r"\u003c"))
        )


if __name__ == "__main__":
    import sys

    source, folder, ledger, dest = map(Path, sys.argv[1:])
    rows, summary = verify(source, folder, ledger)
    blind(corpus(source, "criticism_review" in rows[0]), rows, dest, summary["pin"])
    record(dest / "summary.json", summary)
