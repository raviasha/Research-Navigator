"""M9 W18 R10–R12. Versioned research discovery, separate from admitted papers and H2."""

import json
import re
from collections import Counter
from urllib.parse import urlsplit
from uuid import uuid4

from . import discovery_report, opportunity
from .discovery_sample import inspect_sample
from .models.gateway import digest
from .workflow import project
from .workflow.graph import check
from .workflow.store import now

PROVIDERS = ("ChatGPT", "Claude", "Perplexity", "Other")
DEMO = "Could showing subject suggestions help first-time library visitors find a book?"
FIELDS = {
    "brief": {"idea"},
    "example": set(),
    "import": {"raw", "provider", "permitted", "replace"},
    "resources": {"profile"},
    "select": {"target"},
    "draft": {"question", "fingerprint"},
    "images": {"dataset", "minimum", "content", "confirm", "permitted"},
    "pilot": {"dataset", "minimum", "content", "confirm", "permitted"},
    "admit": {"attempt", "reason"},
    "withhold": {"attempt", "reason"},
    "use": {"question", "fingerprint", "confirm"},
}


def _key(reference):
    # Identity hint only. No request is made and no textual support is inferred.
    ref = reference.strip().rstrip("/")
    for prefix in (
        "https://doi.org/",
        "http://doi.org/",
        "https://dx.doi.org/",
        "http://dx.doi.org/",
        "doi:",
    ):
        if ref.lower().startswith(prefix):
            ref = ref[len(prefix) :].strip()
            break
    return ref.lower() if ref.startswith("10.") else ref


def _library(s, report):
    refs = {}
    for item in project.working_sources(s):
        registry = item.get("check") or {}
        if not item.get("fixture") and item["passages"]:
            for key in ("doi", "url"):
                if item.get(key):
                    refs[_key(item[key])] = {
                        "id": item["id"],
                        "title": item["title"],
                        "version": item["version"],
                        "registry": registry.get("status", "unchecked")
                        if registry.get("source_version") == item["version"]
                        else "unchecked",
                    }
    return {i["id"]: refs[k] for i in report["studies"] if (k := _key(i["reference"])) in refs}


def _feasibility(d, p, attempts):
    admitted = None
    if attempts:
        if not attempts[-1].get("decision"):
            return "pending", "Review the measurement before using it.", None
        admitted = next((t for t in reversed(attempts) if t["decision"]["action"] == "admit"), None)
    if admitted:
        m = admitted["result"]
        count = (
            f"{m['complete']} of {m['rows']} rows have all required fields. Minimum {m['minimum']}."
        )
        if m.get("kind") == "geotiff":
            count = (
                f"{m['complete']} of {m['rows']} GeoTIFFs met the image checks. "
                f"Minimum {m['minimum']}. This covers the sample only."
            )
        return ("screened" if m["outcome"] == "ready" else "hold"), count, admitted
    sets = [d["report"]["datasets"][i] for i in p["dataset_indices"]]
    if not sets or all(t["access"] == "unavailable" for t in sets):
        if p["resources"]["collection"] == "new":
            return "unverified", "Check permission and capacity for new data collection.", None
        return "hold", "Find a permitted dataset before testing an effect.", None
    if not any(t["access"] == "open" for t in sets):
        return (
            "unverified",
            "Obtain permission and verify the data dictionary before testing.",
            None,
        )
    return (
        "unverified",
        "Reported access needs checking. No sample measurement has been admitted.",
        None,
    )


def prompt(s):
    """Render on read. A new private source can restrict an existing public brief."""
    d = s["discovery"]
    idea = "[Insert the idea in your local tool.]" if s["private"] else d["idea"]
    return discovery_report.make_prompt(idea, d["id"])


def _summary(value, limit, fallback):
    """Use a complete opening sentence or label the field for manual review."""
    if len(value) <= limit:
        return value.rstrip(" .?")
    first = re.split(r"(?<=[.!?])\s+", value, maxsplit=1)[0]
    return first.rstrip(" .?") if len(first) <= limit else fallback


def _comparison(p):
    # Protocol-length fields remain intact in the report and the workflow limits.
    subject = _summary(p["population"], 135, "the proposed population")
    lead = re.split(r"(?<=\?)\s+", p["intervention"], maxsplit=1)[0]
    if lead.endswith("?") and len(lead) <= 425:
        question = f"{subject}. {lead}"
        return question, question
    outcome = _summary(p["outcome"], 130, "the specified outcome")
    treatment = _summary(p["intervention"], 145, "the proposed intervention")
    control = _summary(p["comparator"], 145, "the proposed comparator")
    condition = _summary(p["condition"], 120, "under the reported conditions")
    pair = f"between {treatment} and {control} ({condition})"
    return (
        f"For {subject}, does {outcome} differ {pair}?",
        f"For {subject}, {outcome} differs {pair}.",
    )


def _image_profile(ds):
    # Identify a candidate only. The reviewer confirms the sample and the
    # server inspects the raster bytes. A split list is never an image source.
    return bool(
        ds["access"] != "unavailable"
        and not ds["fields"]
        and re.search(
            r"eurosat|geotiff|multispectral|sentinel.?2|satellite", ds["name"], re.IGNORECASE
        )
        and not re.search(r"manifest|split list|spatial split|file list", ds["name"], re.IGNORECASE)
    )


def discovery_scope(s):
    """Selection switches do not sever results. Changed inputs require fresh receipts."""
    d = s.get("discovery") or {}
    return digest([d.get("id"), d.get("hash"), d.get("assessment"), d.get("resources")])


def discovery_targets(s):
    report = (s.get("discovery") or {}).get("report")
    if not report:
        return {}
    return {
        h["id"]: _comparison(h)[1] for h in opportunity.candidates(report) if h["status"] == "open"
    }


def _selection(d):
    rows = opportunity.candidates(d["report"])
    return next((row for row in rows if row["id"] == d.get("selected", "H1")), None)


def analysis(s):
    """Recompute on read and handoff. A source edit must never leave a stale match."""
    d = s.get("discovery")
    if not d or not d.get("report"):
        return None
    r = d["report"]
    p = _selection(d)
    rows = opportunity.rank(s, opportunity.candidates(r))
    library = _library(s, r)
    matched = {}
    if "gateA" in s["approvals"]:
        matched = {
            k: {field: v[field] for field in ("id", "title", "version")} for k, v in library.items()
        }
    counts = Counter(i["relation"] for i in r["studies"])
    overview = {
        "ranking": rows,
        "workflow_limits": opportunity.workflow_limits(d),
        "selected": p["id"] if p else None,
        "proposal": p,
        "counts": dict(counts),
        "matched": matched,
        "library": library,
    }
    if not p:
        return {**overview, "status": "hold", "fingerprint": discovery_scope(s), "adopted": False}
    target = p["id"]
    selected = next(row for row in rows if row["id"] == target)
    attempts = opportunity.attempts(d, target)
    status, finding, trial = _feasibility(d, p, attempts)
    dataset = r["datasets"][trial["dataset"]] if trial else None
    effect, hypothesis = _comparison(p)
    question = effect
    image_check = trial and trial["result"].get("kind") == "geotiff"
    resource_hold = status not in ("pending", "hold") and bool(selected["blocked"])
    if resource_hold:
        status = "hold"
        finding = " ".join(selected["blocked"])
        next_step = "Review data quality, estimated requirements and available resources."
    elif status == "hold":
        unit = "usable GeoTIFF images" if image_check else "complete records"
        need = f"at least {trial['result']['minimum']} {unit}" if trial else "usable observations"
        subject = _summary(p["population"], 135, "the proposed population")
        question = f"Can a permitted dataset provide {need} for {subject}?"
        next_step = "Check the exclusions or obtain a new sample. Defer the effect comparison."
    elif status == "screened":
        name = _summary(dataset["name"], 155, "the screened dataset")
        question = f"Dataset — {name}. {effect}"
        hypothesis = f"Dataset — {name}. {hypothesis}"
        next_step = (
            "Verify class coverage, split assignment, geographic separation and cue visibility."
            if image_check
            else "Verify how participants, comparison groups and the outcome are defined, then review the proposed test."
        )
    elif status == "pending":
        next_step = "Review this sample before changing the proposed study."
    else:
        next_step = "Verify access, compare data definitions and check a permitted sample."
    if selected["results"] and status == "unverified":
        finding = (
            "The independent pilot covers its own units. Dataset access and quality need review."
        )
    if selected["promise"] is not None and status not in ("hold", "pending"):
        next_step += (
            " Review the adverse or mixed outcome before repeating the approach."
            if selected["promise"] <= 50
            else " Check the apparent gain on fresh, independent units before drawing conclusions."
        )
    saved = d.get("drafts", {}).get(target) or d.get("draft")
    if saved and status != "hold":
        question = saved["question"]
    opposing = p.get(
        "contrary_ids", [i["id"] for i in r["studies"] if i["relation"] in ("mixed", "contradicts")]
    )
    if opposing:
        next_step += (
            " Compare populations and methods in "
            + ", ".join(opposing)
            + " before assuming an effect direction."
        )
    # Adopting a new question intentionally clears Gate A. Retain the reviewed
    # source fingerprint but identify the handoff independently of that transition.
    lineage = [d["id"], d["hash"], attempts, question] + ([saved] if saved else [])
    if "hypotheses" in r or selected["results"]:
        lineage.extend([discovery_scope(s), target, rows])
    draft_key = digest(lineage)
    key = digest([draft_key, matched])
    origin = s.get("discovery_origin") or {}
    return {
        **overview,
        "attempts": attempts,
        "status": status,
        "resource_hold": resource_hold,
        "finding": finding,
        "image_datasets": [i for i, ds in enumerate(r["datasets"]) if _image_profile(ds)],
        "opposing": opposing,
        "admitted": trial["id"] if trial else None,
        "question": question,
        "hypothesis": hypothesis,
        "draft": saved,
        "next_step": next_step,
        "fingerprint": key,
        "draft_key": draft_key,
        "adopted": origin.get("draft_key") == draft_key and origin.get("question") == s["question"],
    }


def _import(d, raw, provider, actor):
    report = discovery_report.parse_report(raw, d["id"])
    proposals = opportunity.candidates(report)
    for proposal in proposals:
        check(
            len(proposal["intervention"]) + len(proposal["comparator"]) + len(" versus ") <= 4000,
            "Shorten the intervention and comparator. The combined comparison must fit 4,000 characters.",
        )
    if not d["example"]:
        for row in report["studies"] + report["datasets"]:
            host = urlsplit(row["reference"]).hostname or ""
            check(
                not host.rstrip(".").endswith(".invalid"),
                "Replace example references with primary sources.",
            )
    check(d.get("hash") != digest(report), "This report is already in the current revision.")
    d.pop("draft", None)
    d.pop("drafts", None)
    d.pop("resources", None)
    d.update(
        selected=next((h["id"] for h in proposals if h["status"] == "open"), None),
        assessment=uuid4().hex,
        report=report,
        provider=provider,
        hash=digest(report),
        at=now(),
        actor=actor,
        attempts=[],
    )


def apply(s, actor, p, store, offline):
    op = p.get("op")
    check(isinstance(op, str) and op in FIELDS, "Unknown discovery action.")
    check(
        set(p) - {"op", "replace"} == FIELDS[op] - {"replace"}
        and ("replace" not in p or op in ("brief", "example", "import")),
        "Check the discovery fields.",
    )
    check(
        "gateC" not in s["approvals"], "Use a new project to preserve this signed recommendation."
    )
    check(
        not s["running"]
        and not s["paused"]
        and not s["decisions"]["running"]
        and not s["decisions"]["pending"]
        and not s["decisions"]["proposal"]
        and (s.get("benchmark") or {}).get("status") != "running",
        "Finish active work before changing discovery.",
    )
    d = s.get("discovery")
    last = d["attempts"][-1] if d and d["attempts"] else None
    pending = last and not last.get("decision")
    if op in ("admit", "withhold", "pilot", "images", "use"):
        project.reviewer(actor)
    if pending:
        check(op in ("admit", "withhold"), "Review the pending sample first.")
    if op in ("brief", "example", "import", "resources", "use"):
        check(
            not any(
                row["scope"] == "discovery"
                and row["fingerprint"] == discovery_scope(s)
                and row["status"] == "pending"
                for row in s.get("pilot_runs", [])
            ),
            "Review the pending independent pilot first.",
        )
    if op in ("brief", "example"):
        check(
            not d or p.get("replace") is True,
            "Confirm starting a new brief. Earlier versions stay in History.",
        )
        demo = op == "example"
        idea = DEMO if demo else project.text(p["idea"], "Research idea")
        key = uuid4().hex
        d = {"id": key, "idea": idea, "example": demo, "attempts": [], "actor": actor, "at": now()}
        if demo:
            _import(d, json.dumps(discovery_report.ranked_example(key)), "Fictional example", actor)
        s["discovery"] = d
        return
    check(d, "Begin with a research idea.")
    if op in ("import", "pilot", "images"):
        check(
            p.get("permitted") is True, "Confirm permission to use this material for this project."
        )
    if op == "import":
        check(not d["example"], "Start a new brief for an external report.")
        check(p["provider"] in PROVIDERS, "Select the source of this report.")
        check(
            not d.get("report") or p.get("replace") is True, "Confirm replacing the current report."
        )
        try:
            _import(d, p["raw"], p["provider"], actor)
        except discovery_report.DifferentBrief as err:
            # Look up current briefs only among this actor's own projects. No routing
            # of the report, input echo, permission transfer or automatic restore.
            if store:
                for item in store.context(s["id"], actor)["projects"]:
                    if item["id"] == s["id"]:
                        continue
                    other = store.load(item["id"], actor).get("discovery") or {}
                    if other.get("id") == err.received:
                        hint = (
                            "A report is already saved there. Review Evidence & data."
                            if other.get("report")
                            else "Use Research report there."
                        )
                        raise ValueError(
                            f"This report belongs to a different brief. Open Projects → "
                            f"{item['name']} (brief {other['id'][:8]}). {hint} Nothing was replaced."
                        ) from None
            raise
        return
    check(d.get("report"), "Import a report first.")
    if op == "select":
        check(
            isinstance(p["target"], str) and p["target"] in discovery_targets(s),
            "Choose an open hypothesis.",
        )
        d["selected"] = p["target"]
        return
    selected = _selection(d)
    check(selected and selected["status"] == "open", "No open hypothesis. Review the search scope.")
    if op == "resources":
        check("hypotheses" in d["report"], "Request a ranked report with resource estimates.")
        profile = opportunity.validate_profile(p["profile"])
        check(profile != d.get("resources"), "Change at least one resource limit.")
        d.update(resources=profile, assessment=uuid4().hex)
        return
    if op == "draft":
        a = analysis(s)
        check(
            a["fingerprint"] == p["fingerprint"] and not a["adopted"], "Review the current draft."
        )
        check(a["status"] != "hold", "Resolve the data blocker first.")
        question = project.text(p["question"], "Workflow question", 1000)
        check(question != a["question"], "Edit the question before saving a draft.")
        draft = {"question": question, "actor": actor, "at": now(), "report": d["hash"]}
        if "hypotheses" in d["report"]:
            d.setdefault("drafts", {})[selected["id"]] = draft
        else:
            d["draft"] = draft
        return
    if op in ("pilot", "images"):
        check(p["confirm"] is True, "Approve this local sample check.")
        i = p["dataset"]
        datasets = d["report"]["datasets"]
        check(type(i) is int and i in selected["dataset_indices"], "Select a linked dataset.")
        ds = datasets[i]
        check(ds["access"] != "unavailable", "This dataset is unavailable.")
        auth = {
            "actor": actor,
            "at": now(),
            "revision": s["revision"],
            "report": d["hash"],
            "target": selected["id"],
            "dataset": i,
            "fields": ds["fields"],
            "minimum": p["minimum"],
        }
        if op == "images":
            from .discovery_images import inspect_images

            check(
                not d["example"] and _image_profile(ds),
                "Select an image dataset without CSV fields.",
            )
            auth["kind"] = "geotiff"
            result = inspect_images(p["content"], p["minimum"])
        else:
            result = inspect_sample(p["content"], ds["fields"], p["minimum"])
        d["attempts"].append(
            {
                "id": uuid4().hex,
                "dataset": i,
                "authorization": auth,
                "result": result,
                "at": now(),
                "decision": None,
            }
        )
    elif op in ("admit", "withhold"):
        check(pending and last["id"] == p["attempt"], "Review the current pending sample.")
        last["decision"] = {"action": op, "actor": actor, "reason": project.reason(p), "at": now()}
    elif op == "use":
        check(not d["example"], "The fictional exercise cannot enter a research workflow.")
        a = analysis(s)
        check(
            a["fingerprint"] == p["fingerprint"] and not a["adopted"], "Review the current draft."
        )
        check(
            a["status"] not in ("pending", "hold") and p["confirm"] is True,
            "Resolve data blockers and review the proposed question first.",
        )
        r = d["report"]
        q = selected
        search = r["search"]
        limits = {
            **s["limits"],
            **a["workflow_limits"],
            "comparison": f"{q['intervention']} versus {q['comparator']}",
            "outcome": q["outcome"],
            "setting": q["condition"],
            "terms": search["terms"],
            "databases": search["sources"],
            "dates": search["dates"],
            "criteria": search["criteria"],
            "inaccessible": search["inaccessible"],
        }
        project.apply(
            s, actor, "question", {"question": p["question"], "limits": limits}, store, offline
        )
        s["discovery_origin"] = {
            "target": selected["id"],
            "assessment": discovery_scope(s),
            "resources": d.get("resources"),
            "provisional_ranking": a["ranking"],
            "fingerprint": a["fingerprint"],
            "draft_key": a["draft_key"],
            "report": d["hash"],
            "brief": d["id"],
            "revision": s["revision"],
            "question": s["question"],
            "actor": actor,
            "at": now(),
        }
