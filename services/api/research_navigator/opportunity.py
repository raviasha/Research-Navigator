"""M10 · R13–R15 · T17. Provisional Discovery priorities, separate from Phase 1 ROS."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from .workflow.graph import check

COMPUTE = ("cpu", "gpu", "cluster")
COLLECTION = ("existing", "annotate", "new")


class Resources(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    compute: Literal["cpu", "gpu", "cluster", "unknown"] = "unknown"
    collection: Literal["existing", "annotate", "new", "unknown"] = "unknown"
    weeks: int | None = Field(default=None, ge=1, le=5200)
    budget_usd: int | None = Field(default=None, ge=0, le=1_000_000_000)


def validate_profile(data):
    check(isinstance(data, dict) and set(data) == set(Resources.model_fields), "Set all limits.")
    try:
        return Resources.model_validate(data).model_dump()
    except ValidationError:
        raise ValueError("Check compute, collection, weeks and budget limits.") from None


def workflow_limits(d):
    """Fields explicitly reviewed at adoption. Preserve existing values for unknowns."""
    resources = d.get("resources") or {}
    limits = {}
    if (weeks := resources.get("weeks")) is not None:
        limits["time"] = f"{weeks} week" if weeks == 1 else f"{weeks} weeks"
    if (budget := resources.get("budget_usd")) is not None:
        limits["cost"] = f"USD {budget}"
    if resources.get("compute") in COMPUTE:
        limits["tools"] = {"cpu": "CPU only", "gpu": "CPU and GPU", "cluster": "GPU cluster"}[
            resources["compute"]
        ]
    return limits


def candidates(report):
    if "hypotheses" in report:
        return report["hypotheses"]
    # Keep a legacy report usable without inventing a rank or a literature score.
    return [
        {
            **report["proposal"],
            "id": "H1",
            "title": "Original comparison",
            "opportunity": None,
            "gap": report["gap"],
            "status": "open",
            "next_test": report["next_test"],
            "dataset_indices": list(range(len(report["datasets"]))),
            "resources": {**Resources().model_dump(), "reliability": "unknown"},
        }
    ]


def attempts(d, target):
    return [a for a in d["attempts"] if a["authorization"].get("target", "H1") == target]


def _requirements(need, capacity):
    for label, key, tiers in [
        ("Compute", "compute", COMPUTE),
        ("Collection", "collection", COLLECTION),
        ("Weeks", "weeks", None),
        ("Budget (USD)", "budget_usd", None),
    ]:
        n, c = need[key], capacity[key]
        reason = f"{label} · need {n if n is not None else 'unknown'} · available {c if c is not None else 'unknown'}"
        if n in ("unknown", None) or c in ("unknown", None):
            score = None
        elif tiers:
            score = 100 if tiers.index(n) <= tiers.index(c) else 0
        elif n > c:
            score = 0
        else:
            score = 75 if n > 0.8 * c else 100
        yield {"reason": reason, "score": score}


def _readiness(d, h, observed):
    """One completeness slot. Preserve any admitted sample shortfall as a hold."""
    datasets = [d["report"]["datasets"][i] for i in h["dataset_indices"]]
    if (
        not any(ds["access"] != "unavailable" for ds in datasets)
        and h["resources"]["collection"] != "new"
    ):
        return {"score": 0, "reason": "No accessible dataset identified. Review data access."}
    latest = next(
        (
            a["result"]
            for a in reversed(attempts(d, h["id"]))
            if (a["decision"] or {}).get("action") == "admit"
        ),
        None,
    )
    if latest and latest["outcome"] != "ready":
        return {"score": 0, "reason": "Admitted sample missed the readiness threshold."}
    if observed is not None:
        return {"score": observed, "reason": "Complete independent units in the admitted pilot."}
    if latest:
        return {
            "score": 100 * latest["complete"] / latest["rows"],
            "reason": f"Admitted sample · {latest['complete']} of {latest['rows']} usable.",
        }
    return {"score": None, "reason": "Data completeness awaits a reviewed sample."}


def _row(d, h, position, lab):
    needs = h["resources"]
    reliability = needs["reliability"]
    checks = [
        *_requirements(needs, d.get("resources") or Resources().model_dump()),
        {
            "reason": f"Reported data reliability · {reliability}",
            "score": {"documented": 100, "limited": 50, "unknown": None, "unsuitable": 0}[
                reliability
            ],
        },
        _readiness(d, h, lab["feasibility"]),
    ]
    blocked = [c["reason"] for c in checks if c["score"] == 0]
    if any(r["insufficient"] for r in lab["results"]):
        blocked.append("Admitted pilot below the minimum sample size. Revisit unit coverage.")
    if h["status"] == "settled":
        blocked.insert(0, "This comparison is reported as settled. Check its original studies.")
    known = [c["score"] for c in checks if c["score"] is not None]
    lo = sum(known) / len(checks)
    hi = lo + 100 * (len(checks) - len(known)) / len(checks)
    # A missing measure widens the interval. It never becomes a negative observation.
    opportunity, promise = h["opportunity"], lab["promise"]
    floor = 0.40 * (opportunity or 0) + 0.35 * lo + 0.25 * (promise or 0)
    ceiling = (
        0.40 * (100 if opportunity is None else opportunity)
        + 0.35 * hi
        + 0.25 * (100 if promise is None else promise)
    )
    return {
        "id": h["id"],
        "title": h["title"],
        "status": h["status"],
        "literature_rank": position if opportunity is not None else None,
        "opportunity": opportunity,
        "feasibility": round(lo, 2) if known else None,
        "feasibility_upper": round(hi, 2),
        "checks": checks,
        "promise": promise,
        "results": lab["results"],
        "priority": round(floor, 2),
        "upper": round(ceiling, 2),
        "rank": None,
        "blocked": blocked,
    }


def rank(s, proposals):
    from .pilot_lab import pilot_summary

    rows = []
    previous = position = None
    for index, h in enumerate(proposals):
        if h["opportunity"] != previous:
            previous, position = h["opportunity"], index + 1
        summary = pilot_summary(s, "discovery", h["id"])
        rows.append(_row(s["discovery"], h, position, summary))
    # Report order breaks display ties only. Equal lower bounds share a rank.
    rows.sort(key=lambda row: (bool(row["blocked"]), -row["priority"]))
    last = None
    for index, row in enumerate(rows):
        if row["blocked"]:
            continue
        if last is None or row["priority"] != last["priority"]:
            row["rank"] = index + 1
        else:
            row["rank"] = last["rank"]
        last = row
    return rows
