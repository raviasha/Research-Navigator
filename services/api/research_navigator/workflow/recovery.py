"""T37. Reuse intact same-source claims. No free-form rewrite or score feedback."""

from copy import deepcopy

from ..assurance.metrics import compare
from ..evidence.synthesis import _draft
from . import merge, quality


def select(original, alternatives, covered):
    current = original
    log = []
    ps = {p["id"]: p for p in original["retrieval"]}
    for i, prior in enumerate(original["claims"]):
        base = covered(current)
        best = None
        for name, alt in alternatives.items():
            if not alt:
                continue
            c = next(
                (
                    c
                    for c in alt["claims"]
                    if c["id"] == prior["id"] and c["passage_id"] == prior["passage_id"]
                ),
                None,
            )
            if not c or c["text"] == prior["text"] or compare(c["text"], c["quote"]):
                continue
            raw = deepcopy(current)
            raw.pop("text")
            raw["claims"][i] = deepcopy(c)
            candidate = _draft(raw, ps)
            if quality.risks(candidate) - quality.risks(current):
                continue
            markers = covered(candidate)
            if markers > base and (best is None or len(markers) > best[0]):
                best = (len(markers), candidate, name)
        if best:
            count, current, source = best
            log.append(
                {
                    "claim": prior["id"],
                    "passage_id": prior["passage_id"],
                    "before": prior["text"],
                    "after": current["claims"][i]["text"],
                    "from": source,
                    "additional": count - len(base),
                }
            )
    return (current if log else None), log


def attempt(record, question, covered, assess, decide, ask):
    original = record["original"]
    alternatives = {
        "correction": record["proposal"],
        "merge": record.get("merge", {}).get("proposal"),
    }
    result = {"decision": {"choice": "retain", "reason": "No distinct coverage improvement"}}
    record["recovery"] = result
    try:
        new, log = select(original, alternatives, covered)
        result["edits"] = log
        if not new or new in alternatives.values():
            return original
        result["proposal"] = new
        evaluation, audit = assess(new)
        result.update(reassessment=evaluation, proposal_audit=audit)
        comparison = merge.review_merge(question, original, new, ask)
        result["meaning"] = comparison
        decision = decide(
            original, new, record["initial_audit"], audit, record["initial"], evaluation, comparison
        )
        if not comparison["verified_gains"] or not covered(new) > covered(original):
            decision = {"choice": "retain", "reason": "Independent improvement unconfirmed"}
        result["decision"] = decision
        if decision["choice"] == "propose":
            record.update(result)
            record["can_reopen"] = False
            return new
    except (ValueError, KeyError, TypeError, AttributeError, IndexError) as exc:
        result["decision"]["reason"] = "Recovery incomplete · " + type(exc).__name__
    return original
