"""Opt-in CLI for a matched public-only simulation. Run in its own process."""

import argparse
import json
import os
import secrets
import sqlite3
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Event

from ..models import gateway as g
from ..workflow.graph import check
from . import adaptive_trial as ad
from . import funding
from . import hypotheses as h
from . import hypothesis_trial as t
from . import researcher as r

ASTRA = "gpt-6.3-astra"


def design():
    t.protocol(True, True)
    return {
        "public": t.FRESH,
        "models": [t.MODEL, ASTRA],
        "stages": r.STAGES,
        "prompts": [h.WRITE, r.ASK, r.ANSWER, r.PATCH, r.CLOSE, h.JUDGE],
        "weights": h.W,
        "primary": "C minus B. Ten paired topics. 2000 topic bootstrap samples. Exploratory.",
        "arms": ["A mini single shared draft", "B mini review", "C Astra review", "D Astra single"],
        "grading": "Two fresh blind mini ratings per distinct proposal per topic. Invalid fields zero. Missing calls block reporting.",
        "human_approval": False,
    }


def load(path):
    return json.loads(path.read_text())


def trial(
    source,
    folder,
    home,
    workers=4,
    replay=False,
    *,
    actions=False,
    pool=None,
    two_way=False,
    repairing=False,
    competing=False,
    classified=False,
    individual=False,
    guided=False,
):
    if guided:
        individual = True
    if individual:
        classified = True
    if classified:
        competing = True
    if competing:
        repairing = True
    check(not repairing or two_way, "M41 requires two arms")
    topics = t.corpus(source, True)
    check((home / "cost.sqlite3").is_file(), "Existing ledger required")
    plan = design()
    packet = ad.frozen(pool, home) if pool else None
    if packet:
        actions = True
    allocation = 3.90 if packet else 5.34 if actions else 6
    if actions:
        from ..workflow import objections as o

        plan.update(
            milestone="M38",
            review_prompts=[o.PLAN, o.PATCH, o.VERIFY],
            rules=["RA-033", "RA-034", "RA-035", "RA-036"],
        )
    if packet:
        plan.update(
            milestone="M39",
            evidence=g.digest(packet),
            evaluator=ad.EVALUATOR,
            supplement=r.SUPPLEMENT,
            grading="Two separate blind GPT-4.1 calls per unique proposal per topic, M34 weights and dimensions. Invalid fields zero. Missing calls block reporting.",
            rules=[*plan["rules"], "RA-037", "RA-038", "RA-039"],
        )
    meta = folder / "design.json"
    ceiling = 43
    if two_way:
        check(packet, "M40 requires the approved public evidence")
        plan = funding.design(
            g.digest(packet), repairing, competing, classified, individual, guided
        )
        plan["public"] = t.FRESH
        if meta.exists():
            order = load(meta)["plan"]["reversed_topics"]
        else:
            order = sorted(secrets.SystemRandom().sample(range(10), 5))
        check(
            len(set(order)) == len(order) == 5 and set(order) <= set(range(10)),
            "Invalid randomization",
        )
        plan["reversed_topics"] = order
        allocation = 5 if classified else 4.50 if competing else 4.80 if repairing else 6
        ceiling = (
            62 if guided else 60 if individual else 57 if classified else 53 if competing else 49
        )
    if not replay:
        check(
            os.getenv("RN_OFFLINE") == "0"
            and os.getenv("RN_ENABLE_OPENAI") == "1"
            and g.access.key(),
            "Hosted calls disabled",
        )
        gw = g.Gateway(home)
        check(
            meta.exists()
            or gw.summary()["remaining"]
            >= (
                5
                if classified
                else 4.50
                if competing
                else 4.80
                if repairing
                else 3
                if actions and not two_way
                else 6
            ),
            "Insufficient approved budget",
        )
        if packet and not two_way:
            check(
                g.SNAPSHOTS["specialist"] == ad.EVALUATOR and g.MODELS["specialist"] == "gpt-4.1",
                "Wrong evaluator",
            )
        g.MODELS.update(mini="gpt-4o-mini", frontier=ASTRA)
        g.SNAPSHOTS.update(mini=t.MODEL, frontier=ASTRA)
        g.RATES.update(mini=(0.15, 0.60), frontier=(10, 40))
        if not meta.exists():
            folder.mkdir(parents=True, exist_ok=False)
            t.record(
                meta,
                {
                    "plan": plan,
                    "before": gw.summary(),
                    "cap": min(gw.limit, gw.total() + allocation, ceiling),
                },
            )
        gw.limit = min(
            gw.limit,
            load(meta)["cap"],
            sum(load(meta)["before"][k] for k in ("settled", "reserved")) + allocation,
            ceiling,
        )
    check(load(meta)["plan"] == plan, "Design changed")

    stopped = Event()

    def process(i):
        receipts = []

        def ask(route, task, prompt, data):
            if two_way:
                funding.validate_role(
                    route, task, repairing, competing, classified, individual, guided
                )
            elif packet:
                ad.validate_role(route, task)
            path = folder / f"{i}-{len(receipts):02}.json"
            request = {"route": route, "task": task, "prompt": prompt, "data": data}
            if not path.exists() and not replay:
                check(not stopped.is_set(), "A previous call stopped the batch")
                rec = []
                try:
                    answer = gw.ask(route, task, prompt, data, False, rec)
                except ValueError:
                    if two_way:
                        stopped.set()
                    t.record(
                        folder / f"failure-{rec[0]['id']}.json",
                        {"request": request, "receipt": rec[0]},
                    )
                    raise
                t.record(path, {"request": request, "receipt": rec[0], "answer": answer})
            item = load(path)
            a = item["receipt"]
            check(
                item["request"] == request
                and a["route"] == route
                and a["task"] == task
                and a["live"]
                and a["status"] == "complete"
                and a["model"].split("/")[-1]
                in (
                    [ASTRA]
                    if route == "frontier"
                    else [ad.EVALUATOR, "gpt-4.1"]
                    if route == "specialist"
                    else [t.MODEL, "gpt-4o-mini"]
                )
                and a["input_hash"] == g.digest(data)
                and a["prompt_hash"] == g.digest(prompt)
                and a["output_hash"] == g.digest(item["answer"]),
                "Receipt mismatch",
            )
            receipts.append(a)
            return item["answer"]

        case = ad.augmented(topics[i], packet[i]) if packet else t.question(topics[i])
        row = (
            funding.run(case, ask, i in order, repairing, competing, classified, individual, guided)
            if two_way
            else r.run(case, ask, actions=actions, independent=bool(packet))
        )
        path = folder / f"topic-{i}.json"
        if not replay and not path.exists():
            t.record(path, row)
        check(load(path) == row, "Topic changed")
        print("Verified", i, len(receipts), flush=True)
        return row, receipts

    with ThreadPoolExecutor(max_workers=workers) as executor:
        outcomes = list(executor.map(process, range(10)))
    calls = [a for _, items in outcomes for a in items]
    with sqlite3.connect(home / "cost.sqlite3") as db:
        paid = dict(db.execute("SELECT id,amount FROM charges WHERE settled=1"))
    check(
        len({a["id"] for a in calls}) == len(calls)
        and all(a["id"] in paid and paid[a["id"]] == a["cost"] for a in calls),
        "Invalid charges",
    )
    report = (funding.summary if two_way else r.summary)([row for row, _ in outcomes])
    report.update(calls=len(calls), usd=sum(a["cost"] for a in calls), releasable=False)
    out = folder / "summary.json"
    if not replay and not out.exists():
        t.record(out, report)
    check(load(out) == report, "Summary changed")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("source", "folder", "home"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--live", action="store_true")
    parser.add_argument("--workers", type=int, default=4, choices=range(1, 7))
    parser.add_argument("--m38", action="store_true")
    parser.add_argument("--pool", type=Path)
    parser.add_argument("--m40", action="store_true")
    parser.add_argument("--m41", action="store_true")
    parser.add_argument("--m43", action="store_true")
    parser.add_argument("--m44", action="store_true")
    parser.add_argument("--m45", action="store_true")
    parser.add_argument("--m46", action="store_true")
    args = parser.parse_args()
    print(
        trial(
            args.source,
            args.folder,
            args.home,
            args.workers,
            not args.live,
            actions=args.m38,
            pool=args.pool,
            two_way=args.m40 or args.m41 or args.m43 or args.m44 or args.m45 or args.m46,
            guided=args.m46,
            individual=args.m45,
            classified=args.m44,
            competing=args.m43,
            repairing=args.m41,
        )
    )
