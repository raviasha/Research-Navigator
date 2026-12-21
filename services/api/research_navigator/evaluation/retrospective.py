"""M42 · score frozen public M41 drafts in isolated Astra contexts. CLI only."""

import argparse
import os
import random
import sqlite3
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from statistics import mean
from threading import Event

from ..models import gateway as g
from ..workflow.graph import check
from . import funding as f
from . import hypotheses as h
from . import researcher_trial as rt
from .paired import interval


def collect(row):
    a, n = (row["proposals"][k] for k in "AN")
    drafts = {g.digest(x): x for x in (a, n)}
    roles = {"original": g.digest(a), "retained": g.digest(n), "retries": 0, "versions": []}
    for stage in (row["initial"], row["follow"]):
        if stage:
            keys = []
            for attempt in stage["resolution"]["attempts"]:
                value = attempt["proposal"]
                key = g.digest(value)
                drafts[key] = value
                keys.append(key)
            roles["versions"].append(keys)
            roles["retries"] += int(len(keys) > 1 and keys[0] == keys[1])
    roles["rejected"] = [k for k in drafts if k not in (roles["original"], roles["retained"])]
    check(
        all(
            set(x) == set(h.FIELDS) and all(h.valid(v) for v in x.values()) for x in drafts.values()
        ),
        "Unexpected proposal",
    )
    return drafts, roles


def payload(case, draft):
    return {"statement": case["statement"], "sources": case["sources"], "proposal": draft}


def compare(rows, scores):
    check(len(rows) == 10 and all(r["rejected"] for r in rows), "Incomplete topics")
    topics = []
    for r in rows:
        check({r["original"], r["retained"], *r["rejected"]} <= scores.keys(), "Missing grade")
        dropped = [scores[k] for k in r["rejected"]]
        topics.append(
            {
                "original": scores[r["original"]],
                "retained": scores[r["retained"]],
                "rejected": mean(dropped),
                "alternatives": dropped,
                "repeat": r["retries"],
            }
        )
    diffs = [t["rejected"] - t["retained"] for t in topics]
    return {
        "topics": topics,
        "means": {k: mean(t[k] for t in topics) for k in ("original", "rejected", "retained")},
        "paired": interval(diffs),
        "higher": sum(d > 0 for d in diffs),
        "lower": sum(d < 0 for d in diffs),
        "ties": diffs.count(0),
        "releasable": False,
    }


def run(source, pool, prior, folder, home, live=False):
    rt.trial(source, prior, home, replay=True, two_way=True, repairing=True, pool=pool)
    packet = rt.ad.frozen(pool, home)
    topics = rt.t.corpus(source, True)
    rows = []
    requests = {}
    for i, t in enumerate(topics):
        case = rt.ad.augmented(t, packet[i])
        drafts, roles = collect(rt.load(prior / f"topic-{i}.json"))
        rows.append(roles)
        requests.update({k: payload(case, v) for k, v in drafts.items()})
    check(len(requests) == 30 and all(len(r["rejected"]) for r in rows), "Unexpected M41 cohort")
    jobs = [(k, j) for k in sorted(requests) for j in range(2)]
    random.Random(42173).shuffle(jobs)
    plan = {
        "milestone": "M42",
        "roles": rows,
        "order": [list(x) for x in jobs],
        "inputs": g.digest(requests),
        "prompt": f.GRADE,
        "weights": h.W,
        "model": rt.ASTRA,
        "primary": "Mean of distinct rejected drafts per topic minus retained, ten equally weighted topics",
        "rules": ["RA-047", "RA-048", "RA-049"],
    }
    meta = folder / "design.json"
    gw = g.Gateway(home)
    if live:
        check(
            os.getenv("RN_ENABLE_OPENAI") == "1"
            and os.getenv("RN_OFFLINE") == "0"
            and g.access.key(),
            "Hosted calls disabled",
        )
        if not meta.exists():
            folder.mkdir(exist_ok=False)
            rt.t.record(meta, {"plan": plan, "before": gw.total()})
        g.MODELS["frontier"] = g.SNAPSHOTS["frontier"] = rt.ASTRA
        g.RATES["frontier"] = (10, 40)
    design = rt.load(meta)
    check(design["plan"] == plan, "Protocol mismatch")
    gw.limit = min(49, gw.limit, design["before"] + 2.18)
    stop = Event()

    def grade(job):
        key, repeat = job
        path = folder / f"{key}-{repeat}.json"
        data = requests[key]
        if live and not path.exists():
            check(not stop.is_set(), "Batch paused")
            receipts = []
            try:
                answer = gw.ask("frontier", "m34_grade", f.GRADE, data, False, receipts)
            except Exception:
                stop.set()
                if receipts:
                    rt.t.record(folder / f"failure-{receipts[0]['id']}.json", receipts[0])
                raise
            rt.t.record(path, {"data": data, "receipt": receipts[0], "answer": answer})
        record = rt.load(path)
        a = record["receipt"]
        ans = record["answer"]
        check(
            record["data"] == data
            and a["route"] == "frontier"
            and a["task"] == "m34_grade"
            and a["model"].split("/")[-1] == rt.ASTRA
            and a["status"] == "complete"
            and a["live"]
            and a["input_hash"] == g.digest(data)
            and a["prompt_hash"] == g.digest(f.GRADE)
            and a["output_hash"] == g.digest(ans)
            and h.valid(ans.get("reason")),
            "Invalid blind receipt",
        )
        return key, h.score({k: ans[k] for k in h.W}), a

    with ThreadPoolExecutor(max_workers=3) as executor:
        grades = list(executor.map(grade, jobs))
    with sqlite3.connect(home / "cost.sqlite3") as db:
        ledger = dict(db.execute("SELECT id,amount FROM charges WHERE settled=1"))
    check(
        len({a["id"] for _, _, a in grades}) == 60
        and all(ledger.get(a["id"]) == a["cost"] for _, _, a in grades),
        "Missing or duplicate charge",
    )
    marks = {key: [v for k, v, _ in grades if k == key] for key in requests}
    check(all(len(v) == 2 for v in marks.values()), "Missing duplicate")
    result = compare(rows, {k: mean(v) for k, v in marks.items()})
    for i, t in enumerate(result["topics"]):
        t["question"] = requests[rows[i]["original"]]["statement"]
        t["ratings"] = [
            marks[k] for k in [rows[i]["original"], *rows[i]["rejected"], rows[i]["retained"]]
        ]
    result.update(usd=sum(a["cost"] for _, _, a in grades), calls=len(grades))
    out = folder / "summary.json"
    if live and not out.exists():
        rt.t.record(out, result)
    check(rt.load(out) == result, "Replay mismatch")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    for name in ("source", "pool", "prior", "folder", "home"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--live", action="store_true")
    print(run(**vars(parser.parse_args()))["means"])
