"""Server-side operation policy and version transitions, M1–M6."""

import base64
import json
from collections import Counter
from pathlib import Path
from uuid import uuid4

from .. import assurance, decisions, evidence
from ..evidence.registry import resolved
from ..models.gateway import MODELS, check_model, digest
from .graph import GATES, ROUTES, change, check, default, graph, invalidate, nodes, validate
from .store import now

ROOT = Path(__file__).resolve().parents[4]
SAMPLES = json.loads((ROOT / "fixtures/corpus/manifest.json").read_text())


def initial(pid, name, private):
    demo = pid == "demo"
    sources = []
    if demo:
        for f in SAMPLES:
            source = evidence.ingest(f["file"][:-4] + ".txt", f["summary"].encode(), f)
            source.update(
                fixture=True,
                resolution="Revision 4 exercise summary only",
                check={"status": "unverified", "mode": "fixture"},
            )
            sources.append(source)
    return dict(
        id=pid,
        name=name,
        private=private,
        mode="preview",
        revision=0,
        **default(private),
        question="How do assistant replies and indexing choices affect session Recall@5?"
        if demo
        else "",
        limits={},
        sources=sources,
        duplicates=[],
        retrieval=[],
        results={},
        approvals={},
        errors={},
        comments=[],
        logic=None,
        attempts=[],
        running=False,
        paused=False,
        receipts=[],
        decisions=decisions.initial(),
        benchmark=None,
        dispositions={},
        checks={},
        run_id=None,
        overrides={},
        schemas={},
        run_history=[],
    )


def ids(s, kind):
    return [n["id"] for n in s["nodes"] if n["kind"] == kind]


def by_kind(s, kind):
    return [s["results"][k] for k in ids(s, kind) if k in s["results"]]


def working_sources(s):
    return [
        {
            **x,
            "passages": [
                p
                for p in x["passages"]
                if p["id"] not in x.get("rejected", []) and not p.get("rejected")
            ],
        }
        for x in s["sources"]
        if not x.get("excluded") and x.get("passages")
    ]


def admitted(s):
    check("gateA" in s["approvals"], "Approve Gate A first")
    return working_sources(s)


def inputs(s, k):
    return [s["results"][t] for t in graph(s).predecessors(k)]


def issue_run(s):
    from ..assurance.catalogue import pin

    key = pin(s, new=True)
    prev = s["run_id"]
    s["run_id"] = uuid4().hex
    s["run_history"].append(
        {"id": s["run_id"], "catalogue": key, "parent": prev, "at": now(), "base": s["revision"]}
    )


def reviewer(actor):
    if actor != "Sam":
        raise PermissionError("Switch to Sam, the reviewer, to record this decision.")


def text(v, name="Reason", limit=4000):
    check(
        isinstance(v, str) and 0 < len(v.strip()) <= limit,
        f"{name} is required (up to {limit} characters)",
    )
    return v.strip()


def reason(p):
    return text(p.get("reason"))


def comment(s, k, actor, message):
    s["comments"].append(
        {"id": k, "text": message, "actor": actor, "at": now(), "revision": s["revision"]}
    )


def source_change(s, op, p, actor, home, offline):
    if op in ("upload", "sample"):
        if op == "sample":
            check(not s["private"], "Use a local upload in a private project")
            for f in SAMPLES:
                path = ROOT / ".local/papers" / f["file"]
                check(path.is_file(), "Use the local paper import guide first")
                src = evidence.ingest(f["file"], path.read_bytes(), f)
                check(src["hash"] == f["hash"], "Sample file digest mismatch")
                if not any(x["id"] == src["id"] for x in s["sources"]):
                    s["sources"].append(src)
            for x in s["sources"]:
                if x.get("fixture"):
                    x["excluded"] = True
        else:
            content = base64.b64decode(p["data"], validate=True)
            check(len(content) <= 12_000_000, "File exceeds 12 MB")
            meta = p.get("metadata", {})
            check(
                isinstance(meta, dict) and len(json.dumps(meta)) < 6000, "Invalid source metadata"
            )
            if meta.get("private"):
                check(
                    not s.get("running") and (s.get("benchmark") or {}).get("status") != "running",
                    "Finish public activity first",
                )
                s["private"] = True
            src = evidence.ingest(
                text(p["filename"], "Filename", 180), content, {**meta, "private": s["private"]}
            )
            if any(x["id"] == src["id"] for x in s["sources"]):
                s["duplicates"].append({"id": src["id"], "filename": src["filename"], "at": now()})
                return
            check(len(s["sources"]) < 20, "Demo limit of twenty documents")
            folder = home / "uploads" / s["id"]
            folder.mkdir(parents=True, exist_ok=True)
            (folder / src["hash"]).write_bytes(content)
            s["sources"].append(src)
    else:
        src = next((x for x in s["sources"] if x["id"] == p["id"]), None)
        check(src is not None, "Unknown project source")
        if op == "metadata":
            fields = {
                key: str(p.get(key, src.get(key, "")))[:1000]
                for key in ["title", "authors", "year", "doi", "url"]
            }
            src.update(**fields, version=digest([src["hash"], fields]), resolution=None, check=None)
        elif op == "resolve":
            reviewer(actor)
            src["resolution"] = {
                "evidence": reason(p),
                "actor": actor,
                "version": src["version"],
                "at": now(),
            }
        elif op == "exclude":
            src["excluded"] = not src.get("excluded")
        elif op == "reject":
            pid = p["passage"]
            check(any(x["id"] == pid for x in src["passages"]), "Unknown passage")
            src["rejected"] = sorted(set(src.get("rejected", [])) ^ {pid})
        elif op == "verify":
            src["check"] = evidence.verify(src, s["private"] or offline)
            if src["check"]["status"] == "mismatch":
                src["resolution"] = None
    invalidate(s, ids(s, "ingest"))
    s["retrieval"] = []


def gate(s, k, actor, p):
    reviewer(actor)
    from .rounds import pending

    check(not pending(s), "Finish the stage review first")
    dag = validate(s)
    check(k in GATES and k not in s["approvals"] and not s["running"], "Gate unavailable")
    check(
        all(x in s["results"] for x in dag.predecessors(k)),
        "Upstream review or execution is pending",
    )
    from ..assurance.catalogue import gate_ready

    note = reason(p)
    if k == "gateA":
        docs = working_sources(s)
        gate_ready(s, k)
        check(
            all(any(t["id"] not in x.get("rejected", []) for t in x["passages"]) for x in docs),
            "Exclude empty sources",
        )
        value = {
            "corpus": digest(docs),
            "sources": [x["id"] for x in docs],
            "question": s["question"],
        }
    elif k == "gateB":
        gate_ready(s, k)
        checks = [
            evidence.reconcile(m, g, admitted(s))
            for m in by_kind(s, "matrix")
            for g in by_kind(s, "graph")
        ]
        for pair in checks:
            check(not pair["blockers"], " · ".join(pair["blockers"]))
            check(not pair["warnings"] or p.get("ack") is True, "Acknowledge the evidence warnings")
        value = {"reconciliation": checks, "logic": s["logic"], "primary": {}}
        for kind in ("matrix", "graph"):
            choices = ids(s, kind)
            choice = p.get(kind, choices[0] if len(choices) == 1 else None)
            check(choice in choices, "Choose the reviewed " + kind + " for synthesis")
            value["primary"][kind] = choice
            # Preserve every inspected alternative while placing the chosen pair first.
            value[kind] = [s["results"][choice]] + [s["results"][i] for i in choices if i != choice]
        held = [h["id"] for g in by_kind(s, "graph") for h in g.get("held_rules", [])]
        check(
            held == [v["id"] for v in s["logic"].get("exclusions", [])], "Review current held rules"
        )
        value["graph"] = [{k: v for k, v in g.items() if k != "held_rules"} for g in value["graph"]]
    else:
        check(s["mode"] == "live", "Preview drafts cannot be signed")
        check(
            all(resolved(x) and not x.get("fixture") for x in admitted(s)),
            "Replace exercise summaries with verified sources",
        )
        from ..evidence.synthesis import review_map

        scope = p.get("scope", "recommendation")
        check(scope in ("section", "recommendation"), "Choose a sign-off scope")
        check(s["approvals"].keys() >= {"gateA", "gateB"}, "Review the evidence first")
        if scope == "recommendation":
            check(
                decisions.ready(s["decisions"]),
                "Resolve prerequisites and review the shortlist and pilot decision",
            )
            check(
                decisions.grounded(s["decisions"]),
                "Link every opportunity to the reviewed shortlist evidence",
            )
        drafts = by_kind(s, "synthesis")
        check(bool(drafts), "A section is required")
        graphs = [review_map(d, s["results"]["gateB"]["graph"][0]) for d in drafts]
        for d, review in zip(drafts, graphs):
            check(
                len(d.get("gap_evidence", [])) == len(d["gaps"]),
                "Link each gap to reviewed evidence",
            )
            check(
                not any(x["original"] is None for x in review["differences"]), "Missing graph claim"
            )
            if review["differences"] or review["isolated"]:
                check(p.get("ack") is True, "Acknowledge graph differences")
        check(not s["logic"]["result"]["blockers"], "Unresolved solver findings")
        check(
            all(d["claims"] and not d["abstained"] for d in by_kind(s, "synthesis")),
            "Insufficient evidence cannot be signed",
        )
        gate_ready(s, k)
        for result in by_kind(s, "audit"):
            check(not result["warnings"] or p.get("ack") is True, "Acknowledge the audit warnings")
            for f in result["findings"]:
                check(f["id"] in s["dispositions"], "Review each finding first")
        value = {
            "scope": scope,
            "drafts": drafts,
            "graphs": graphs,
            "evidence": s["approvals"]["gateB"],
            "dispositions": s["dispositions"],
        }
        if ids(s, "experiment"):
            from .experiment import reviewed

            value["experiments"] = [reviewed(s, i) for i in ids(s, "experiment")]
            check(p.get("ack") is True, "Acknowledge experimental limitations")
        from .completeness import signed

        coverage = p.get("coverage", {})
        check(isinstance(coverage, dict), "Invalid evidence decisions")
        value["coverage"] = {i: signed(s, i, coverage.get(i)) for i in ids(s, "synthesis")}
        if scope == "recommendation":
            value.update(
                opportunities=s["decisions"]["bundle"], resolution=s["decisions"].get("resolution")
            )
    if k == "gateC" and s.get("researcher_led"):
        from .researcher import current

        value["researcher_proposals"] = {}
        for section in ids(s, "synthesis"):
            saved = current(s, section)
            check(
                saved or (scope == "section" and not s["results"][section].get("hypotheses")),
                "A researcher proposal is required for recommendation",
            )
            if saved:
                value["researcher_proposals"][section] = saved["proposal"]
    if k == "gateC" and s.get("team_route") and s["mode"] == "live":
        for section in ids(s, "synthesis"):
            accepted = next(
                (
                    r
                    for r in reversed(s["rounds"])
                    if r["node"] == section and r["choice"] == "accept"
                ),
                {},
            )
            if s.get("track_criticisms"):
                from .response_review import confirm

                decision = accepted.get("responses")
                saved = (accepted.get("suggestion") or {}).get("responses")
                check(
                    decision
                    and decision == confirm(saved, s["results"][section], decision["choices"]),
                    "Review the current criticisms",
                )
                check(
                    scope != "recommendation" or not (decision["pending"] or decision["losses"]),
                    "Open criticisms permit section sign-off only",
                )
                value.setdefault("responses", {})[section] = decision
            review = accepted.get("uncertainty")
            if review:
                check(
                    review["basis"] == digest([digest(s["results"][section]), review["notes"]]),
                    "Revisit the current uncertainty review",
                )
                check(
                    scope != "recommendation" or review["choice"] == "propose",
                    "Unresolved uncertainty permits only section sign-off",
                )
                value.setdefault("uncertainty", {})[section] = review
    if s.get("guided"):
        value["review_question"] = text(p.get("review_question"), "Review question", 1600)
        if k == "gateC":
            value["refinements"] = {}
            for i in ids(s, "synthesis"):
                latest = next(
                    (
                        r
                        for r in reversed(s["rounds"])
                        if r["node"] == i and r["choice"] == "accept"
                    ),
                    {},
                )
                outcome = latest.get("refinement")
                check(
                    outcome and outcome["version"] == digest(s["results"][i]),
                    "Review the current hypothesis",
                )
                check(
                    scope != "recommendation" or outcome["status"] == "reviewed",
                    "Withheld hypotheses permit only section sign-off",
                )
                if outcome["status"] == "reviewed":
                    check(
                        outcome.get("design", {}).get("kind") == "opportunity",
                        "Revisit the comparison and refuting observation",
                    )
                value["refinements"][i] = outcome
    record = {
        **({"scope": scope} if k == "gateC" else {}),
        "actor": actor,
        "at": now(),
        "reason": note,
        "revision": s["revision"],
        "hash": digest([value, inputs(s, k)]),
        "ack": p.get("ack") is True,
    }
    s["approvals"][k] = record
    s["results"][k] = {**value, "decision": record}
    nodes(s)[k]["status"] = "approved"
    from ..assurance.catalogue import run

    run(s, k, k, s["results"][k], [], actor=actor, context={"basis": record["hash"]})


def edit(s, p, actor):
    k = p["id"]
    kind = nodes(s)[k]["kind"]
    check(
        k in s["results"] and kind in ("matrix", "graph", "synthesis"),
        "Edit a current research artifact",
    )
    note = reason(p)
    value = evidence.validate(kind, p["value"], admitted(s))
    if kind == "graph":
        check(
            value.get("held_rules") == s["results"][k].get("held_rules"),
            "Keep held rules intact for reviewer disposition",
        )
    value["fixture"] = s["mode"] == "preview"
    if kind == "synthesis":
        value["retrieval"] = s["results"][k]["retrieval"]
        allowed = {r["id"] for r in value["retrieval"]}
        for link in value["gap_evidence"]:
            check(
                set(link["support"] + link["against"]) <= allowed,
                "Link gaps only to retrieved evidence",
            )
    check(
        set(s["schemas"].get(k, {}).get("required", [])) <= value.keys(),
        "Missing required artifact fields",
    )
    invalidate(s, [k])
    s["results"][k] = value
    if s.get("iterative"):
        from .quality import record

        record(s, k, value)
    nodes(s)[k]["status"] = "review" if s.get("iterative") else "complete"
    comment(s, k, actor, note)
    issue_run(s)


def apply(s, actor, op, p, store, offline):
    k = p.get("id")
    by = nodes(s)
    schedule = False
    if s.get("mandatory_review") and not s.get("iterative") and op in ("run", "resume", "retry"):
        from . import rounds

        rounds.apply(s, actor, "review_start", {}, store)
        s["dialogue_only"] = True
    if op in {"upload", "sample", "metadata", "resolve", "exclude", "reject", "verify"}:
        source_change(s, op, p, actor, store.home, offline)
    elif op == "experiment":
        from .experiment import apply as experiment

        schedule = experiment(s, k, p, actor)
        if schedule:
            issue_run(s)
    elif op == "discovery":
        from .. import discovery

        discovery.apply(s, actor, p, store, offline)
    elif op == "question":
        s.pop("discovery_origin", None)
        s["retrieval"] = []
        s["question"] = text(p["question"], "Research question", 1000)
        s["limits"] = {
            key: text(value, key)
            for key, value in p.get("limits", {}).items()
            if value
            and key
            in {
                "comparison",
                "outcome",
                "effect",
                "setting",
                "tools",
                "time",
                "cost",
                "terms",
                "databases",
                "dates",
                "criteria",
                "inaccessible",
            }
        }
        invalidate(s, ids(s, "ingest"))
    elif op == "search":
        query = text(p["query"], "Search query", 600)
        s["retrieval"].append(
            {
                "query": query,
                "matches": evidence.search(admitted(s), query),
                "at": now(),
                "corpus": s["results"]["gateA"]["corpus"],
            }
        )
    elif op == "graph":
        change(s, p)
    elif op == "mode":
        check(p["mode"] in ("live", "preview"), "Unknown execution mode")
        s["mode"] = p["mode"]
        invalidate(s, list(by))
    elif op == "route":
        route = p["route"]
        check(
            k in by and by[k]["kind"] in ROUTES and route in MODELS,
            "Invalid route or deterministic node",
        )
        check(
            not (s["private"] or offline) or route == "local",
            "Private and offline processing require local routes",
        )
        selected = check_model(route, p.get("local_model"))
        if by[k]["route"] != route or by[k].get("local_model") != selected:
            by[k]["local_model"] = selected
            by[k]["route"] = route
            invalidate(s, [k])
    elif op in ("review_start", "review_round"):
        from . import rounds

        if offline and op == "review_start":
            p = {
                **p,
                "guide_route": "local",
                "evaluation_route": None,
                "team_route": "local" if p.get("team_route") else None,
            }
        if op == "review_round" and p.get("choice") == "question" and s.get("mandatory_review"):
            from ..models import access

            route = p.get("assistant", "local")
            check(route in ("local", "manual", "frontier", "specialist"), "Unknown assistant")
            check_model(route, p.get("local_model"))
            if route == "manual":
                check(not s["private"], "Manual exchange is limited to public projects")
            elif route != "local":
                check(
                    not offline
                    and not s["private"]
                    and s["mode"] == "live"
                    and p.get("confirm_hosted") is True
                    and access.key(),
                    "Hosted questions require a public live project, configured key and explicit consent.",
                )
        schedule = rounds.apply(s, actor, op, p, store)
    elif op == "comment":
        check(k in by or k in {e["id"] for e in s["edges"]}, "Unknown comment target")
        comment(s, k, actor, text(p["text"], "Comment"))
    elif op == "edit":
        edit(s, p, actor)
    elif op == "restore_artifact":
        original = store.load(s["id"], actor, int(p["base"]))
        check(
            k in original["results"] and original["mode"] == s["mode"],
            "Choose a matching original artifact",
        )
        edit(
            s,
            {
                "id": k,
                "value": original["results"][k],
                "reason": "Restore from revision " + str(p["base"]) + " · " + reason(p),
            },
            actor,
        )
    elif op == "schema":
        check(
            k in s["results"] and by[k]["kind"] in ("matrix", "graph", "synthesis"),
            "Choose a mutable research edge",
        )
        required = p["required"]
        check(
            isinstance(required, list)
            and required
            and all(isinstance(x, str) and x in s["results"][k] for x in required),
            "Require existing field names only",
        )
        s["schemas"][k] = {
            "required": required,
            "actor": actor,
            "reason": reason(p),
            "revision": s["revision"],
        }
        if s.get("iterative"):
            s["reviewed"].pop(k, None)
            s.setdefault("epochs", {})[k] = s.get("epochs", {}).get(k, 0) + 1
            by[k]["status"] = "review"
        by[k]["schema"] = by[k]["kind"] + ".r" + str(s["revision"] + 1)
        invalidate(s, list(graph(s).successors(k)))
        issue_run(s)
    elif op == "rules":
        reviewer(actor)
        check(
            all(t in s["results"] for t in graph(s).predecessors("gateB"))
            and "gateA" in s["approvals"],
            "Run the evidence branches first",
        )
        rules = p["rules"]
        check(isinstance(rules, list) and len(rules) <= 100, "Invalid rules")
        valid = {
            (v["id"], v["claim_id"]): v["locator"]
            for x in admitted(s)
            for v in x["passages"]
            if v["id"] not in x.get("rejected", [])
        }
        proposed = [r for g in by_kind(s, "graph") for r in g["rules"]]
        held = [h for g in by_kind(s, "graph") for h in g.get("held_rules", [])]
        decisions_raw = p.get("exclusions", [])
        check(
            isinstance(decisions_raw, list) and len(decisions_raw) == len(held),
            "Review every held rule",
        )
        exclusions = []
        for entry, h in zip(decisions_raw, held, strict=True):
            check(
                isinstance(entry, dict) and entry.get("id") == h["id"], "Review current held rule"
            )
            exclusions.append(
                {"id": h["id"], "reason": text(entry.get("reason"), "Exclusion reason", 1000)}
            )
        controlled = s["mode"] == "preview" and not proposed and not held
        if controlled:
            valid.update(
                {(r["passage_id"], r["claim_id"]): r["locator"] for r in assurance.example_rules()}
            )
        else:
            # Approve one translation for every proposed source/claim, including repeated estimates.
            # Excluding a proposal requires a reasoned revision of the graph itself.
            def anchors(values):
                return Counter((r["passage_id"], r["claim_id"], r["locator"]) for r in values)

            check(
                anchors(rules) == anchors(proposed),
                "Review each proposed rule. To remove or add one, revise the evidence graph with a reason.",
            )
        for r in rules:
            key = (r["passage_id"], r["claim_id"])
            check(
                key in valid and valid[key] == r.get("locator"),
                "Missing rule evidence or mismatched source locator",
            )
        if not controlled:
            from ..evidence.graph import partition
            from ..evidence.retrieval import available

            linked = [n for g in by_kind(s, "graph") for n in g["nodes"]]
            pending = partition(
                [{**r, "approved": False} for r in rules], available(admitted(s)), linked
            )
            check(not pending.get("held_rules"), "Correct the numerical comparison before solving")
        checked = [dict(r, approved=True) for r in rules]
        from ..assurance.catalogue import solve

        result = solve(s, checked)
        invalidate(s, ["gateB"])
        by["gateB"]["status"] = "review"
        s["logic"] = {
            "actor": actor,
            "at": now(),
            "reason": reason(p),
            "rules": checked,
            "proposed": proposed,
            **({"exclusions": exclusions, "held_rules": held} if held else {}),
            "controlled": controlled,
            "result": result,
        }
    elif op == "dispose":
        reviewer(actor)
        check(k in by and by[k]["kind"] == "audit", "Choose a current audit")
        f = next((f for f in s["results"][k]["findings"] if f["id"] == p["finding"]), None)
        check(f and "gateC" not in s["approvals"], "Finding no longer current")
        if p["choice"] == "accept":
            target = next(iter(graph(s).predecessors(k)))
            edit(
                s,
                {
                    "id": target,
                    "reason": "Accepted " + f["id"] + " · " + reason(p),
                    "value": assurance.apply_repair(s["results"][target], f),
                },
                actor,
            )
            schedule = True
        else:
            check(p["choice"] == "reject", "Unknown decision")
            s["dispositions"][p["finding"]] = {
                "actor": actor,
                "reason": reason(p),
                "choice": "reject",
                "at": now(),
            }
    elif op == "restore":
        check(
            not s["running"] and not s["decisions"].get("running"),
            "Wait for active work before restoring",
        )
        previous = store.load(s["id"], actor, int(p["revision"]))
        reason(p)
        for entry in s.get("experiments", []):
            entry["obsolete"] = True
        for field in ("nodes", "edges", "sources", "question", "limits", "mode", "schemas"):
            s[field] = previous[field]
        s.pop("discovery_origin", None)
        if s.get("iterative"):
            invalidate(s, list(nodes(s)))
        s["restored_from"] = previous["revision"]
        s["decisions"] = decisions.invalidate(s["decisions"])
        # Privacy, decisions, measurements and attempts may never be rolled back.
        s["private"] |= previous["private"]
        s.update(results={}, approvals={}, logic=None, errors={}, retrieval=[], dispositions={})
        for n in s["nodes"]:
            n["status"] = "stale"
        issue_run(s)
    elif op == "approve":
        gate(s, k, actor, p)
        schedule = k != "gateC"
    elif op == "pause":
        check(s["running"], "No active run")
        s["paused"] = True
    elif op in ("run", "resume", "retry"):
        check(not s["running"], "A run is already active")
        check(
            working_sources(s) and s["question"], "Add a readable paper and research question first"
        )
        validate(s)
        if op == "retry":
            check(k in by and by[k]["kind"] in ROUTES, "Choose a research operation")
            invalidate(s, [k])
        issue_run(s)
        schedule = True
    elif op == "planning":
        from . import planning

        planning.apply(s,actor,p,store)
    elif op == "assisted":
        from . import assisted

        assisted.apply(s, actor, p)
    elif op == "decisions":
        reviewer(actor)
        if p["op"] in ("propose", "authorise") and s.get("discovery_origin"):
            raise ValueError(
                "Use the sample check in Discovery. This pilot is specific to the original H2."
            )
        if p["op"] == "authorise":
            check(
                not s["running"] and (s.get("benchmark") or {}).get("status") != "running",
                "Wait for active work before taking measurements",
            )
        old = (s["decisions"]["bundle"]["id"], s["decisions"].get("resolution"))
        if p["op"] in ("link", "bind"):
            drafts = by_kind(s, "synthesis")
            check(
                "gateB" in s["approvals"] and drafts,
                "Review the evidence and generate a current draft first",
            )
            p = {**p, "draft": drafts[0]}
        s["decisions"] = decisions.apply(s["decisions"], p["op"], p, actor)
        if (s["decisions"]["bundle"]["id"], s["decisions"].get("resolution")) != old:
            invalidate(s, ids(s, "audit"))
            issue_run(s)
            schedule = (
                "gateB" in s["approvals"] and not s["running"] and bool(by_kind(s, "synthesis"))
            )
        else:
            s["approvals"].pop("gateC", None)
            s["results"].pop("gateC", None)
            available = all(t in s["results"] for t in graph(s).predecessors("gateC"))
            by["gateC"]["status"] = "review" if available else "stale"
    else:
        raise ValueError("Unknown action")
    from ..assurance.catalogue import run as record_rules

    if op == "rules":
        record_rules(s, "rules", "gateB", s["logic"], [], actor=actor, context={"input": digest(p)})
    elif op == "experiment" and k in s["results"]:
        record_rules(s, "experiment", k, s["results"][k], [], actor=actor)
    elif op == "discovery" and s.get("discovery", {}).get("report"):
        record_rules(s, "discovery", "discovery", discovery.analysis(s) or {}, [], actor=actor)
    elif op in ("edit", "restore_artifact"):
        record_rules(s, by[k]["kind"], k, s["results"][k], [], actor=actor)
    if s["paused"] and op not in {"resume", "run", "retry"}:
        schedule = False
    if schedule:
        check(
            (s.get("benchmark") or {}).get("status") != "running"
            and not s["decisions"].get("running"),
            "Wait for the active benchmark or pilot",
        )
        check(not s["running"], "A run is already active")
        validate(s)
        s.update(paused=False, running=True)
    return schedule
