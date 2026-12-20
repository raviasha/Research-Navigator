"""T40. A reported omission alone does not establish an opportunity."""

from .graph import check

GUIDANCE = (
    " Focus on refining a researcher's prediction. A missing statistic or unsearched literature "
    "alone is insufficient. Identify a consequential unresolved comparison within these passages, "
    "why the evidence leaves it open and how a matched observation would distinguish alternatives. "
    "If justified, give one gap and one gap_evidence entry with relevant claims from both papers, "
    "the reviewed scope and the precise missing comparison. Otherwise state the evidence limit and abstain "
    "from inventing a gap. For a hypothesis predicting A exceeds B, explicitly refute it if A is at most B. "
    "Reverse this for a lower prediction. For a null, specify a difference that refutes it. "
    "Repeat the same endpoint verbatim in the hypothesis and test. State the controls in the test."
)

OPPOSITE = {"higher": "at_most", "lower": "at_least", "equal": "different"}


def inspect(d, ps, design, gap=0, hypothesis=0, test=0):
    design = design if isinstance(design, dict) else {}
    reasons = []

    def require(ok, message):
        if not ok:
            reasons.append(message)

    def item(field, index):
        return d.get(field, [])[index] if 0 <= index < len(d.get(field, [])) else ""

    kind = design.get("kind")
    require(
        kind == "opportunity",
        "Explain why the comparison remains open and consequential within this corpus.",
    )
    link = item("gap_evidence", gap) or {}
    ids = link.get("support", []) + link.get("against", [])
    papers = {p["id"]: p["source_id"] for p in ps}
    cited = {
        c["passage_id"]
        for c in d.get("claims", [])
        if c.get("source_id") and papers.get(c.get("passage_id")) == c["source_id"]
    }
    require(
        item("gaps", gap).strip()
        and link.get("scope", "").strip()
        and link.get("missing", "").strip()
        and link.get("support")
        and len(ids) == len(set(ids))
        and set(ids) <= cited
        and len({papers[i] for i in ids}) >= 2,
        "Link a scoped gap to cited claims from two different papers.",
    )
    h, t = item("hypotheses", hypothesis), item("tests", test)

    def includes(value, s):
        return (
            isinstance(value, str)
            and bool(value.strip())
            and value.strip().casefold() in s.casefold()
        )

    require(
        includes(design.get("outcome"), h) and includes(design.get("outcome"), t),
        "Identify the same measurable endpoint in prediction and test.",
    )
    require(includes(design.get("controls"), t), "Quote the shared controls from the test.")
    require(
        includes(design.get("failure"), t), "Quote the refuting condition from the proposed test."
    )
    direction = design.get("prediction")
    require(
        isinstance(direction, str)
        and direction in OPPOSITE
        and OPPOSITE[direction] == design.get("refutation"),
        "The refuting outcome must contradict the prediction using the same comparator order.",
    )
    require(
        design.get("aligned") is True,
        "Check the same methods, population and conditions in both statements.",
    )
    return {
        "eligible": not reasons,
        "kind": kind if kind in ("opportunity", "missing", "answered") else "uncertain",
        "holds": reasons,
    }


def confirm(draft, ps, p):
    design = p.get("design")
    report = inspect(draft, ps, design, p["gap"], p["hypothesis"], p["test"])
    check(report["eligible"], " ".join(report["holds"]))
    return {
        k: design[k]
        for k in ("kind", "outcome", "controls", "prediction", "refutation", "failure", "aligned")
    }
