"""M6 · R03, R08–R09. Qualitative, contingent decisions for the three §6 hypotheses."""


def plan(rows, rubric, evidence):
    leader = max((r["score"] for r in rows if not r["held"]), default=0)
    choices = []
    for row in rows:
        key = row["id"]
        criterion, cost, ready, yes, no = {
            "H1": (
                "benchmark",
                "Manual counting · cost unknown",
                "Needs a screening rule",
                "Compare conditional and always-on filtering with a fixed model.",
                "Narrow the scope or locate more suitable public data.",
            ),
            "H2": (
                "feasibility",
                "Local CPU · five passes · 10 s stop",
                "Development sample available",
                "Compare H1 and H3 costs before committing. Plan a paired comparison of caps on fresh cases.",
                "Repeat if timing is uncertain. For missing coverage seek a suitable benchmark or reconsider H1.",
            ),
            "H3": (
                "contribution",
                "Manual review · cost unknown",
                "Needs published settings",
                "Replicate only if a reference result could change the indexing choice.",
                "Document preprocessing differences and deprioritise replication.",
            ),
        }[key]
        if row["custom"]:
            criterion, cost, ready, yes, no = (
                "feasibility",
                "Unmeasured",
                "Manual review needed",
                row["yes"],
                row["no"],
            )
        low = row["score"] - row["terms"][criterion]["points"]
        high = low + rubric[criterion] * (0.5 if key == "H2" and not row["custom"] else 1)
        gap = max(0, leader - row["score"])
        can_change = high >= leader and (
            gap > 0
            or any(
                low <= r["score"] < high or low < r["score"] <= high for r in rows if r["id"] != key
            )
        )
        check = row["next"]
        if key == "H2" and evidence:
            check = yes if evidence["rating"] else no
            ready = f"{evidence['cap']} words reviewed · {evidence['reason']}"
        if row["held"]:
            ready = "On hold · verify " + ", ".join(row["held"])
            check = no
        # Cost breaks ties only where the local check is available and no estimate is invented.
        priority = (
            bool(row["held"]),
            not can_change,
            key != "H2" or row["custom"] or bool(evidence),
            -row["score"],
        )
        choices.append(
            (
                priority,
                {
                    "id": key,
                    "criterion": criterion,
                    "low": round(low, 9),
                    "high": round(high, 9),
                    "cost": cost,
                    "readiness": ready,
                    "check": check,
                    "yes": yes,
                    "no": no,
                    "gap": round(gap, 9),
                    "impact": "Can change the lead"
                    if can_change
                    else "Unlikely to change the lead",
                },
            )
        )
    return [choice for _, choice in sorted(choices, key=lambda item: item[0])]
