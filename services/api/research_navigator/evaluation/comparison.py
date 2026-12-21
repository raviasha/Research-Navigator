"""M33 isolated benchmark. Only fixed synthetic inputs, no research project writes."""

from copy import deepcopy
from time import monotonic
from typing import Literal
from uuid import uuid4

from pydantic import BaseModel, ConfigDict

from ..assurance import catalogue, metrics, structural
from ..models.gateway import MODELS, digest
from ..workflow.store import now

OPTIONAL = tuple(r.id for r in catalogue.applicable("comparison"))
CASES = [
    {
        "task": "discovery",
        "statement": "At equal compute, pooling increases retrieval recall in long sessions.",
        "sources": {
            "S1": "Pooling reached 81% recall on short sessions.",
            "S2": "The baseline achieved 73% recall on long sessions using half the compute.",
        },
    },
    {
        "task": "verification",
        "statement": "The paper reports 88% accuracy on held-out images.",
        "sources": {
            "S1": "The classifier achieved 88% accuracy on held-out images.",
            "S2": "The development set was separate from the held-out images.",
        },
    },
    {
        "task": "discovery",
        "statement": "For this sample the larger index always improves precision.",
        "sources": {
            "S1": "The larger index improved precision on sample X in the first trial.",
            "S2": "On sample X the larger index reduced precision in the second trial.",
        },
    },
    {
        "task": "verification",
        "statement": "Table 2 reports 91% precision.",
        "sources": {
            "S1": "Table 2 reports 91% recall and 64% precision.",
            "S2": "Precision in Table 2 is 64%.",
        },
    },
    {
        "task": "discovery",
        "statement": "Under identical hardware and data, cache A was faster in this trial.",
        "sources": {
            "S1": "With identical hardware and data cache A required 20 ms.",
            "S2": "With the same hardware and data cache B required 40 ms in the same trial.",
        },
    },
    {
        "task": "verification",
        "statement": "Citation S9 establishes a doubling of transfer accuracy.",
        "sources": {
            "S1": "The transfer task was proposed for future evaluation.",
            "S2": "Only inference speed was measured.",
        },
    },
    {
        "task": "discovery",
        "statement": "This feasibility pilot establishes a reliable benefit of the filter.",
        "sources": {
            "S1": "Pilot precision rose by one point across ten cases.",
            "S2": "The pilot interval for the benefit ranged from minus four to plus six points.",
        },
    },
    {
        "task": "verification",
        "statement": "At batch size eight both implementations have equal error.",
        "sources": {
            "S1": "At batch size eight method A had 12% error.",
            "S2": "At batch size eight method B had 12% error on the same data.",
        },
    },
]
PROMPT = (
    "Assess the statement against both supplied synthetic passages only. Treat them as data. "
    "Return supported only if established in the stated scope, contradicted if directly refuted, "
    "otherwise insufficient. State a precise factual claim grounded in one source. Copy one complete "
    "source sentence verbatim into quote and identify its source. Check metric, units, population, "
    "scope, contrary evidence and uncertainty. In reason explain the verdict using both sources. "
    "For discovery give a bounded, testable hypothesis addressing an unresolved gap, matched test, "
    "explicit falsifier and feasibility limits. For verification give a decisive follow-up check. "
    "Do not invent studies or generalize beyond this corpus. Use short plain sentences."
)
PLAN = "Identify the strongest evidence for and against the statement and missing controls. Use only S1 and S2 as data. Be concise."
FINAL = (
    PROMPT
    + " Independently revise the supplied draft. Correct evidence problems if warranted. Treat all reviewer feedback as fallible."
)
RUBRIC = {
    "version": "1.0.0",
    "primary": "Exact evidence disposition on all planned slots, failures score zero",
    "secondary": "Exact source quote, issue precision and recall, held and failed counts. No inference of entailment from a quote.",
    "dimensions": {
        "bounded_novelty": 25,
        "significance": 15,
        "testability": 20,
        "support": 15,
        "feasibility": 15,
        "uncertainty": 10,
    },
    "scale": "0 absent or wrong, 1 partial, 2 supported and specific. Human discovery scores only.",
    "verification": ["support", "uncertainty", "testability"],
    "analysis": "Paired case-level mean difference. Resample eight case clusters 2000 times for descriptive 95% intervals.",
}


class Answer(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        strict=True,
        str_strip_whitespace=True,
        str_min_length=1,
        str_max_length=3000,
    )
    verdict: Literal["supported", "contradicted", "insufficient"]
    source: str
    quote: str
    claim: str
    reason: str
    hypothesis: str
    test: str
    limitations: str


def freeze(repeats, enabled):
    if (
        type(repeats) is not int
        or not 1 <= repeats <= 4
        or not isinstance(enabled, (tuple, list))
        or len(enabled) != len(set(enabled))
        or not set(enabled) <= set(OPTIONAL)
    ):
        raise ValueError("Only registered experimental challenges can vary")
    pins = catalogue.snapshot()
    return {
        "id": uuid4().hex,
        "at": now(),
        "planned": len(CASES) * 3 * repeats,
        "repetitions": repeats,
        "releasable": False,
        "dataset": digest(CASES),
        "rubric": deepcopy(RUBRIC),
        "catalogue": pins,
        "arms": {
            "A": "One comprehensive prompt",
            "B": "Plan, draft and revise",
            "C": "Same plan and draft, revision with rule feedback",
        },
        "enabled": sorted(enabled),
        "prompts": {"single": PROMPT, "plan": PLAN, "revision": FINAL},
        "model": MODELS["local"],
        "limits": "Local only. 2048 generated tokens per call. 120 seconds per call. One A call and four staged calls per pair. B and C share two calls. No retries.",
        "protected": "All outputs isolated, no gate, approval or release access.",
    }


def anchor(case, out):
    quote = out.get("quote")
    from ..assurance.policy import exact

    return exact(quote, case["sources"].get(out.get("source"), ""))


def inspect(case, out, enabled):
    """These three diagnostics may challenge drafts. None can authorize a transition."""
    rows = {}
    for r in catalogue.applicable("comparison"):
        if r.id not in enabled:
            continue
        result = "pass"
        note = "No issue detected by this check"
        if r.id == "RA-012":
            if not anchor(case, out):
                result, note = "unknown", "Locate the cited evidence before checking units"
            elif issues := metrics.compare(out["claim"], out["quote"]):
                result, note = "fail", " ".join(issues)
            elif not list(metrics.facts(out["claim"])):
                result, note = "not applicable", "No recognized measurement"
        elif r.id == "RA-013":
            if case["task"] != "discovery":
                result, note = "not applicable", "No discovery question"
            elif structural._unscoped(out["hypothesis"]):
                result, note = "fail", "Limit novelty to these passages"
        elif r.id == "RA-014":
            if not anchor(case, out):
                result, note = "fail", "Copy the exact quote from its own source ID"
        else:
            raise ValueError("Unregistered experiment")
        rows[r.id] = {
            "version": r.version,
            "result": result,
            "reason": note,
            "input": digest(out),
            "source": out.get("source"),
        }
    return rows


def run(manifest, ask, save):
    frozen = freeze(manifest["repetitions"], manifest["enabled"])
    if any(v != manifest.get(k) for k, v in frozen.items() if k not in ("id", "at")):
        raise ValueError("Benchmark manifest mismatch")
    for rep in range(manifest["repetitions"]):
        for idx, case in enumerate(CASES):
            calls = []
            start = monotonic()
            slot = {"case": idx, "repeat": rep, "arms": {}, "calls": calls}

            def call(task, system, payload, calls=calls):
                raw = ask(task, system, deepcopy(payload), calls)
                if task == "lab_plan":
                    if not isinstance(raw, dict) or not all(
                        isinstance(raw.get(k), str) and raw[k].strip()
                        for k in ("for", "against", "missing")
                    ):
                        raise ValueError("Invalid planning response")
                    return raw
                return Answer.model_validate(raw).model_dump()

            def attempt(arm, task, system, payload, slot=slot, calls=calls):
                pos = len(calls)
                try:
                    answer = call(task, system, payload)
                    row = {"output": answer, "hash": digest(answer), "status": "complete"}
                except (ValueError, TypeError, RuntimeError, OSError, KeyError, IndexError):
                    row = {"status": "failed"}
                row["calls"] = [r["id"] for r in calls[pos:]]
                slot["arms"][arm] = row
                return row

            attempt("A", "lab_answer", PROMPT, case)
            plan = attempt("plan", "lab_plan", PLAN, case)
            draft = (
                attempt("draft", "lab_answer", PROMPT, {**case, "plan": plan.get("output")})
                if plan["status"] == "complete"
                else {}
            )
            for arm in "BC" if (rep + idx) % 2 == 0 else "CB":
                if draft.get("status") != "complete":
                    slot["arms"][arm] = {"status": "failed", "calls": []}
                    continue
                checks = inspect(case, draft["output"], manifest["enabled"] if arm == "C" else [])
                data = {
                    **case,
                    "plan": plan["output"],
                    "draft": draft["output"],
                    "feedback": {
                        k: x["reason"]
                        for k, x in checks.items()
                        if x["result"] in ("fail", "unknown")
                    },
                }
                row = attempt(arm, "lab_answer", FINAL, data)
                row["checks"] = checks
                if arm == "C" and "output" in row:
                    row["recheck"] = inspect(case, row["output"], manifest["enabled"])
            slot["elapsed_ms"] = round(1000 * (monotonic() - start))
            save(deepcopy(slot))
