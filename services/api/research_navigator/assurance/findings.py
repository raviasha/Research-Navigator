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


# Production edits use an allow-list. PROTECTED above stays frozen for the M7
# benchmark copy protocol, whose edited copies never become signed candidates.
UI_LABEL = re.compile(
    r"\[(?:Copy link|Copy code|Show more|Edit citation|Expand details|View sources|"
    r"Regenerate response)\]",
    re.IGNORECASE,
)
_LITERAL = re.compile(QUOTED + r"|(?<!\w)'[^'\n]+'(?!\w)")
_HOOK = re.compile(
    r"^(?:imagine (?:a |the )?world\b|picture (?:this|a world)\b|"
    r"let['’]s (?:dive|delve|explore|unpack)\b|buckle up\b)[^.!?\n]{0,140}[.!?]",
    re.IGNORECASE,
)
_CONTRAST = re.compile(
    r"^(?:this is|it is|it['’]s|we are|we['’]re) not (?:just |merely |simply )?"
    r"[^.!?\n]{1,100}?,?\s+but\s+(?:a |an |the )?"
    r"(?:revolution|transformation|paradigm shift|game[- ]changer|breakthrough)\b[^.!?\n]{0,60}[.!?]",
    re.IGNORECASE,
)
# Only remove a self-contained editorial lead when the rest of the claim
# stands alone. Negation in a scientific statement is never a style edit.
_SLOGAN = re.compile(
    r"(?:this is|it is|it['’]s) not (?:just |merely |simply )?(?:a |an )?"
    r"(?:change|shift|step|improvement|advance),? but (?:a |an )?"
    r"(?:revolution|transformation|paradigm shift|game[- ]changer|breakthrough)[.!]",
    re.IGNORECASE,
)


def unquoted(text):
    """Mask literals without moving offsets into reviewer-visible prose."""
    return _LITERAL.sub(lambda m: " " * len(m.group()), text)


def style_spans(text):
    """Yield the exact target, explanation and a conservative permission to delete."""
    visible = unquoted(text)
    for m in UI_LABEL.finditer(visible):
        left, right = text[: m.start()], text[m.end() :]
        embedded = left[-1:].isalnum() and right[:1].isalnum()
        yield m.group(), "Review the pasted interface label.", not embedded
    hook = _HOOK.match(visible)
    match = hook or _CONTRAST.match(visible)
    if match:
        before = text[: match.end()]
        # Never delete measured facts or qualified claims hidden inside a hook.
        removable = bool(
            _SLOGAN.fullmatch(before)
            or re.fullmatch(
                r"(?:picture this|buckle up|imagine a world (?:of|with) [\w -]{1,60})[.!]",
                before,
                re.IGNORECASE,
            )
            and not PROTECTED.search(before)
        )
        reason = "Review the imperative opening." if hook else "Review the formulaic contrast."
        yield before, reason, removable


def safe_style_edit(text, patch):
    if patch.after or text.count(patch.before) != 1:
        return False
    left, _, right = text.partition(patch.before)
    if left[-1:].isalnum() and right[:1].isalnum():
        return False
    return any(
        safe and span == patch.before.strip() and text.count(span) == 1
        for span, _, safe in style_spans(text)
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
    if finding["auditor"] == "style" and not safe_style_edit(old, patch):
        raise ValueError("Style edit touches a protected span")
    claim["text"] = new
    result["text"] = "\n".join(c["text"] for c in result["claims"])
    return result
