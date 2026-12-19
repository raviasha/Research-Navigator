"""M11 · P01–P03. Closed local pilot catalogue. Store receipts, never uploaded data."""

import csv
import hashlib
import io
import math
import time
from collections import Counter
from decimal import Decimal, InvalidOperation
from statistics import fmean
from uuid import uuid4

from .models.gateway import digest
from .workflow import project
from .workflow.graph import check
from .workflow.store import now

VERSION = "RN-PILOT-1"
MAX_BYTES = 500000
PUBLIC = "figure6"
TITLES = {
    "paired": "Paired outcomes",
    "challenge": "Challenge this claim",
    "classify": "Stratified classification",
    "reproduce": "Figure 6 · published statistics",
    "grid": "Shape separation · independent pilot",
}
LIMITS = {"challenge": 2000, "paired": 2000, "classify": 300}
FIELDS = {"op", "scope", "target", "kind", "confirm", "permitted"}
CSV_FIELDS = {"content", "source", "metric", "minimum", "direction", "margin"}


def _context(s, scope):
    if scope == "discovery":
        from . import discovery

        return discovery.discovery_scope(s), discovery.discovery_targets(s)
    if scope == "manuscript":
        m = s.get("manuscript") or {}
        return digest([m.get("id"), m.get("version")]), {
            c["id"]: c["text"] for c in m.get("claims", [])
        }
    check(scope == "publication", "Choose a current hypothesis, claim or publication.")
    from .reproduction import protocol

    meta = protocol()
    return digest(meta), {PUBLIC: meta["question"]}


def current_runs(s, scope, target):
    runs = [r for r in s.get("pilot_runs", []) if r["scope"] == scope and r["target"] == target]
    if not runs:
        return []
    fingerprint, claims = _context(s, scope)
    return [
        r
        for r in runs
        if target in claims and r["fingerprint"] == fingerprint and r["claim"] == claims[target]
    ]


def pilot_summary(s, scope, target):
    """Only a reviewer can replace a result. Multiple reruns cannot add weight."""
    eligible = {}
    for row in current_runs(s, scope, target):
        if row["status"] == "admitted" and row["kind"] in LIMITS:
            value = row["result"]
            eligible[row["kind"]] = {
                "id": row["id"],
                "title": row["title"],
                "metric": value["metric"],
                "score": value["score"],
                "insufficient": value["verdict"] == "insufficient",
                "feasibility": round(100 * value["complete"] / value["n"], 2),
            }
    results = list(eligible.values())

    def mean(key):
        xs = [t[key] for t in results if t[key] is not None]
        return round(fmean(xs), 2) if xs else None

    return {"results": results, "promise": mean("score"), "feasibility": mean("feasibility")}


def _plans(s):
    from .opportunity import candidates

    report = (s.get("discovery") or {}).get("report")
    if not report:
        return {}
    return {
        h["id"]: {
            "unit": h["population"],
            "baseline": h["comparator"],
            "variant": h["intervention"],
            "metric": h["outcome"],
            "controls": h["condition"],
            "datasets": [report["datasets"][i]["name"] for i in h["dataset_indices"]],
        }
        for h in candidates(report)
        if h["status"] == "open"
    }


def _priority(s):
    from .opportunity import candidates, rank

    proposals = candidates(s["discovery"]["report"])
    return {
        r["id"]: {
            k: r[k]
            for k in (
                "rank",
                "priority",
                "upper",
                "promise",
                "feasibility",
                "opportunity",
                "blocked",
            )
        }
        for r in rank(s, proposals)
    }


def view(s):
    from .reproduction import protocol

    active = {
        r["id"]
        for scope, target in {(r["scope"], r["target"]) for r in s.get("pilot_runs", [])}
        for r in current_runs(s, scope, target)
    }
    meta = protocol()
    answer = {"publication": meta, "hash": digest(meta), "active": sorted(active)}
    if any(
        r["id"] in active and r["scope"] == "publication" and r.get("result")
        for r in s.get("pilot_runs", [])
    ):
        # Only coordinates from the licence-cleared, checksum-pinned public paper.
        from .reproduction import load_points

        try:
            answer["shapes"] = load_points()
        except (ValueError, OSError):
            answer["plot_error"] = "Restore the pinned data to display the graphs."
    answer["plans"] = _plans(s)
    return answer


def _number(x):
    try:
        value = float(x)
    except (ValueError, TypeError, OverflowError):
        raise ValueError("Each measurement must be numeric or blank.") from None
    check(
        math.isfinite(value) and abs(value) <= 1e12,
        "Numeric values must be finite and within ±10¹².",
    )
    return value


def _outcome(x):
    # Preserve decimal equality at the neutral boundary, including negative values.
    try:
        value = Decimal(x)
    except InvalidOperation:
        raise ValueError("Supply decimal outcomes or leave the pair blank.") from None
    check(
        value.is_finite()
        and value.copy_abs() <= Decimal("1e12")
        and value.as_tuple().exponent >= -12,
        "Use finite outcomes within ±10¹² and up to 12 decimal places.",
    )
    return value


def _rows(content, kind):
    # No filenames, input lines or exception payloads in the history.
    reader = csv.reader(io.StringIO(content.lstrip("\ufeff"), newline=""), strict=True)
    columns = next(reader, [])
    if kind == "paired":
        check(columns == ["unit", "baseline", "variant"], "Use the header unit,baseline,variant.")
    else:
        check(
            columns[:2] == ["unit", "label"]
            and 3 <= len(columns) <= 10
            and all(h.strip() for h in columns)
            and len(set(columns)) == len(columns),
            "Use unit,label and 1–8 distinct numeric feature columns.",
        )
    seen = set()
    rows = []
    for row in reader:
        check(
            len(seen) < LIMITS[kind] and len(row) == len(columns),
            "Too many rows or inconsistent columns.",
        )
        key, *cells = (x.strip() for x in row)
        check(key and key not in seen, "Every unit needs a distinct identifier.")
        seen.add(key)
        if not all(cells):
            continue
        if kind == "paired":
            rows.append(tuple(map(_outcome, cells)))
        else:
            check(len(cells[0]) <= 64, "Shorten the class label.")
            rows.append((cells[0], tuple(map(_number, cells[1:])), digest(key)))
    check(seen, "The file contains no observations.")
    return rows, len(seen)


def _classify(rows):
    # A simple, fully local independent test. Learn both predictors on training units only.
    counts = Counter(y for y, _, _ in rows)
    check(
        2 <= len(counts) <= 20 and min(counts.values()) >= 2,
        "Classification needs 2–20 classes with at least two usable units each.",
    )
    check(
        len({x for _, x, _ in rows}) == len(rows),
        "Duplicate feature vectors require a grouped design.",
    )
    # Holding out only one row makes the majority predictor always wrong on a
    # balanced sample. Assign equal class sizes to identical fold schedules.
    k = min(5, min(counts.values()))
    seen = Counter()
    folds = [[] for _ in range(k)]
    for label, features, key in sorted(rows, key=lambda row: row[2]):
        folds[seen[label] % k].append((label, features))
        seen[label] += 1
    scores = []
    for i, holdout in enumerate(folds):
        train = [row for j, fold in enumerate(folds) if j != i for row in fold]
        freq = Counter(y for y, _ in train)
        majority = min(freq, key=lambda c: (-freq[c], c))
        for truth, features in holdout:
            nearest = min(train, key=lambda r: (math.dist(r[1], features), r[1]))[0]
            scores.append((int(majority == truth), int(nearest == truth)))
    return scores, k


def _measure(config, content):
    kind = config["kind"]
    rows, n = _rows(content, "paired" if kind == "challenge" else kind)
    base = {
        "metric": config["metric"],
        "complete": len(rows),
        "n": n,
        "excluded": n - len(rows),
        "score": None,
    }
    if len(rows) < config["minimum"]:
        return dict(
            base,
            verdict="insufficient",
            interpretation="Too few usable units. Collect additional independent data before interpreting direction.",
        )
    if kind == "classify":
        rows, base["folds"] = _classify(rows)
    control, variant = map(fmean, zip(*rows))
    sign = 1 if config["direction"] == "higher" else -1
    margin = Decimal(str(config["margin"]))
    differences = [sign * (b - a) for a, b in rows]
    if kind == "challenge":
        # A universal inequality and a population-average claim have different falsifiers.
        worst = min(differences)
        total = sum(differences)
        below = sum(x <= margin for x in differences)
        remaining = total - max(differences)
        count = len(rows)
        if config["criterion"] == "every":
            verdict = "counterexample" if below else "no counterexample observed"
            note = f"{below} of {count} usable pairs fail the strict improvement threshold. Check that each exception is valid and in scope. A clean sample cannot prove a universal claim."
        else:
            verdict = (
                "sample mean falls short"
                if total <= margin * count
                else "fragile mean"
                if remaining <= margin * (count - 1)
                else "mean survives stress test"
            )
            note = "Remove the single most favourable observation. A threshold reversal indicates sensitivity. Sample means alone cannot establish or refute a population effect."
        return {
            **base,
            "verdict": verdict,
            "interpretation": note,
            "below": below,
            "worst": float(worst),
            "witness_row": differences.index(worst) + 1,
            "mean_gain": float(total / count),
            "stress_mean": float(remaining / (count - 1)),
        }
    wins = sum(x > margin for x in differences)
    losses = sum(x < -margin for x in differences)
    ties = len(rows) - wins - losses
    # Descriptive fraction of practically favourable comparisons, with neutral ties.
    score = round(100 * (wins + ties / 2) / len(rows), 2)
    return dict(
        base,
        baseline=control,
        variant=variant,
        delta=fmean(b - a for a, b in rows),
        wins=wins,
        losses=losses,
        ties=ties,
        score=score,
        verdict="favourable" if wins > losses else "adverse" if losses > wins else "mixed",
        interpretation="Wins exceed the specified margin. Ties earn half credit. Counts describe this sample only. Check the mean change and possible unit dependence.",
    )


def grid_distance(a, b):
    def cells(points):
        return Counter(
            (min(9, max(0, int(x // 10))), min(9, max(0, int(y // 10)))) for x, y in points
        )

    left, right = cells(a), cells(b)
    return round(
        sum(abs(left[k] / len(a) - right[k] / len(b)) for k in left.keys() | right.keys()) / 2, 6
    )


def _published(kind):
    from . import reproduction

    if kind == "reproduce":
        return reproduction.run()
    points = reproduction.load_points()
    seed = points.pop("dino")
    rows = [
        {"dataset": name, "distance": grid_distance(seed, sample)}
        for name, sample in points.items()
    ]
    above = sum(r["distance"] >= 0.25 for r in rows)
    return {
        "metric": "Total variation distance between spatial histograms",
        "n": len(rows),
        "rows": rows,
        "verdict": "measured",
        "above": above,
        "threshold": 0.25,
        "interpretation": f"{above} of {len(rows)} shapes differ from Dino by at least 0.25 on the fixed grid.",
        "limitation": "Exploratory threshold chosen for this check. Grid size and alignment matter. This tests spatial differences, not the paper’s generation algorithm.",
    }


def _config(p):
    kind = p["kind"]
    check(kind in TITLES, "Unsupported pilot protocol.")
    fields = FIELDS | (CSV_FIELDS if kind in LIMITS else {"protocol"})
    if kind == "challenge":
        check(
            p.get("scope") == "manuscript" and p.get("criterion") in ("every", "mean"),
            "Choose the manuscript claim and a testable failure rule.",
        )
        fields = fields | {"scenario", "criterion"}
    check(
        set(p) == fields or set(p) == fields | {"repeat_reason"},
        "Use only the fields in the chosen pilot protocol.",
    )
    check(
        p["confirm"] is True and p["permitted"] is True, "Confirm this exact run and input rights."
    )
    config = {"version": VERSION, "kind": kind, "cost_usd": 0, "timeout_s": 5}
    if kind in LIMITS:
        raw = p["content"]
        check(
            isinstance(raw, str) and 0 < len(raw.encode()) <= MAX_BYTES,
            "Choose a UTF-8 CSV up to 500,000 bytes.",
        )
        check(
            type(p["minimum"]) is int and 3 <= p["minimum"] <= LIMITS[kind],
            "Choose a minimum within the supported range.",
        )
        check(
            p["direction"] in ("higher", "lower")
            and type(p["margin"]) in (int, float)
            and _number(p["margin"]) >= 0,
            "Choose the direction and nonnegative margin.",
        )
        metric = project.text(p["metric"], "Metric", 100)
        if kind == "classify":
            check(
                (metric, p["direction"], p["margin"]) == ("Accuracy", "higher", 0),
                "Use the fixed accuracy protocol.",
            )
        config.update(
            method="RN-Stratified-1NN-1" if kind == "classify" else "RN-Paired-Decimal-1",
            sha256=hashlib.sha256(raw.encode()).hexdigest(),
            source=project.text(p["source"], "Sample origin", 240),
            metric=metric,
            direction=p["direction"],
            margin=p["margin"],
            minimum=p["minimum"],
        )
        if kind == "challenge":
            config.update(
                method="RN-Counterexample-1",
                criterion=p["criterion"],
                scenario=project.text(p["scenario"], "In-scope stress condition", 600),
            )
    else:
        from .reproduction import protocol

        published = protocol()
        check(
            p["protocol"] == digest(published),
            "Review the current pinned publication before authorising.",
        )
        config.update(publication=published)
        if kind == "grid":
            config.update(
                method="10×10 equal bins on [0,100]², overflow clipped to edge bins. Half L1 distance to Dino for each other group.",
                threshold=0.25,
            )
    return config


def apply(s, actor, p):
    project.reviewer(actor)
    check(
        "gateC" not in s["approvals"],
        "Open an unsigned project. Signed recommendations stay unchanged.",
    )
    check(
        not s.get("running")
        and not (s.get("manuscript") or {}).get("running")
        and not s.get("decisions", {}).get("running")
        and (s.get("benchmark") or {}).get("status") != "running",
        "Wait for the current operation before running a check.",
    )
    records = s.setdefault("pilot_runs", [])
    op = p["op"]
    if op in ("admit", "withhold"):
        check(set(p) == {"op", "id", "reason"}, "A decision needs the receipt ID and reason.")
        row = next((r for r in records if r["id"] == p["id"]), None)
        check(row and row["status"] == "pending", "Select an undecided receipt.")
        check(
            row in current_runs(s, row["scope"], row["target"]),
            "Outdated protocol. Keep the old attempt in history.",
        )
        before = _priority(s) if op == "admit" and row["scope"] == "discovery" else None
        row.update(
            status="admitted" if op == "admit" else "withheld",
            decision={
                "actor": actor,
                "at": now(),
                "reason": project.text(p["reason"], "Decision reason", 600),
            },
        )
        if before:
            row["ranking_change"] = {"before": before, "after": _priority(s)}
        return
    check(op == "run", "Choose a pilot operation.")
    config = _config(p)
    scope, target, kind = p["scope"], p["target"], p["kind"]
    check(
        (scope == "publication") == (kind in ("grid", "reproduce")),
        "Use the pinned publication for reproduction or a CSV check for your own claim.",
    )
    fingerprint, claims = _context(s, scope)
    check(target in claims, "Choose a current research target.")
    existing = current_runs(s, scope, target)
    check(
        not any(r["status"] == "pending" and r["kind"] == kind for r in existing),
        "Decide the pending measurement first.",
    )
    if any(r["config"] == config for r in existing):
        check(p.get("repeat_reason"), "An identical attempt exists. Give a reason for replication.")
    reason = (
        project.text(p["repeat_reason"], "Replication reason", 300)
        if p.get("repeat_reason")
        else None
    )
    row = {
        "id": uuid4().hex,
        "scope": scope,
        "target": target,
        "kind": kind,
        "claim": claims[target],
        "title": TITLES[kind],
        "fingerprint": fingerprint,
        "config": config,
        "authorised_by": actor,
        "at": now(),
        "revision": s["revision"],
        "protocol_hash": digest([s["id"], target, claims[target], fingerprint, config]),
        "repeat_reason": reason,
    }
    start = time.monotonic()
    try:
        result = _measure(config, p["content"]) if kind in LIMITS else _published(kind)
        check(time.monotonic() - start <= 5, "Pilot exceeded the five-second limit.")
        row.update(status="pending", result=result, result_hash=digest(result))
    except (ValueError, csv.Error, RuntimeError, OSError, TimeoutError) as error:
        row.update(
            status="failed",
            error=str(error)[:240]
            if isinstance(error, ValueError)
            else "Local measurement failed. Check the input format and pinned files.",
        )
    row.update(elapsed_ms=round(1000 * (time.monotonic() - start), 3), finished=now())
    records.append(row)
