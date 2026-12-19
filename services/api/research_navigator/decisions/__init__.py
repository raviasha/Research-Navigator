"""M6 · R01–R09. Project membership, reviewer authority and expected revision are
checked by the workflow service before entering this state machine.
"""

import re
from copy import deepcopy

from . import pilot
from .pilot import execute as execute
from .planner import plan
from .ranking import ANCHORS, DEFAULTS, examples, rank, term, text, timing, weights

PROFILE = {
    "title",
    "population",
    "outcome",
    "assumption",
    "contrary",
    "question",
    "next",
    "yes",
    "no",
}
LINK = {"candidate", "claim", "draft", "reason"}
FIELDS = {
    "bind": LINK | PROFILE | {"index"},
    "link": LINK,
    "review": {"reason"},
    "rubric": {"rubric", "reason"},
    "grade": {"candidate", "criterion", "rating", "factor", "evidence", "reason"},
    "propose": {"cap", "budget_ms", "replication"},
    "cancel": set(),
    "authorise": {"proposal"},
    "decline": {"reason"},
    "withhold": {"attempt", "reason"},
    "admit": {"attempt", "reason"},
    "import": {"receipt"},
}


def _bundle(
    grades, rubric, actor, reason, previous=None, reviewed=False, evidence=None, bindings=None
):
    rows = rank(grades, rubric, previous["ranking"] if previous else (), bindings)
    return {
        "id": pilot.identifier(),
        "parent": previous["id"] if previous else None,
        "actor": actor,
        "at": pilot.now(),
        "reason": reason,
        "reviewed": reviewed,
        "rubric": rubric,
        "evidence": evidence,
        "ranking": rows,
        "roadmap": plan(rows, rubric, evidence),
    }


def initial():
    b = _bundle(examples(), DEFAULTS.copy(), "§6", "Illustrative grades pending source review.")
    return {
        "bundle": b,
        "baseline": b["id"],
        "history": [],
        "proposal": None,
        "running": None,
        "attempts": [],
        "pending": [],
        "resolution": None,
        "decisions": [],
    }


def ready(data):
    return bool(
        data["bundle"]["reviewed"]
        and data["resolution"]
        and not (data["proposal"] or data["pending"] or data["running"])
    )


def grounded(d):
    return all(row["binding"] and row["binding"].get("claim") for row in d["bundle"]["ranking"])


def _profile(p, actor, rows):
    key, draft = p["candidate"], p["draft"]
    if key not in tuple(ANCHORS) or not draft or draft.get("abstained"):
        raise ValueError("Select a current, supported synthesis claim.")
    claim = next((c for c in draft["claims"] if c["id"] == p["claim"]), None)
    if not claim:
        raise ValueError("This claim is no longer in the draft.")
    prior = next(r for r in rows if r["id"] == key)
    link = {
        "claim": deepcopy(claim),
        "reason": p["reason"],
        "actor": actor,
        "at": pilot.now(),
        "draft_hash": pilot.digest(draft),
    }
    if "index" in p:
        index = p["index"]
        if type(index) is not int or not 0 <= index < len(draft["hypotheses"]):
            raise ValueError("Choose a current hypothesis.")
        hypothesis = text(draft["hypotheses"][index], "hypothesis", 4000)
        if any(r["hypothesis"] == hypothesis and r["id"] != key for r in rows):
            raise ValueError("Use a distinct hypothesis for each candidate.")
        profile = {field: text(p[field], field) for field in PROFILE}
        link["profile"] = {
            **profile,
            "hypothesis": hypothesis,
            "support": claim["text"],
            "anchor": f"{claim['source_id']} · {claim['locator']} · {claim['passage_id']}",
        }
    else:
        if prior["custom"]:
            raise ValueError("Map the revised hypothesis again.")
        evidence = (claim["text"] + " " + claim.get("quote", "")).casefold()
        evidence = re.sub(r"(?<=\w)-\r?\n(?=\w)", "", evidence)
        # Wu's tables report fractions. The accompanying review examples express
        # those same entries as percentages. Check whole values in either unit.
        values = set(re.findall(r"(?<![\d.])\d+\.\d+(?!\d)", evidence))
        entries = {
            "H1": (("0.639", "63.9"), ("0.654", "65.4"), ("0.624", "62.4")),
            "H3": (("0.634", "63.4"), ("0.683", "68.3")),
        }
        matches = (
            bool(re.search(r"\bassistant\b", evidence))
            if key == "H2"
            else all(frac in values or pct in values for frac, pct in entries[key])
        )
        if not matches:
            raise ValueError("Check the source against the example or map a different comparison.")
    return link


def _grades(b):
    return {r["id"]: r["terms"] for r in b["ranking"]}


def _revise(d, actor, action, p):
    current = d["bundle"]
    rubric, grades, evidence = current["rubric"], deepcopy(_grades(current)), current["evidence"]
    bindings = {r["id"]: r["binding"] for r in current["ranking"]}
    if action in ("bind", "link"):
        key = p["candidate"]
        link = _profile(p, actor, current["ranking"])
        bindings[key] = link
        if action == "bind":
            grades[key] = {
                c: term(
                    None, 0, "Reassess after replacing the hypothesis.", link["profile"]["anchor"]
                )
                for c in DEFAULTS
            }
            if key == "H2":
                evidence = None
    if action == "grade":
        key, c = p["candidate"], p["criterion"]
        if key not in tuple(ANCHORS) or c not in tuple(DEFAULTS):
            raise ValueError("Unknown hypothesis or criterion.")
        value = term(p["rating"], p["factor"], p["reason"], p["evidence"])
        if key == "H2" and c == "feasibility" and not (bindings[key] or {}).get("profile"):
            if value["rating"] == 0 and value["factor"] == 1:
                evidence = None
            else:
                raise ValueError("Only reviewed timing can earn H2 feasibility points.")
        grades[key][c] = value
    if action == "rubric":
        rubric = weights(p["rubric"])
    if action == "review" and current["reviewed"]:
        raise ValueError("This shortlist is already reviewed.")
    d["history"].append(current)
    d["bundle"] = _bundle(
        grades, rubric, actor, p["reason"], current, action == "review", evidence, bindings
    )
    d["baseline"] = d["bundle"]["id"]
    d["resolution"] = None


def _propose(d, p):
    if any(row["custom"] and row["id"] == "H2" for row in d["bundle"]["ranking"]):
        raise ValueError("The pilot only measures the original H2 comparison.")
    c = pilot.config(p["cap"], p["budget_ms"], d["baseline"])
    if any(
        row.get("config_hash") == pilot.digest(c) and row["status"] != "replay"
        for row in d["attempts"]
    ):
        text(p["replication"], "replication reason")
    if p["replication"] != "":
        text(p["replication"], "replication reason")
    d["proposal"] = {
        "id": pilot.identifier(),
        "config": c,
        "config_hash": pilot.digest(c),
        "replication": p["replication"],
        "parent": d["bundle"]["id"],
    }


def _decide(d, actor, action, p):
    b = d["bundle"]
    decision = {
        "action": action,
        "actor": actor,
        "reason": p["reason"],
        "at": pilot.now(),
        "parent": b["id"],
    }
    if action == "decline":
        d["proposal"] = None
    else:
        if p["attempt"] not in d["pending"]:
            raise ValueError("Select a current, unreviewed measurement.")
        attempt = next(a for a in d["attempts"] if a["id"] == p["attempt"])
        if attempt["parent"] != b["id"] or attempt["config"]["baseline"] != d["baseline"]:
            raise ValueError("The shortlist changed. Rerun on the current comparison.")
        decision["attempt"] = attempt["id"]
        d["pending"].remove(attempt["id"])
        if action == "admit":
            pilot.validate(attempt["receipt"])
            outcome = attempt["receipt"]["result"]
            t = timing(outcome, attempt["config"]["budget_ms"])
            evidence = dict(
                **t,
                cap=outcome["cap"],
                receipt=attempt["id"],
                sha256=attempt["receipt"]["sha256"],
                delta=outcome["delta"],
                budget_ms=attempt["config"]["budget_ms"],
                low=outcome["low"],
                high=outcome["high"],
            )
            grades = deepcopy(_grades(b))
            grades["H2"]["feasibility"] = term(**t, evidence="RN-BM25-1.0 · " + attempt["id"])
            d["history"].append(b)
            d["bundle"] = _bundle(grades, b["rubric"], actor, p["reason"], b, True, evidence)
            decision["child"] = d["bundle"]["id"]
    d["resolution"] = decision
    d["decisions"].append(decision)


def apply(data: dict, action: str, payload: dict, actor: str) -> dict:
    text(actor, "reviewer", 100)
    if not isinstance(action, str) or action not in FIELDS or not isinstance(payload, dict):
        raise ValueError("Unknown shortlist action.")
    p = dict(payload)
    if p.pop("op", action) != action:
        raise ValueError("Inconsistent decision operation.")
    if action == "propose":
        p.setdefault("replication", "")
    if set(p) != FIELDS[action]:
        raise ValueError("Unexpected or missing decision fields.")
    if "reason" in p:
        p["reason"] = text(p["reason"])
    d = deepcopy(data)
    if d["running"]:
        raise ValueError("Wait for the current attempt to finish.")
    if d["pending"] and action not in ("admit", "withhold"):
        raise ValueError("Review the completed measurement before changing the shortlist.")
    if d["proposal"] and action not in ("authorise", "decline", "cancel"):
        raise ValueError("Decide or cancel the current proposal first.")
    if action in ("review", "grade", "rubric", "bind", "link"):
        _revise(d, actor, action, p)
    elif action == "import":
        r = p["receipt"]
        if not isinstance(r, dict):
            raise ValueError("Import a complete JSON receipt.")
        pilot.validate(r)
        if any(a["id"] == r["id"] for a in d["attempts"]):
            raise ValueError("This receipt is already in the history.")
        d["attempts"].append(
            {
                "id": r["id"],
                "status": "replay",
                "receipt": deepcopy(r),
                "actor": actor,
                "at": pilot.now(),
                "config": r["authorisation"]["config"],
            }
        )
    elif not d["bundle"]["reviewed"]:
        raise ValueError("Review the shortlist before a pilot decision.")
    elif action == "propose":
        _propose(d, p)
    elif action == "cancel":
        if not d["proposal"]:
            raise ValueError("No proposal to cancel.")
        d["proposal"] = None
    elif action == "authorise":
        proposal = d["proposal"]
        if (
            not proposal
            or proposal["id"] != p["proposal"]
            or proposal["parent"] != d["bundle"]["id"]
            or pilot.digest(proposal["config"]) != proposal["config_hash"]
        ):
            raise ValueError("Review the current proposal before authorising one attempt.")
        d["running"] = pilot.authorise(
            proposal["config"], actor, proposal["parent"], proposal["replication"]
        )
        d["proposal"] = None
    elif action in ("decline", "withhold", "admit"):
        _decide(d, actor, action, p)
    return d


def complete(data, stage, execution, stale=False):
    """Only the worker completion path may call this, never an action payload."""
    d = deepcopy(data)
    if not stage or stage != d["running"]:
        raise ValueError("Attempt is no longer running.")
    d["running"] = None
    attempt = {**stage, **execution, "finished": pilot.now()}
    if stale or stage["parent"] != d["bundle"]["id"]:
        attempt.update(status="quarantined", error="Inputs changed. Retained for inspection only.")
    elif attempt["status"] == "pending":
        r = attempt["receipt"]
        pilot.validate(r)
        if r["authorisation"] != stage:
            raise ValueError("Mismatched authorisation.")
        term_proposal = timing(r["result"], stage["config"]["budget_ms"])
        # Recompute all scores from the same terms, overwriting any prior feasibility term.
        grades = deepcopy(_grades(d["bundle"]))
        grades["H2"]["feasibility"] = dict(**term_proposal, evidence=stage["id"])
        revised = rank(grades, d["bundle"]["rubric"])
        h2 = next(c for c in revised if c["id"] == "H2")
        attempt["proposal"] = dict(
            **term_proposal,
            score=h2["score"],
            rank=h2["rank"],
            points=h2["terms"]["feasibility"]["points"],
        )
        d["pending"].append(stage["id"])
    else:
        d["resolution"] = None
    d["attempts"].append(attempt)
    return d


def invalidate(data):
    """Retain previous reviews as history when upstream evidence changes."""
    if not data["bundle"]["reviewed"] and not any(
        (r["binding"] or {}).get("claim") for r in data["bundle"]["ranking"]
    ):
        return data
    d = deepcopy(data)
    b = d["bundle"]
    for row in d["attempts"]:
        if row["id"] in d["pending"]:
            row.update(status="quarantined", error="Evidence changed before admissibility review.")
    d.update(pending=[], resolution=None, proposal=None)
    d["history"].append(b)
    d["bundle"] = _bundle(
        _grades(b),
        b["rubric"],
        "Workflow",
        "Source version changed. Review these grades again.",
        b,
        False,
        b["evidence"],
        {
            row["id"]: {"profile": row["binding"]["profile"]} if row["custom"] else None
            for row in b["ranking"]
        },
    )
    d["baseline"] = d["bundle"]["id"]
    return d
