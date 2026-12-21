"""Matched diagnostics. This scorer never dispatches a model or writes a project."""

import json
import random
from collections import Counter
from pathlib import Path
from statistics import mean

from ..models.gateway import digest
from ..workflow.graph import check
from . import comparison as lab
from .adjudication import KEY

ARMS = "ABC"


def read(folder):
    def load(name):
        return json.loads((folder / name).read_text())

    data = load("manifest.json")
    m = data["manifest"]
    check(
        data["hash"] == digest(m)
        and data["key_hash"] == digest(KEY)
        and data["cases"] == lab.CASES,
        "Changed trial or key",
    )
    template = lab.freeze(m["repetitions"], m["enabled"])
    check(
        all(v == m.get(k) for k, v in template.items() if k not in ("catalogue", "at", "id")),
        "Changed design",
    )
    cat = m["catalogue"]
    check(
        digest({k: v for k, v in cat.items() if k != "hash"}) == cat["hash"], "Invalid pinned rules"
    )
    slots = []
    ids = set()
    for rep in range(m["repetitions"]):
        for i, case in enumerate(lab.CASES):
            name = f"pair-{rep}-{i}.json"
            if not (folder / name).exists():
                continue
            pair = load(name)
            check(pair["case"] == i and pair["repeat"] == rep, "Wrong case")
            receipts = {c["id"]: c for c in pair["calls"]}
            check(
                len(receipts) == len(pair["calls"]) and not ids.intersection(receipts),
                "Duplicate call",
            )
            ids.update(receipts)
            arms = pair["arms"]
            check(set(arms) <= {"plan", "draft", "A", "B", "C"}, "Unknown arm")
            linked = []
            for arm, row in arms.items():
                refs = row["calls"]
                linked.extend(refs)
                if row["status"] != "complete":
                    check("output" not in row and row["status"] == "failed", "Invalid failure")
                    continue
                check(len(refs) == 1, "Missing call")
                receipt = receipts[refs[0]]
                check(
                    receipt["status"] == "complete"
                    and receipt["live"]
                    and receipt["route"] == "local"
                    and receipt["private"]
                    and receipt["model"].split("/")[-1] == m["model"],
                    "Model mismatch",
                )
                check(
                    row["hash"] == digest(row["output"]) == receipt["output_hash"],
                    "Changed response",
                )
                payload = case
                prompt = lab.PLAN if arm == "plan" else lab.PROMPT
                if arm in ("draft", "B", "C"):
                    payload = {**case, "plan": arms["plan"]["output"]}
                if arm in ("B", "C"):
                    draft = arms["draft"]["output"]
                    checks = lab.inspect(case, draft, m["enabled"] if arm == "C" else [])
                    check(row["checks"] == checks, "Changed rule results")
                    if arm == "C":
                        check(
                            row["recheck"] == lab.inspect(case, row["output"], m["enabled"]),
                            "Changed reassessment",
                        )
                    prompt = lab.FINAL
                    payload.update(
                        draft=draft,
                        feedback={
                            k: x["reason"]
                            for k, x in checks.items()
                            if x["result"] in ("fail", "unknown")
                        },
                    )
                check(
                    receipt["input_hash"] == digest(payload)
                    and receipt["prompt_hash"] == digest(prompt),
                    "Unmatched task or prompt",
                )
            check(sorted(linked) == sorted(receipts), "Incomplete receipt linkage")
            slots.append(pair)
    return m, slots


def interval(values):
    rng = random.Random(3317)
    samples = sorted(mean(rng.choices(values, k=len(values))) for _ in range(2000))
    return {"difference": mean(values), "low": samples[49], "high": samples[1949]}


def report(m, slots):
    check(m["releasable"] is False and m["dataset"] == digest(lab.CASES), "Isolated trial only")
    n = m["repetitions"]
    by = {(s["repeat"], s["case"]): s for s in slots}
    check(
        len(by) == len(slots) and all(0 <= r < n and 0 <= i < len(KEY) for r, i in by),
        "Duplicate or unexpected pair",
    )
    rows = []
    stats = {}
    for a in ARMS:
        for r in range(n):
            for i, case in enumerate(lab.CASES):
                slot = by.get((r, i), {})
                arms = slot.get("arms", {})
                row = arms.get(a, {})
                out = row.get("output") if row.get("status") == "complete" else None
                verdict = out["verdict"] if out else None
                calls = {
                    x
                    for k in ([a] if a == "A" else ["plan", "draft", a])
                    for x in arms.get(k, {}).get("calls", [])
                }
                receipts = [c for c in slot.get("calls", []) if c["id"] in calls]
                recheck = row.get("recheck", {})
                rows.append(
                    {
                        "arm": a,
                        "case": i,
                        "repeat": r,
                        "task": case["task"],
                        "status": row.get("status", "missing"),
                        "answer": out,
                        "correct": int(verdict == KEY[i]),
                        "expected": KEY[i],
                        "verdict": verdict,
                        "anchor": bool(out and lab.anchor(case, out)),
                        "checks": row.get("checks", {}),
                        "recheck": recheck,
                        "held": any(v["result"] in ("fail", "unknown") for v in recheck.values()),
                        "tokens": sum(sum((c.get("tokens") or {}).values()) for c in receipts),
                        "ms": sum(c["elapsed_ms"] for c in receipts),
                        "usd": sum(c.get("cost") or 0 for c in receipts),
                        "calls": len(receipts),
                        "hash": row.get("hash"),
                    }
                )
        subset = [x for x in rows if x["arm"] == a]
        tp = sum(x["expected"] == "contradicted" and x["correct"] for x in subset)
        predictions = sum(x["verdict"] == "contradicted" for x in subset)
        positives = sum(x["expected"] == "contradicted" for x in subset)
        stats[a] = {
            **{
                k: sum(x[k] for x in subset)
                for k in ("correct", "anchor", "tokens", "ms", "usd", "calls", "held")
            },
            "total": len(subset),
            "failed": sum(x["status"] != "complete" for x in subset),
            "insufficient": sum(x["verdict"] == "insufficient" for x in subset),
            "false_positives": predictions - tp,
            "precision": tp / predictions if predictions else None,
            "recall": tp / positives if positives else None,
            "tasks": {
                k: sum(x["correct"] for x in subset if x["task"] == k)
                for k in ("verification", "discovery")
            },
        }
    differences = {}
    for plus, minus in ("BA", "CB", "CA"):
        effects = [
            sum(
                x["correct"] * ((x["arm"] == plus) - (x["arm"] == minus))
                for x in rows
                if x["case"] == i
            )
            / n
            for i in range(len(KEY))
        ]
        differences[plus + "−" + minus] = interval(effects)
    rules = {
        k: {
            phase: dict(
                Counter(
                    x[phase].get(k, {}).get("result", "missing") for x in rows if x["arm"] == "C"
                )
            )
            for phase in ("checks", "recheck")
        }
        for k in m["enabled"]
    }
    return {
        "id": m["id"],
        "pin": m["catalogue"]["hash"],
        "model": m["model"],
        "rubric": m["rubric"],
        "planned": m["planned"],
        "releasable": False,
        "repeats": n,
        "statistics": stats,
        "differences": differences,
        "rules": rules,
        "rows": rows,
        "physical_calls": sum(len(s["calls"]) for s in slots),
        "elapsed_ms": sum(s["elapsed_ms"] for s in slots),
        "incomplete": len(slots) != len(KEY) * n,
        "cases": lab.CASES,
        "limits": "Synthetic machine key, pending independent human assessment. Shared plan and draft charged to both staged arms for comparison. Descriptive case bootstrap, not evidence of general superiority.",
    }


def replay(enabled):
    """Controlled fault demonstration. Identical output across arms by design."""
    m = lab.freeze(1, enabled)
    slots = []

    def simulate(task, system, data, calls):
        if task == "lab_plan":
            return {"for": "S1", "against": "S2", "missing": "Scope"}
        return {
            "source": "S1",
            "quote": data["sources"]["S1"],
            "claim": "Accuracy was 99%.",
            "hypothesis": "No researcher has ever tested this.",
            "test": "Repeat the comparison.",
            "verdict": "insufficient",
            "limitations": "Synthetic",
            "reason": "Controlled fault",
        }

    lab.run(m, simulate, slots.append)
    return {**report(m, slots), "model": "Controlled fixture · no inference", "origin": "fixture"}


def export(folder):
    m, slots = read(folder)
    result = {
        **report(m, slots),
        "origin": "local",
        "manifest": m,
        "receipts": [c for x in slots for c in x["calls"]],
    }
    with (folder / "results.json").open("x") as file:
        json.dump(result, file, ensure_ascii=False, allow_nan=False)
    return result


if __name__ == "__main__":
    import sys

    result = export(Path(sys.argv[1]))
    print(result["statistics"], result["differences"])
