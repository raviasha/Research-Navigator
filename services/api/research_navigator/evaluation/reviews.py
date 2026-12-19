"""M7 · S07, P1-06, E01–E06. Blind copies, independent labels and paired reporting.

This is the only evaluation module that reads the answer key. The runner receives
no labels in its model request construction. All IDs below are scoped to one batch.
"""

import json
from copy import deepcopy
from datetime import UTC, datetime
from difflib import unified_diff
from pathlib import Path

from ..models.gateway import digest
from .metrics import challenge, coverage_items, pair, quality, words
from .runner import RUBRIC

ROOT = Path(__file__).resolve().parents[4] / "fixtures" / "benchmark" / "answer-key"
ACTORS = ("Alex", "Sam")
JUDGES = ("coherence", "style", "topology")
MACHINE = ("combined", *JUDGES)
ARMS = ("baseline", "original", *MACHINE)
QUALITY = {
    "fabricated",
    "unsupported",
    "category",
    "disconnected",
    "style",
    "coverage",
    "references",
    "claims",
    "inferences",
    "links",
}
PRESERVATION = {"qualifiers", "meaning", "numbers", "evidence"}


def _check(condition, error):
    if not condition:
        raise ValueError(error)


def freeze(b):
    _check(not b.get("sheet"), "The evaluation sheet is already frozen.")
    reference = json.loads((ROOT / "reference.json").read_text())
    labels = json.loads((ROOT / "labels.json").read_text())
    _check(set(labels) == {case["id"] for case in b["challenge_inputs"]}, "Challenge key mismatch.")
    _check({q["id"] for q in b["tasks"]} == {"Q1", "Q2", "Q3", "Q4"}, "Unexpected prompt split.")
    b["sheet"] = {"required": {q["id"]: reference[q["id"]] for q in b["tasks"]}, "expected": labels}
    b["sheet_hash"] = digest(b["sheet"])


def _stamp():
    return datetime.now(UTC).isoformat()


def _slots(b):
    outputs = b["outputs"]
    by = {(r["case"], r["rep"], r["arm"]): r for r in outputs}
    planned = {(q["id"], rep, arm) for q in b["tasks"] for rep in (1, 2) for arm in ARMS}
    _check(
        len({r["id"] for r in outputs}) == len(outputs) == 48 and set(by) == planned,
        "The batch must contain all planned slots, including failed attempts.",
    )
    _check(digest(b["sheet"]) == b["sheet_hash"], "The frozen reference sheet changed.")
    _check(
        not {row["id"] for row in outputs}.intersection(b["sheet"]["expected"]),
        "Assessment IDs must be unique across drafts and controlled cases.",
    )
    _check(all(digest(r["text"]) == r["hash"] for r in outputs), "A frozen draft changed.")
    for (case, rep, arm), row in by.items():
        if arm in MACHINE:
            original = by[case, rep, "original"]
            _check(
                row.get("original") == original["id"]
                and row.get("original_hash") == original["hash"],
                "A proposal no longer matches its frozen draft.",
            )
    return by


def _queue(b, actor):
    """Reuse the original assessment for unchanged and failed repair copies."""
    slots = _slots(b)
    originals, edits, controls = [], [], []
    tasks = {q["id"]: q["task"] for q in b["tasks"]}
    for (case, rep, arm), row in slots.items():
        original = slots[case, rep, "original"]
        if arm in MACHINE:
            if _missing(original) or row["failed"] or row["text"] == original["text"]:
                continue
            _check(bool(row["text"].strip()), "A blank proposal must be marked failed.")
        elif _missing(row):
            continue
        item = {
            "id": row["id"],
            "kind": "output",
            "text": row["text"],
            "task": tasks[case],
            "required": b["sheet"]["required"][case],
        }
        if arm in MACHINE:
            item.update(before=original["text"], base=original["id"])
            edits.append(item)
        else:
            originals.append(item)
    for case in b["challenge_inputs"]:
        identifier = case["id"]
        proposed = b["challenge_edits"][identifier]
        controls.append(
            {
                "kind": "challenge",
                "id": identifier,
                "before": case["text"],
                "text": proposed["text"],
                "passages": case["passages"],
                "claims": case["claims"],
                "references": case["references"],
                "failed": proposed["failed"],
            }
        )

    # Different, repeatable shuffles per participant. Neither sees roles or the other labels.
    def shuffled(group):
        return sorted(group, key=lambda r: digest([b["id"], r["id"]]), reverse=actor == "Sam")

    return shuffled(originals) + shuffled(edits) + shuffled(controls)


def _missing(row):
    return row["failed"] or not words(row["text"])


def _content(label):
    return {k: v for k, v in label.items() if k not in ("note", "seconds")}


def _next(b, actor):
    queue = _queue(b, actor)
    reviews = b["reviews"]
    mine = reviews.get(actor, {})
    progress = {"submitted": len(mine), "required": len(queue)}
    for item in queue:
        if item["id"] not in mine:
            if "base" in item:
                item["previous"] = mine[item["base"]]["label"]
            return {**progress, "phase": "rate", "item": item}
    if any(len(reviews.get(name, {})) != len(queue) for name in ACTORS):
        return {**progress, "phase": "waiting"}
    final = {}
    for item in queue:
        key = item["id"]
        labels = {name: reviews[name][key]["label"] for name in ACTORS}
        if "base" in item:
            item["previous"] = final[item["base"]]
        if key in b.get("adjudicated", {}):
            final[key] = b["adjudicated"][key]["label"]
        elif _content(labels["Alex"]) != _content(labels["Sam"]) or (
            "base" in item
            and any(
                _content(reviews[name][item["base"]]["label"]) != _content(item["previous"])
                for name in ACTORS
            )
        ):
            if actor != "Sam":
                return {**progress, "phase": "waiting"}
            return {**progress, "phase": "reconcile", "item": item, "labels": labels}
        else:
            final[key] = labels["Sam"]
    return {**progress, "phase": "ready", "final": final}


def view(b: dict, actor: str):
    if actor not in ACTORS:
        raise PermissionError("Unknown reviewer.")
    public = {
        k: b[k]
        for k in (
            "id",
            "origin",
            "status",
            "progress",
            "total",
            "error",
            "parent",
            "manifest_hash",
            "started",
            "finished",
            "planned",
            "private",
        )
        if k in b
    }
    if b["status"] != "ready":
        return public
    if b.get("report"):
        return {**public, "phase": "report", "report": b["report"]}
    task = _next(b, actor)
    task.pop("final", None)
    if "item" in task:
        task["item"].pop("base", None)
        if task["item"]["kind"] == "output":
            task["item"]["passages"] = b["context"]
            task["item"]["words"] = words(task["item"]["text"])
    return {**public, **task}


def _label(item, values):
    keys = PRESERVATION if item["kind"] == "challenge" else QUALITY | {"defects", "verified"}
    if item["kind"] != "challenge" and isinstance(values, dict) and "covered" in values:
        keys = keys | {"covered"}
    _check(
        isinstance(values, dict) and set(values) == keys | {"note", "seconds"},
        "Complete all assessment fields.",
    )
    _check(
        isinstance(values["note"], str) and 0 < len(values["note"].strip()) <= 2000,
        "Record your source-based reasoning.",
    )
    _check(
        type(values["seconds"]) is int and 1 <= values["seconds"] <= 86400,
        "Enter the review time in seconds.",
    )
    if item["kind"] == "challenge":
        _check(
            all(type(values[k]) is bool for k in PRESERVATION), "Check every preservation question."
        )
    else:
        quality(values, words(item["text"]), len(item["required"]))
        required = len(item["required"])
        # Zero and full coverage identify the exact set even in earlier count-only records.
        implicit = list(range(1, required + 1)) if values["coverage"] == required else []
        covered = coverage_items(values.get("covered", implicit), values["coverage"], required)
        _check(
            isinstance(values["defects"], list) and isinstance(values["verified"], list),
            "Use lists for defect and correction IDs.",
        )
        previous = item.get("previous", {"defects": [], "coverage": 0})
        pair(
            previous["defects"],
            values["defects"],
            previous["coverage"],
            values["coverage"],
            verified=values["verified"],
        )
        defects = values["defects"]
        _check(
            not set(values["verified"]) & set(defects),
            "An unresolved defect cannot be a verified correction.",
        )
        _check(
            len(defects) <= 200 and all(len(x) <= 100 for x in defects),
            "Use concise, stable defect IDs.",
        )
        _check(
            max(
                values[k]
                for k in ("fabricated", "unsupported", "category", "disconnected", "style")
            )
            <= len(defects),
            "Assign stable IDs to all counted defects.",
        )
        values = {
            **values,
            "covered": sorted(covered),
            "defects": sorted(defects),
            "verified": sorted(values["verified"]),
        }
    return deepcopy(values)


def apply(b: dict, op: str, payload: dict, actor: str) -> dict:
    if actor not in ACTORS or (op in ("reconcile", "report") and actor != "Sam"):
        raise PermissionError("Only the designated reviewer can reconcile or close this batch.")
    _check(
        b["status"] == "ready" and not b.get("report"),
        "This batch is unavailable or already closed.",
    )
    p = dict(payload)
    _check(
        p.pop("op", op) == op and p.pop("benchmark", None) == b["id"],
        "Select the current evaluation.",
    )
    task = _next(b, actor)
    result = deepcopy(b)
    if op == "report":
        _check(
            not p and task["phase"] == "ready",
            "Finish both independent reviews and reconcile first.",
        )
        result["report"] = _report(b, task["final"])
        return result
    _check(op in ("rate", "reconcile") and task["phase"] == op, "This review step is unavailable.")
    item = task["item"]
    _check(
        set(p) == {"id", "label"} and p["id"] == item["id"],
        "This item is stale or already reviewed.",
    )
    record = {
        "actor": actor,
        "at": _stamp(),
        "label": _label(item, p["label"]),
        "item_hash": digest(item),
    }
    if op == "rate":
        result["reviews"].setdefault(actor, {})[item["id"]] = record
    else:
        result.setdefault("adjudicated", {})[item["id"]] = record
    return result


def _delta(one, two):
    return {
        k: two[k]["rate"] - v["rate"]
        if v["rate"] is not None and two[k]["rate"] is not None
        else None
        for k, v in one.items()
    }


def _completed_calls(calls, runs):
    return all(
        not run.get("failed", True)
        and len(run.get("calls", [])) == 1
        and (call := calls.get(run["calls"][0]))
        and call.get("task") == role
        and call.get("status") == "complete"
        for role, run in runs.items()
    )


def _live_comparison(b, slots, pairs, dispatched):
    """A challenge call cannot replace an auditor of an actual matched pair."""
    calls = {r["id"]: r for r in b["receipts"] if r.get("live")}
    if b["origin"] != "live" or len(calls) != len(b["receipts"]) or len(calls) != dispatched:
        return False
    # T13 needs observed clean controls and every fault family. A missed detection
    # or failed repair still counts when the auditors completed their assessments.
    observed = set()
    for key, expected in b["sheet"]["expected"].items():
        run = b["challenge_runs"].get(key, {})
        responses = run.get("responses", {})
        if (
            key in b["challenges"]
            and run.get("complete")
            and set(responses) == set(JUDGES)
            and _completed_calls(calls, responses)
        ):
            observed.add(expected["category"] if expected else None)
    if observed != {None, *RUBRIC}:
        return False
    evaluable = {(p["case"], p["rep"]) for p in pairs if p["evaluable"]}
    for trace in b.get("pairs", []):
        case, rep = trace["case"], trace["rep"]
        if (case, rep) not in evaluable:
            continue
        baseline, draft = slots[case, rep, "baseline"], slots[case, rep, "original"]
        audits = trace.get("audits", {})
        if (
            trace["baseline"] != baseline["id"]
            or trace["original"] != draft["id"]
            or trace["draft_hash"] != draft["hash"]
            or set(audits) != set(JUDGES)
            or any(r.get("failed", True) or not r.get("input_hash") for r in audits.values())
            or len({r["input_hash"] for r in audits.values()}) != 1
        ):
            continue
        runs = {"baseline": baseline, "original": draft, **audits}
        if _completed_calls(calls, runs):
            return True
    return False


def _report(b, labels):
    slots = _slots(b)
    originals, pairs, individual = [], [], []
    for task in b["tasks"]:
        case = task["id"]
        required = len(b["sheet"]["required"][case])
        for rep in (1, 2):
            batch = {arm: slots[case, rep, arm] for arm in ARMS}
            original = batch["original"]
            missing = _missing(original)
            before = None if missing else labels[original["id"]]
            grades = {}
            for arm, row in batch.items():
                proposal = arm in MACHINE
                failed = missing if proposal else _missing(row)
                unchanged = proposal and (row["failed"] or row["text"] == original["text"])
                label = before if unchanged else labels.get(row["id"])
                text = original["text"] if unchanged else row["text"]
                grades[arm] = quality(label, words(text), required, failed)
                common = {
                    k: row.get(k)
                    for k in ("id", "case", "rep", "arm", "hash", "elapsed_ms", "cost", "calls")
                }
                if not proposal:
                    originals.append(
                        {**common, "failed": failed, "quality": grades[arm], "text": text}
                    )
                elif arm in JUDGES:
                    stats = pair(
                        before["defects"] if before else None,
                        label["defects"] if label else None,
                        before["coverage"] if before else 0,
                        label["coverage"] if label else 0,
                        failed=row["failed"],
                        changed=not unchanged,
                        verified=label["verified"] if label and not unchanged else [],
                        before_items=before.get("covered")
                        if before and label and "covered" in label
                        else None,
                        after_items=label.get("covered")
                        if before and label and "covered" in before
                        else None,
                    )
                    individual.append(
                        {
                            **common,
                            **stats,
                            "original": original["id"],
                            "original_hash": original["hash"],
                            "quality": grades[arm],
                            "change": _delta(grades["original"], grades[arm]),
                            "diff": list(
                                unified_diff(
                                    original["text"].splitlines(),
                                    text.splitlines(),
                                    fromfile="original",
                                    tofile=arm,
                                    lineterm="",
                                )
                            ),
                            "conflicts": row.get("conflicts", []),
                            "applied": row.get("applied", []),
                        }
                    )
            combined = batch["combined"]
            evaluable = not missing and not _missing(batch["baseline"])
            pairs.append(
                {
                    "case": case,
                    "rep": rep,
                    "evaluable": evaluable,
                    "baseline_id": batch["baseline"]["id"],
                    "combined_id": combined["id"],
                    "combined_text": combined["text"],
                    "conflicts": combined.get("conflicts", []),
                    "repair_failed": combined["failed"],
                    "baseline": grades["baseline"],
                    "combined": grades["combined"],
                    "change": _delta(grades["baseline"], grades["combined"]),
                }
            )
    incomplete = {
        key
        for key in b["sheet"]["expected"]
        if b["origin"] != "live" or not b["challenge_runs"].get(key, {}).get("complete")
    }
    controlled = challenge(b["sheet"]["expected"], b["challenges"], incomplete=incomplete)
    for row in controlled["rows"]:
        key = row["id"]
        run = b["challenge_runs"].get(key, {})
        row.update(
            expected=b["sheet"]["expected"][key],
            detections=b["challenges"].get(key, []),
            preservation=labels[key],
            failed=b["challenge_edits"][key]["failed"],
            missing_receipts=run.get("missing_receipts"),
            elapsed_ms=run.get("elapsed_ms"),
            cost=run.get("cost"),
        )
    calls = b["receipts"]
    times = [c["elapsed_ms"] for c in calls if c.get("elapsed_ms") is not None]
    costs = [c["cost"] for c in calls if c.get("cost") is not None]
    tokens = [c["tokens"] for c in calls if c.get("tokens")]
    labour = sum(
        r["label"]["seconds"]
        for group in [*b["reviews"].values(), b.get("adjudicated", {})]
        for r in group.values()
    )
    completed = sum(bool(c.get("live")) and c["status"] == "complete" for c in calls)
    # Complete adjudication can include failed calls. Count every planned generation
    # and challenge, plus the three judges for each extant workflow draft.
    dispatched = 16 + 54 + 3 * sum(o["arm"] == "original" and not o["failed"] for o in originals)
    return {
        "id": b["id"],
        "origin": b["origin"],
        "at": _stamp(),
        "originals": originals,
        "pairs": pairs,
        "individual": individual,
        "challenge": controlled,
        "generation_failures": sum(o["failed"] for o in originals),
        "evaluable_pairs": sum(p["evaluable"] for p in pairs),
        "evaluable_individual": sum(p["evaluable"] for p in individual),
        "reconciled": len(b.get("adjudicated", {})),
        "labels": labels,
        "review_seconds": labour,
        "calls": len(calls),
        "completed_calls": completed,
        "elapsed_ms": sum(times) if times and len(times) == len(calls) else None,
        "known_cost": sum(costs) if costs else None,
        "unknown_costs": len(calls) - len(costs),
        "unknown_tokens": len(calls) - len(tokens),
        "tokens": sum(t["input"] + t["output"] for t in tokens) if tokens else None,
        "complete_live": _live_comparison(b, slots, pairs, dispatched),
    }
