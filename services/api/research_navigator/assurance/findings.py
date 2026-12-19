"""T07–08. Only propose local edits. The workflow saves every accepted revision separately."""

import re
from copy import deepcopy
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class Repair(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")
    before: str = Field(min_length=1, max_length=8000)
    after: str = Field(max_length=8000)


class Issue(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid", str_min_length=1, str_max_length=2000)
    claim_id: str
    category: str
    severity: Literal["critical", "warning"]
    rationale: str
    repair: Repair | None = None


def finding(auditor, claim, category, rationale, severity="critical", repair=None):
    return {
        "auditor": auditor,
        "claim_id": claim.get("id", "section"),
        "category": category,
        "severity": severity,
        "source_id": claim.get("source_id"),
        "passage_id": claim.get("passage_id"),
        "locator": claim.get("locator"),
        "rationale": rationale,
        "repair": repair,
        "disposition": "pending",
        "recheck": "required",
    }


QUOTED = r'"[^"\n]+"|“[^”\n]+”|‘[^’\n]+’'
PROTECTED = re.compile(
    QUOTED + r"|\[(?!Copy link\]|Copy code\]|Show more\]|Edit citation\])[^\]]+\]"
    r"|\([^()]*\b(?:19|20)\d{2}\b[^()]*\)|[-+]?\d+(?:\.\d+)?%?|[<>≥≤≠=¬]"
    r"|\b(?:no|not|never|without|cannot|except|only|unless|although|however|may|might|could|"
    r"but|if|limited|uncertain|Recall@\d+|accuracy|precision|percent(?:age)?|points?)\b",
    re.IGNORECASE,
)


def apply_repair(draft, finding):
    patch = Repair.model_validate(finding["repair"])
    result = deepcopy(draft)
    claims = [c for c in result["claims"] if c["id"] == finding["claim_id"]]
    if len(claims) != 1 or claims[0]["text"].count(patch.before) != 1:
        raise ValueError("Choose a unique existing span on this claim")
    claim = claims[0]
    old = claim["text"]
    new = old.replace(patch.before, patch.after, 1).strip()
    if not new or new == old:
        raise ValueError("A repair must preserve the claim and change the selected span")
    if finding["auditor"] == "style" and PROTECTED.findall(old) != PROTECTED.findall(new):
        raise ValueError("Style edit touches a protected span")
    claim["text"] = new
    result["text"] = "\n".join(c["text"] for c in result["claims"])
    return result
