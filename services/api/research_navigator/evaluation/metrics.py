"""M7 · E03–E06. Scoring only. Call after reconciliation on the frozen manifest."""

import re


def words(prose):
    """Count prose words, excluding the runner's bracketed passage locators."""
    return len(re.sub(r"\[p-[a-zA-Z0-9_-]+\]", "", prose).split())


def coverage_items(values, count, required=None):
    if (
        not isinstance(values, list)
        or len(values) != _count(count)
        or any(
            type(i) is not int or i < 1 or (required is not None and i > required) for i in values
        )
        or len(set(values)) != len(values)
    ):
        raise ValueError("Select the specific reference items addressed correctly.")
    return set(values)


def _count(value):
    if type(value) is not int or value < 0:
        raise ValueError("Counts must be non-negative integers.")
    return value


def _measure(numerator, denominator):
    return {
        "numerator": numerator,
        "denominator": denominator,
        "rate": numerator / denominator if denominator and numerator is not None else None,
    }


def quality(label: dict | None, words: int, required: int = 2, failed: bool = False) -> dict:
    """Adjudicated output, including failures. Style uses spans per 1,000 words."""
    counts = {
        "fabricated": "references",
        "unsupported": "claims",
        "category": "inferences",
        "disconnected": "links",
    }
    if _count(required) == 0:
        raise ValueError("Freeze a nonempty reference sheet first.")
    if _count(words) == 0 or failed:
        return {k: _measure(None, None) for k in (*counts, "style")} | {
            "coverage": _measure(0, required)
        }
    if label is None or not isinstance(label, dict):
        raise ValueError("Reviews are incomplete for this output.")
    metrics = {}
    for item, column in [*counts.items(), ("coverage", None)]:
        numerator = _count(label.get(item))
        denominator = _count(label.get(column)) if column else required
        if numerator > denominator:
            raise ValueError(f"{item} exceeds its denominator.")
        metrics[item] = _measure(numerator, denominator)
    metrics["style"] = _measure(_count(label.get("style")), words / 1000)
    return metrics


def _ids(values):
    if (
        not isinstance(values, list)
        or any(not isinstance(v, str) or not v.strip() or v.strip() != v for v in values)
        or len(values) != len(set(values))
    ):
        raise ValueError("Use unique, non-empty defect IDs.")
    return set(values)


def pair(
    before: list[str] | None,
    after: list[str] | None,
    before_coverage: int,
    after_coverage: int,
    *,
    failed: bool = False,
    changed: bool = True,
    verified: list[str] | None = None,
    before_items: list[int] | None = None,
    after_items: list[int] | None = None,
) -> dict:
    """One independent auditor's comparison. Never sum gains across auditors."""
    if before is None:
        return {
            "evaluable": False,
            "failed": True,
            "before": None,
            "corrections": None,
            "unresolved": None,
            "new": None,
            "after": None,
            "net": None,
            "coverage_change": None,
            "reason": "Missing original",
        }
    original = _ids(before)
    checked = _ids(verified if verified is not None else [])
    if not checked <= original:
        raise ValueError("Corrections must refer to original defects.")
    lost, gained = set(), set()
    failed = failed or after is None
    if failed or not changed:
        remaining, delta, reason = original, 0, "Failed repair" if failed else "Unchanged"
    else:
        remaining = _ids(after)
        delta = _count(after_coverage) - _count(before_coverage)
        if before_items is not None or after_items is not None:
            source = coverage_items(before_items, before_coverage)
            edit = coverage_items(after_items, after_coverage)
            lost, gained = source - edit, edit - source
        reason = "Required evidence lost" if delta < 0 or lost else "Reviewed edit"
    # Equal coverage counts can conceal deletion of one item and addition of another.
    fixed = (checked - remaining) if delta >= 0 and not lost else set()
    new = remaining - original
    unresolved = original - fixed
    return {
        "evaluable": True,
        "failed": failed,
        "before": len(original),
        "corrections": len(fixed),
        "unresolved": len(unresolved),
        "new": len(new),
        "after": len(unresolved) + len(new),
        "net": len(fixed) - len(new),
        "coverage_change": delta,
        "lost_items": sorted(lost),
        "gained_items": sorted(gained),
        "reason": reason,
        "fixed_ids": sorted(fixed),
        "unresolved_ids": sorted(unresolved),
        "new_ids": sorted(new),
    }


def challenge(expected: dict, detections: dict, *, incomplete=()) -> dict:
    """Deduplicate repeated signals for the same target and type within one challenge."""
    if not isinstance(detections, dict) or set(detections) - set(expected):
        raise ValueError("Unrecognised challenge ID.")
    incomplete = set(incomplete)
    if incomplete - set(expected):
        raise ValueError("Unknown incomplete challenge.")
    tp = fp = fn = alarms = clean = assessed_clean = complete_alarms = 0
    rows = []
    for case, truth in expected.items():
        labels = detections.get(case, [])
        if not isinstance(labels, list) or any(
            not isinstance(label, dict)
            or any(
                not isinstance(label.get(key), str) or not label[key].strip()
                for key in ("target", "category")
            )
            for label in labels
        ):
            raise ValueError("Each finding needs a target and category.")
        found = {(label["target"], label["category"]) for label in labels}
        target = {(truth["target"], truth["category"])} if truth else set()
        matches = len(target & found)
        extras = len(found - target)
        missed = len(target - found)
        tp += matches
        fp += extras
        fn += missed
        clean += int(not target)
        alarms += int(not target and bool(found))
        assessed = case in detections and case not in incomplete
        assessed_clean += int(assessed and not target)
        complete_alarms += int(assessed and not target and bool(found))
        rows.append({"id": case, "tp": matches, "fp": extras, "fn": missed, "assessed": assessed})
    return {
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "precision": _measure(tp, tp + fp)["rate"],
        "recall": _measure(tp, tp + fn)["rate"],
        "clean_controls": clean,
        "clean_false_alarms": alarms,
        "assessed_clean": assessed_clean,
        "assessed_clean_alarms": complete_alarms,
        "clean_alarm_rate": _measure(complete_alarms, assessed_clean)["rate"],
        "assessed": len(set(detections) - incomplete),
        "planned": len(expected),
        "rows": rows,
    }


def split_scores(status, science):
    """T39. Frozen C1 and invalid-output rule, alongside original-content C2–C10."""
    if (
        status not in ("valid", "invalid", "missing")
        or len(science) != 9
        or any(type(i) is not int or i not in (0, 1) for i in science)
    ):
        raise ValueError("Require a validation status and nine binary judgments")
    points = sum(science)
    if status == "missing" and points:
        raise ValueError("Missing output cannot earn credit")
    return {
        "valid": status == "valid",
        "frozen": 1 + points if status == "valid" else 0,
        "science": points,
    }
