"""T06. Only typed comparisons of left minus right enter Z3. No expression parser."""

from collections import defaultdict
from copy import deepcopy
from decimal import Decimal
from typing import Literal

import z3
from pydantic import BaseModel, ConfigDict, Field, FiniteFloat, model_validator

SCOPE = (
    "metric",
    "unit",
    "left",
    "right",
    "population",
    "dataset_version",
    "split",
    "cap",
    "protocol",
    "estimate_id",
    "qualifier",
)


class Rule(BaseModel):
    model_config = ConfigDict(
        extra="forbid", strict=True, str_strip_whitespace=True, str_min_length=1, str_max_length=512
    )
    claim_id: str
    passage_id: str
    locator: str | None = None
    metric: str = "unknown"
    unit: str = "unknown"
    left: str = "unknown"
    right: str = "unknown"
    population: str = "unknown"
    dataset_version: str = "unknown"
    split: str = "unknown"
    cap: int | None = Field(default=None, gt=0)
    protocol: str = "unknown"
    estimate_id: str = "unknown"
    qualifier: str = "unknown"
    uncertainty: str = "unknown"
    op: Literal["=", "<", ">", "<=", ">=", "between"]
    value: FiniteFloat
    upper: FiniteFloat | None = None
    lower_closed: bool = True
    upper_closed: bool = True
    rounding: int | None = Field(default=None, ge=0, le=12)
    approved: bool = False
    ambiguous: bool = False

    @model_validator(mode="after")
    def validate_bounds(self):
        if self.op == "between":
            if self.upper is None or self.upper < self.value:
                raise ValueError("Supply ordered interval bounds")
        elif self.upper is not None or not (self.lower_closed and self.upper_closed):
            raise ValueError("Bounds only apply to intervals")
        if self.rounding is not None and self.op != "=":
            raise ValueError("Use explicit interval endpoints for rounded inequalities")
        return self

    def pending(self):
        if not self.approved:
            return "Review the translation before solving"
        if self.ambiguous or self.left.casefold() == self.right.casefold():
            return "Clarify the comparison"
        missing = [
            k
            for k in SCOPE
            if str(getattr(self, k)).casefold()
            in ("none", "unknown", "unclear", "n/a", "unspecified", "?", "missing")
        ]
        if missing:
            return "Clarify " + ", ".join(missing)


def _constraint(rule, x):
    value = Decimal(str(rule.value))
    if rule.rounding is not None:
        # Retain a conservative half-unit interval at the reported decimal place.
        radius = Decimal("0.5").scaleb(-rule.rounding)
        return z3.And(x >= str(value - radius), x <= str(value + radius))
    if rule.op == "between":
        return z3.And(
            x >= str(value) if rule.lower_closed else x > str(value),
            x <= str(rule.upper) if rule.upper_closed else x < str(rule.upper),
        )
    number = z3.RealVal(str(value), ctx=x.ctx)
    return {
        "=": x == number,
        "<=": x <= number,
        ">=": x >= number,
        "<": x < number,
        ">": x > number,
    }[rule.op]


def solve(rules: list) -> dict:
    """Partition reviewed estimates. The caller binds approval to the saved rule revision."""
    grouped = defaultdict(list)
    blockers = []
    groups = []
    for data in rules:
        rule = Rule.model_validate(data)
        reason = rule.pending()
        if reason:
            blockers.append(f"{rule.claim_id} · {reason}")
        else:
            grouped[tuple(getattr(rule, k) for k in SCOPE)].append((rule, data))
    for scope, pairs in grouped.items():
        # Per-request contexts avoid crossing thread boundaries on the API worker pool.
        ctx = z3.Context()
        solver = z3.Solver(ctx=ctx)
        solver.set(timeout=1000)
        x = z3.Real("delta", ctx=ctx)
        for rule, _ in pairs:
            solver.add(_constraint(rule, x))
        state = solver.check()
        status = "consistent" if state == z3.sat else "conflict" if state == z3.unsat else "unknown"
        groups.append(
            {
                "scope": dict(zip(SCOPE, scope)),
                "status": status,
                "rules": [deepcopy(data) for _, data in pairs],
            }
        )
        if status != "consistent":
            ids = ", ".join(r.claim_id for r, _ in pairs)
            blockers.append(f"{ids} · {status}. Review the compared translations")
    status = "not comparable" if len(groups) > 1 else "consistent"
    if not rules:
        status = "no applicable rules"
    if blockers:
        status = "conflict" if any(g["status"] == "conflict" for g in groups) else "unknown"
    return {
        "status": status,
        "groups": groups,
        "blockers": blockers,
        "solver": "Z3 " + z3.get_version_string(),
        "rule_count": len(rules),
    }


def example_rules():
    """PRD §6 measured development results with a separate §5.2 controlled fault."""
    base = {
        "claim_id": "H2-128",
        "passage_id": "PRD-6-128",
        "locator": "PRD §6 · 128 words",
        "metric": "session Recall@5",
        "unit": "percentage points",
        "left": "mixed",
        "right": "user-only",
        "population": "single-session-assistant",
        "dataset_version": "LongMemEval-S cleaned 98d7416",
        "split": "development",
        "cap": 128,
        "protocol": "RN-BM25-1.0",
        "estimate_id": "PRD-6",
        "uncertainty": "not reported",
        "qualifier": "20 development pairs",
        "op": "=",
        "value": 5,
        "approved": False,
    }
    return [
        base,
        {**base, "claim_id": "controlled-error", "op": "<=", "value": 0},
        {
            **base,
            "claim_id": "H2-64",
            "cap": 64,
            "value": -5,
            "passage_id": "PRD-6-64",
            "locator": "PRD §6 · 64 words",
        },
    ]
