"""T14. Replay proposals on the frozen original, without changing the draft or re-prompting."""

from ..assurance.findings import PROTECTED, Repair
from .metrics import words


def propose(text: str, findings: list) -> dict:
    result = {"text": text, "failed": False, "conflicts": [], "applied": []}
    spans = {}
    for issue in findings:
        if not issue.get("repair"):
            continue
        try:
            patch = Repair.model_validate(issue["repair"])
            # str.count ignores overlapping occurrences of the same phrase.
            start = text.find(patch.before)
            if (
                start < 0
                or start != text.rfind(patch.before)
                or not words(text.replace(patch.before, patch.after))
            ):
                raise ValueError("No unique original span")
            if issue["auditor"] == "style" and PROTECTED.findall(text) != PROTECTED.findall(
                text.replace(patch.before, patch.after)
            ):
                raise ValueError("Protected style span")
        except (KeyError, ValueError):
            return {**result, "failed": True, "error": "Invalid or unsafe edit"}
        stop = start + len(patch.before)
        change = spans.setdefault(
            (start, stop, patch.after),
            {
                "start": start,
                "end": stop,
                "before": patch.before,
                "after": patch.after,
                "auditors": [],
            },
        )
        change["auditors"].append(issue["auditor"])
    # Decide conflicts on original offsets before applying any repair.
    for (start, stop, after), change in sorted(spans.items(), reverse=True):
        overlap = any(
            other is not change and other["start"] < stop and start < other["end"]
            for other in spans.values()
        )
        if overlap:
            result["conflicts"].append(change)
        else:
            result["applied"].append(change)
            edited = result["text"]
            result["text"] = edited[:start] + after + edited[stop:]
    if not words(result["text"]) and text:
        return {**result, "text": text, "failed": True, "error": "Empty proposal", "applied": []}
    return result
