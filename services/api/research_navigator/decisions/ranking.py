"""M6 · R01–R03. Illustrative reviewer inputs from §6, never LLM scores."""

from decimal import Decimal
from math import isfinite

DEFAULTS = {
    "novelty": 25,
    "significance": 20,
    "unresolved": 15,
    "benchmark": 15,
    "feasibility": 15,
    "contribution": 10,
}
PREREQUISITES = ("benchmark", "feasibility", "contribution")
ANCHORS = {
    "H1": "Wu et al. · Table 4",
    "H2": "Hu et al. · PDF p. 13",
    "H3": "Wu et al. · Table 9",
}
PROFILES = {
    "H1": {
        "title": "Conditional date filtering",
        "hypothesis": "Use a date filter only for explicit ranges instead of always using an 8B model’s inferred range.",
        "population": "Temporal questions",
        "support": "GPT-4o reaches 65.4% versus 63.9% without expansion.",
        "contrary": "Llama 3.1 8B reaches 62.4% on the unexpanded key. The direction varies by setting.",
        "question": "How many questions have unambiguous date ranges?",
        "assumption": "A prespecified rule can recognise explicit dates consistently.",
        "next": "Count explicit ranges and review borderline cases before fixing the model.",
    },
    "H2": {
        "title": "Index assistant replies",
        "hypothesis": "At equal index budgets, mix replies with user messages to improve retrieval over user messages alone.",
        "population": "Assistant questions",
        "support": "Hu attributes missed evidence to omitted replies.",
        "contrary": "A fixed budget displaces user words. Equal storage benefit is untested in the cited passage.",
        "question": "Will a paired retrieval pass fit the budget? Does the benefit depend on the word cap?",
        "assumption": "The pilot equalises regex words. Model-token equality remains open.",
        "next": "Check roles, references and paired word counts, then measure local cost.",
    },
    "H3": {
        "title": "Add user facts to BM25",
        "hypothesis": "Adding user facts to raw session text improves BM25 retrieval over raw text alone.",
        "population": "LongMemEval sessions",
        "support": "Table 9 reports 63.4% with raw sessions and 68.3% with facts.",
        "contrary": "A result under the original preprocessing leaves transfer to other settings uncertain.",
        "question": "Can the original fact extraction and preprocessing be reproduced?",
        "assumption": "Reference settings are available for a faithful replication.",
        "next": "Check the published settings and whether repeating the comparison would change a decision.",
    },
}


def text(value, field="reason", limit=1000):
    if not isinstance(value, str) or not value.strip() or len(value) > limit:
        raise ValueError(f"Enter a {field} of 1 to {limit} characters.")
    return value.strip()


def weights(rubric):
    if not isinstance(rubric, dict) or set(rubric) != set(DEFAULTS):
        raise ValueError("Use the six named criteria.")
    if any(
        type(v) not in (int, float) or not 0 <= v <= 100 or Decimal(str(v)).as_tuple().exponent < -6
        for v in rubric.values()
    ):
        raise ValueError("Weights range from 0 to 100, up to six decimal places.")
    if sum(Decimal(str(v)) for v in rubric.values()) != 100:
        raise ValueError("Criterion weights must add to 100.")
    return {key: rubric[key] for key in DEFAULTS}


def term(rating, factor, reason, evidence):
    if rating is not None and (type(rating) is not int or rating not in (0, 1, 2)):
        raise ValueError("Use 0, 1, 2 or unknown.")
    if (
        type(factor) not in (int, float)
        or factor not in (0, 0.5, 1)
        or (rating is None) != (factor == 0)
    ):
        raise ValueError("Use missing evidence only for unknown ratings.")
    return {
        "rating": rating,
        "factor": factor,
        "reason": text(reason),
        "evidence": text(evidence, "source locator"),
    }


def examples():
    grades = {}
    for key, anchor in ANCHORS.items():
        replicate = key == "H3"
        grades[key] = {
            "novelty": term(0, 1, "Direct prior test in this reviewed comparison.", anchor)
            if replicate
            else term(
                1,
                0.5,
                "Changes one condition within the two-paper example. No exhaustive search.",
                anchor,
            ),
            "significance": term(2, 1, PROFILES[key]["support"], anchor),
            "unresolved": term(2 if key == "H1" else 1, 0.5, PROFILES[key]["contrary"], anchor),
            "benchmark": term(
                2,
                1,
                "Question types, dates, roles and reference IDs are documented. Check usable counts.",
                "LongMemEval-S cleaned · data dictionary",
            ),
            "feasibility": term(
                None, 0, "Local costs still need review.", "§6 · pre-pilot baseline"
            ),
            "contribution": term(
                1 if replicate else 2,
                0.5,
                "Replication checks reproducibility."
                if replicate
                else "A paired comparison can isolate this choice.",
                "§6 · " + key + " comparison",
            ),
        }
    return grades


def timing(outcome, budget_ms):
    """Compute the proposed term from the projection alone. A study budget is out of scope."""
    low, high = outcome.get("low"), outcome.get("high")
    if type(budget_ms) is not int or not 1 <= budget_ms <= 60_000:
        raise ValueError("Budget must be between 1 and 60,000 ms.")
    rating, reason = None, "Timing missing or invalid. Repeat under controlled load."
    if all(type(v) in (int, float) and isfinite(v) for v in [low, high]) and 0 < low <= high:
        reserve = Decimal(budget_ms) * Decimal("0.8")
        if Decimal(str(high)) <= reserve:
            rating, reason = 2, "All five projections fit with the 20% reserve."
        elif low > budget_ms:
            reason = "All projections exceed budget. Review alternatives and verify the hard limit."
        elif high <= budget_ms and Decimal(str(low)) > reserve:
            rating, reason = 1, "All projections fit with limited reserve."
        else:
            reason = "Timing straddles a threshold. Repeat under controlled load."
    return {"rating": rating, "factor": 0.5 if rating else 0, "reason": reason}


def rank(grades, rubric, previous=(), bindings=None):
    """Rank once from the saved terms, before display rounding. Replace, never add, timing."""
    w = {k: Decimal(str(v)) for k, v in weights(rubric).items()}
    old = {r["id"]: r for r in previous}
    rows = []
    for key, profile in PROFILES.items():
        terms, total = {}, Decimal(0)
        for criterion, weight in w.items():
            t = grades[key][criterion]
            value = term(t["rating"], t["factor"], t["reason"], t["evidence"])
            points = weight * (value["rating"] or 0) / 2 * Decimal(str(value["factor"]))
            terms[criterion] = {**value, "points": float(points)}
            total += points
        held = [c for c in PREREQUISITES if terms[c]["rating"] == 0 and terms[c]["factor"] == 1]
        pending = [c for c in PREREQUISITES if terms[c]["rating"] is None]
        status = "hold" if held else "provisional" if pending else "prioritised"
        prior = old.get(key, {})
        binding = bindings.get(key) if bindings is not None else prior.get("binding")
        custom = bool(binding and binding.get("profile"))
        details = (
            binding["profile"]
            if custom
            else {**profile, "anchor": ANCHORS[key], "outcome": "Session Recall@5"}
        )
        rows.append(
            dict(
                id=key,
                binding=binding,
                custom=custom,
                **details,
                terms=terms,
                score=total,
                status=status,
                pending=pending,
                held=held,
                previous_rank=prior.get("rank"),
                delta=float(total - Decimal(str(prior.get("score", total)))),
                sensitivity=[],
            )
        )
    rows.sort(key=lambda r: -r["score"])
    for row in rows:
        row["rank"] = 1 + sum(r["score"] > row["score"] for r in rows)
        # A one-step change must strictly reverse the order. Merely reaching a tie is different.
        for other in rows:
            gap = other["score"] - row["score"]
            if not gap:
                continue
            direction = 1 if gap > 0 else -1
            for c, t in row["terms"].items():
                if t["rating"] is None or not 0 <= t["rating"] + direction <= 2:
                    continue
                step = w[c] * Decimal(str(t["factor"])) / 2
                if step > abs(gap):
                    row["sensitivity"].append(
                        {
                            "criterion": c,
                            "rating": t["rating"] + direction,
                            "score": float(row["score"] + step * direction),
                            "reverses": other["id"],
                        }
                    )
    for row in rows:
        row["score"] = float(row["score"])
    return rows
