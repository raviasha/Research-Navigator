"""Durable attempts recorded before dispatch. Slow work runs outside write transactions."""

from uuid import uuid4

import networkx as nx

from .. import assurance, decisions, evidence
from ..models.gateway import digest
from . import rounds, team
from .graph import GATES, check, nodes, validate
from .project import admitted, inputs, working_sources
from .store import now


def next_node(s):
    dag = validate(s)
    by = nodes(s)
    if s["paused"]:
        return None
    waiting = rounds.pending(s)
    if waiting:
        for key in waiting:
            by[key]["status"] = "review"
        return None
    for k in nx.topological_sort(dag):
        if k in s["results"]:
            continue
        if not all(t in s["results"] for t in dag.predecessors(k)):
            continue
        if by[k]["kind"] == "experiment":
            by[k]["status"] = "review"
            continue
        if k in GATES:
            by[k]["status"] = "review"
            return None
        return k
    return None


class DispatchStopped(Exception):
    """A collaborator changed the pending work between two model calls."""


def _audit_candidate(s, draft):
    """Bind the research context and isolate example grades from actual evidence."""
    question = s["question"]
    corpus = s["results"].get("gateA", {})
    check(
        question and corpus.get("question", question) == question,
        "Reapprove the question at Gate A",
    )
    matrices = s["results"]["gateB"].get("matrix", [])
    check(matrices or "gateB" not in s["approvals"], "Review the missing matrix at Gate B")
    d = s["decisions"]
    bundle = d["bundle"]
    candidate = {
        "draft": draft,
        "question": question,
        # Keep operational constraints and resource notes out of the review.
        "scope": {
            k: s["limits"][k]
            for k in (
                "comparison",
                "outcome",
                "effect",
                "setting",
                "terms",
                "databases",
                "dates",
                "criteria",
                "inaccessible",
            )
            if k in s["limits"]
        },
        "matrix": matrices[0] if matrices else None,
        # A review or pilot decision invalidates the prior receipt even if the
        # shortlist is not yet eligible to be shown to the model.
        "decision_version": digest([bundle["id"], d.get("resolution")]),
    }
    if bundle["reviewed"] and decisions.grounded(d):
        draft_hash = decisions.pilot.digest(draft)
        if all(row["binding"]["draft_hash"] == draft_hash for row in bundle["ranking"]):
            candidate.update(scores=bundle, pilot=d.get("resolution"), roadmap=bundle["roadmap"])
    if s.get("researcher_led"):
        from .researcher import current

        for key, result in s["results"].items():
            if result is draft and (saved := current(s, key)):
                candidate["scope"]["researcher_proposal"] = saved["proposal"]
    return candidate


def execute(s, k, gateway, receipts, before_call=None):
    n = nodes(s)[k]
    kind = n["kind"]
    live = s["mode"] == "live"
    if live and kind == "synthesis" and s.get("evaluation_route"):
        team.dispatch(s, "team_evaluate", n["route"])

    def ask(task, system, payload):
        if before_call:
            before_call()
        if task in ("matrix", "graph", "synthesis"):
            from .researcher import directions

            if decisions_for_task := directions(s, k):
                payload = dict(payload, researcher_decisions=decisions_for_task)
                system += " Respect researcher decisions as constraints, never as source evidence."
        if (followup := s.get("followups", {}).get(k)) and task in (
            "synthesis",
            "matrix",
            "graph",
            "ingest",
        ):
            payload = {**payload, "review_question": followup}
            system += rounds.REVISION
        if task == "synthesis" and s.get("researcher_led") and s.get("dialogue_only"):
            from .quality import spans

            rows = spans(payload["passages"])
            extracted = ask(
                "anchored",
                "Act as evidence assistant. Pick at most one exact span per passage. Return claims using span and text. Preserve qualifications, contrary evidence and limitations. Leave hypotheses, tests, gaps and gap_evidence empty. The researcher authors those.",
                dict(payload, spans=rows),
            )
            lookup = {x["id"]: x for x in rows}
            claims = []
            for item in extracted["claims"]:
                hit = lookup.get(item.get("span"))
                check(hit, "Unknown source span")
                claims.append(
                    {"text": item["text"], "quote": hit["text"], "passage_id": hit["passage_id"]}
                )
            return {
                "claims": claims,
                "limitations": extracted.get("limitations", []),
                "counterevidence": extracted.get("counterevidence", []),
                "tests": [],
                "hypotheses": [],
                "gaps": [],
                "gap_evidence": [],
            }
        if task == "synthesis" and s.get("iterative"):
            if s.get("team_route"):
                report = team.prepare(s["question"], payload["passages"], ask)
                s["active"]["team"] = report
                payload = dict(payload, team=report)
                system += team.CHAIR
            elif s.get("coverage_plan"):
                from .claim_review import COVERAGE, plan

                rows = plan(s["question"], payload["passages"], ask)
                s["active"]["evidence_checklist"] = rows
                payload = dict(payload, evidence_checklist=rows)
                system += COVERAGE
            if s.get("guided") and not s.get("team_route"):
                from .opportunity import GUIDANCE

                system += GUIDANCE
            return rounds.anchored(system, payload, ask)
        start = len(receipts)
        try:
            route = n["route"]
            if task in ("team_plan", "team_clarify", "meaning"):
                route = team.guide(s, route)
            elif task.startswith("team_") or task == "response_verify":
                route = team.dispatch(s, task, route)
            options = (
                {"local_model": n["local_model"]}
                if route == "local" and n.get("local_model")
                else {}
            )
            return gateway.ask(route, task, system, payload, s["private"], receipts, **options)
        finally:
            if len(receipts) > start:
                receipts[-1].update(
                    node=k,
                    run_id=s["run_id"],
                    version=n["template"],
                    candidate_hash=payload.get("candidate_hash"),
                )

    if kind == "ingest":
        docs = working_sources(s)
        check(
            docs and all(x["passages"] for x in docs),
            "Exclude empty sources or supply readable evidence",
        )
        extraction = None
        if live:
            extraction = ask(
                "ingest",
                "Extract a short construct and metric from each supplied passage. JSON object with key evidence, a list.",
                {"passages": [x["passages"][0] for x in docs]},
            )
            check(
                isinstance(extraction.get("evidence"), list) and extraction["evidence"],
                "Invalid extraction response",
            )
        return {"sources": s["sources"], "extraction": extraction, "fixture": not live}
    docs = admitted(s)
    if kind == "audit":
        drafts = inputs(s, k)
        check(len(drafts) == 1, "Audit one frozen draft per node")
        candidate = _audit_candidate(s, drafts[0])
        return assurance.audit(
            candidate,
            docs,
            s["results"]["gateB"]["graph"][0],
            ask if live else None,
            local=n["route"] == "local",
        )
    if kind == "synthesis" and (f := s.get("followups", {}).get(k)) and f.get("claim_ids"):
        from ..evidence.retrieval import available
        from .claim_review import merge

        base = s["review_bases"][k]["artifact"]
        check(
            live and digest(base) == f["version"] and "gateB" in s["approvals"],
            "Recheck the approved section context",
        )
        sources = available(docs)
        edited, log = merge(
            base,
            list(sources.values()),
            f["claim_ids"],
            {"question": s["question"], "review": f["question"], "findings": f.get("findings", [])},
            ask,
        )
        s["active"]["claim_reviews"] = log
        return evidence.validate(kind, edited, docs)
    params = {}
    if kind == "synthesis":
        params = {key: s["results"]["gateB"][key][0] for key in ("matrix", "graph")}
        if live and s.get("adaptive_search"):
            from ..evidence.adaptive import followup_queries

            params["followup_queries"] = followup_queries(s.get("followups", {}).get(k))
            s["active"]["adaptive_queries"] = list(params["followup_queries"])
    result = evidence.generate(
        kind,
        docs,
        s["question"],
        params,
        (lambda system, payload: ask(kind, system, payload)) if live else None,
    )

    if kind == "synthesis" and live and s.get("track_criticisms") and s["active"].get("team"):
        from .response_review import revise_section

        result, patch = revise_section(
            result, s["active"]["team"], ask, actions=s.get("objection_actions", False)
        )
        if s.get("objection_actions") and result.get("hypotheses"):
            s["active"]["actions_requested"] = True
        if patch:
            s["active"]["response_patch"] = patch
            result = evidence.validate(kind, result, docs)
    if kind == "synthesis" and live and s.get("auto_correct") and s.get("team_route"):
        from .correction import run as correct

        return correct(s, k, result, docs, ask, n["route"] == "local")
    return result


def stage_review(s, k, data, engine, receipts, before_call):
    n = nodes(s)[k]
    suggestion = None
    if s.get("iterative") and not s.get("dialogue_only") and s["mode"] == "live":
        docs = working_sources(s)
        passages = (
            data.get("retrieval")
            or evidence.search(docs, s["question"])
            or [d["passages"][0] for d in docs if d["passages"]]
        )

        def ask_review(task_name, system, payload):
            before_call()
            start = len(receipts)
            try:
                route = (
                    team.dispatch(s, task_name, n["route"])
                    if task_name in ("team_evaluate", "response_verify")
                    else team.guide(s, n["route"])
                )
                options = (
                    {"local_model": n["local_model"]}
                    if route == "local" and n.get("local_model")
                    else {}
                )
                return engine.gateway.ask(
                    route, task_name, system, payload, s["private"], receipts, **options
                )
            finally:
                if len(receipts) > start:
                    receipts[-1].update(
                        node=k,
                        run_id=s["run_id"],
                        version="review.v1",
                        candidate_hash=digest(data),
                    )

        suggestion = rounds.critique(
            n["kind"],
            s["question"],
            data,
            passages,
            ask_review,
            s.get("followups", {}).get(k),
        )
        if n["kind"] == "synthesis" and s.get("team_route"):
            repair = s["active"].get("correction")
            if repair:
                chosen = "reassessment" if repair["decision"]["choice"] == "propose" else "initial"
                check(repair[chosen]["version"] == digest(data), "Wrong correction version")
                suggestion["evaluation"] = repair[chosen]
                suggestion["correction_attempt"] = s["active"]["id"]
            else:
                suggestion["evaluation"] = team.evaluate(s["question"], passages, data, ask_review)
            suggestion["team"] = s["active"].get("team")
            if suggestion["team"]:
                suggestion["omissions"] = team.omissions(suggestion["team"], data)
            if s.get("track_criticisms"):
                from .response_review import assess_section

                suggestion["responses"] = assess_section(
                    data,
                    passages,
                    suggestion,
                    s["active"],
                    s.get("followups", {}).get(k),
                    ask_review,
                )
    return suggestion


def run(engine, pid, actor):
    store = engine.store
    while True:
        with engine.lock:
            s = store.load(pid, actor)
            if not s["running"]:
                return
            try:
                k = next_node(s)
            except ValueError:
                k = None
            if not k:
                s["running"] = False
                store.save(s, actor, "Paused" if s["paused"] else "Awaiting review")
                return
            n = nodes(s)[k]
            task = {
                "id": uuid4().hex,
                "node": k,
                "route": n["route"],
                "local_model": n.get("local_model"),
                "started": now(),
                "run_id": s["run_id"],
                "origin": s["mode"],
                "input_hash": digest(
                    [
                        inputs(s, k),
                        s["question"],
                        s["sources"],
                        s["mode"],
                        n["route"],
                        n.get("local_model"),
                    ]
                ),
                "private": s["private"],
            }
            n["status"] = "running"
            if n["kind"] == "synthesis":
                task["basis"] = digest(s["results"]["gateB"])
            s["active"] = task
            store.save(s, actor, "Started " + k)

        def before_call(task=task, k=k):
            with engine.lock:
                latest = store.load(pid, actor)
                active = latest.get("active") or {}
                if (
                    latest["paused"]
                    or not latest["running"]
                    or active.get("stale")
                    or active.get("id") != task["id"]
                    or latest["private"] != task["private"]
                    or nodes(latest).get(k, {}).get("route") != task["route"]
                    or nodes(latest).get(k, {}).get("local_model") != task["local_model"]
                ):
                    raise DispatchStopped()

        receipts = []
        try:
            data = execute(s, k, engine.gateway, receipts, before_call)
            check(
                set(s["schemas"].get(k, {}).get("required", [])) <= data.keys(),
                "Missing required artifact fields",
            )
            suggestion = stage_review(s, k, data, engine, receipts, before_call)
            error = None
        except DispatchStopped:
            error = "Dispatch stopped before the next call. Resume to reassess this node."
        except Exception as exc:  # noqa: BLE001 - persist a sanitised failure at the worker boundary
            error = (
                str(exc)[:600]
                if isinstance(exc, ValueError)
                else "Operation failed (" + type(exc).__name__ + ")"
            )
        with engine.lock:
            s = store.load(pid, actor)
            active = s.pop("active")
            n = nodes(s).get(k)
            if active.get("stale") or not n:
                status = "quarantined"
                if not error:
                    task["quarantined_result"] = data
            elif error:
                status = "failed"
                n["status"] = status
                s["errors"][k] = error
            else:
                status = "complete"
                n["status"] = status
                s["errors"].pop(k, None)
                s["results"][k] = data
                if s.get("iterative"):
                    rounds.quality.record(s, k, data)
                    if task.get("claim_reviews"):
                        change = s["comparisons"][s["current_comparison"][k]]
                        change["claim_reviews"] = task["claim_reviews"]
                        if any(x["choice"] == "replace" for x in task["claim_reviews"]):
                            change["selection"] = {
                                "choice": "propose",
                                "reason": "Check each proposed correction and its source before continuing to fresh audits.",
                            }
                    s["followups"].pop(k, None)
                    if suggestion:
                        s["suggestions"][k] = suggestion
                task["output_hash"] = digest(data)
            task.update(
                status=status, error=error, finished=now(), calls=[x["id"] for x in receipts]
            )
            from ..assurance.catalogue import run as record_rules

            if status != "quarantined":
                context = {"basis": task["input_hash"]}
                if not error and suggestion and suggestion.get("evaluation"):
                    context["_opportunity"] = suggestion["evaluation"].get("opportunity")
                if task.get("correction"):
                    context["_correction"] = task["correction"]["decision"]
                if not error and suggestion:
                    context["_response_review"] = suggestion.get("responses")
                if task.get("adaptive_queries"):
                    context["_adaptive_queries"] = task["adaptive_queries"]
                if task.get("actions_requested"):
                    context["_actions_requested"] = True
                context["_uncertainty"] = (task.get("team") or {}).get("uncertainty")
                context["_team_questions"] = task.get("team", {}).get("questions")
                context["_clarified"] = any(x.get("task") == "team_clarify" for x in receipts)
                record_rules(
                    s,
                    n["kind"],
                    k,
                    data if not error else {},
                    receipts,
                    error=bool(error),
                    context=context,
                    actor=actor,
                )
                task["catalogue"] = s["assurance_pin"]
            s["attempts"].append(task)
            s["receipts"].extend(receipts)
            if status != "complete":
                s["running"] = False
            store.save(s, actor, k + " · " + status)
            if not s["running"]:
                return


def pilot(engine, pid, actor, stage):
    raw = decisions.execute(stage)
    with engine.lock:
        s = engine.store.load(pid, actor)
        stale = s["decisions"]["running"] != stage or s.get("pilot_base") != digest(
            s.get("approvals")
        )
        s["decisions"] = decisions.complete(s["decisions"], stage, raw, stale=stale)
        engine.store.save(s, actor, "H2 measurement received")
