"""M16 • Version-bound questions, replies and independent reviewer decisions."""

from ..models.gateway import digest
from . import quality
from .graph import ROUTES, check, graph, nodes
from .store import now

QUESTIONS = {
    "ingest": "Which source or version might be missing? Check identity, coverage and exclusions before accepting the corpus.",
    "matrix": "Which comparison changes the population, measure or theoretical mechanism? Check the original passage.",
    "graph": "Which claim lacks direct support or conflicts with another source? Trace the edge and check the proposed rules.",
    "synthesis": "Which conclusion or gap goes beyond these passages? Check quantities, contrary evidence and search limits.",
    "audit": "Which finding survives a source check? Verify repairs and unresolved warnings before sign-off.",
}


def prompt(kind):
    return (
        "You are a skeptical research collaborator. "
        + QUESTIONS[kind]
        + " Choose the single most consequential target ID and the exact source sentence ID that best tests it. Ask a falsifiable question naming the actual method, outcome or comparator. Check direction, denominator, scope and missing alternatives. Explain the specific mismatch or why the evidence is insufficient. Propose the smallest supported correction or write Keep if no edit is justified. Preserve limitations. Prior advice is fallible. No approval. Return target, span, question, answer, correction as JSON."
    )


def critique(kind, question, result, passages, ask, prior=None):
    check(passages, "A review needs a readable source")
    # Keep uploads out of the prompt except for the selected passages.
    output = (
        {"extraction": result.get("extraction")}
        if kind == "ingest"
        else {k: v for k, v in result.items() if k != "retrieval"}
    )
    data = {
        "stage": kind,
        "question": question,
        "artifact": output,
        "passages": passages,
        "prior": prior,
    }
    items = quality.targets(kind, output)
    if not items:
        items = [{"id": "t0", "text": question}]
    data.update(targets=items, spans=quality.spans(passages))
    a = ask("stage_review", prompt(kind), data)
    check(isinstance(a, dict) and data["spans"], "Invalid review")
    span = next((x for x in data["spans"] if x["id"] == a.get("span")), None)
    target = next((x for x in items if x["id"] == a.get("target")), None)
    check(
        span
        and target
        and isinstance(a.get("correction"), str)
        and 0 < len(a["correction"].strip()) <= 2000,
        "Invalid correction or source address",
    )
    a = dict(a, passage_id=span["passage_id"], quote=span["text"], original=target["text"])
    check(
        isinstance(a, dict)
        and a.get("passage_id") in {x["id"] for x in passages}
        and all(
            isinstance(a.get(k), str) and 0 < len(a[k].strip()) <= 2000
            for k in ("question", "answer")
        ),
        "Invalid stage review or evidence link",
    )
    return {
        k: a[k]
        for k in ("question", "answer", "passage_id", "original", "quote", "correction")
        if k in a
    }


def pending(s):
    if not s.get("iterative"):
        return []
    return [
        n["id"]
        for n in s["nodes"]
        if n["kind"] in ROUTES
        and n["id"] in s["results"]
        and s.get("reviewed", {}).get(n["id"]) != digest(s["results"][n["id"]])
    ]


def context(s, k):
    node = nodes(s)[k]
    return digest(
        {
            "settings": {
                f: s.get(f)
                for f in ("sources", "private", "mode", "question", "limits", "schemas", "edges")
            },
            "operation": {f: node.get(f) for f in ("kind", "route", "model", "config")},
            "inputs": {
                i: [s["results"].get(i), s["approvals"].get(i), s.get("epochs", {}).get(i, 0)]
                for i in graph(s).predecessors(k)
            },
        }
    )


def refinement(draft, p, passages=None):
    from .opportunity import confirm
    from .project import text

    check(isinstance(p, dict), "Review the hypothesis and evidence")
    basis = text(p.get("basis"), "Research gap rationale", 1200)
    if p.get("withhold") is True:
        kind = p.get("kind", "uncertain")
        check(
            kind in ("missing", "answered", "uncertain", "opportunity"),
            "Choose an evidence assessment",
        )
        return {"status": "withheld", "kind": kind, "rationale": basis, "version": digest(draft)}
    for field in ("gap", "test", "hypothesis"):
        i = p.get(field)
        key = "hypotheses" if field == "hypothesis" else field + "s"
        check(type(i) is int and 0 <= i < len(draft.get(key, [])), "Choose the reviewed " + field)
    check(p["gap"] < len(draft["gap_evidence"]), "Gap requires evidence")
    link = draft["gap_evidence"][p["gap"]]
    check(
        link["support"] and link["scope"].strip() and link["missing"].strip(), "Missing gap scope"
    )
    design = confirm(draft, draft.get("retrieval", []) if passages is None else passages, p)
    check(design["failure"] == p.get("falsifier"), "Use the exact refuting observation")
    return {
        "design": design,
        "status": "reviewed",
        "version": digest(draft),
        "hypothesis": draft["hypotheses"][p["hypothesis"]],
        "gap": draft["gaps"][p["gap"]],
        "evidence": link,
        "test": draft["tests"][p["test"]],
        "falsifier": text(p.get("falsifier"), "Refuting observation", 1200),
        "rationale": basis,
    }


def apply(s, actor, op, p, store=None):
    from .graph import invalidate
    from .project import issue_run, reviewer, text, working_sources

    check(
        not s["running"] and "gateC" not in s["approvals"], "Wait for a stopped, unsigned workflow"
    )
    if op == "review_start":
        check(
            not s.get("iterative") and not s["results"] and not s["approvals"],
            "Start iterative review before execution",
        )
        team_route = p.get("team_route")
        guide = p.get("guide_route")
        check(guide in (None, "frontier", "specialist", "local"), "Invalid guide model")
        s["guide_route"] = "local" if s["private"] else guide
        s["guided"] = p.get("guided") is True
        if p.get("claim_repair") is True:
            check(
                p.get("meaning_review") is True and not p.get("targeted_merge"),
                "Claim repair requires isolated meaning review",
            )
            s["claim_repair"] = True
        if p.get("selective_recovery") is True:
            check(p.get("targeted_merge") is True, "Claim recovery requires targeted merge")
            s["selective_recovery"] = True
        if p.get("targeted_merge") is True:
            check(p.get("meaning_review") is True, "Targeted merge requires meaning review")
            s["targeted_merge"] = True
        if p.get("meaning_review") is True:
            check(p.get("auto_correct") is True, "Meaning review requires automatic correction")
            s["meaning_review"] = True
        if p.get("auto_correct") is True:
            check(team_route is not None, "Automatic correction requires team review")
            s["auto_correct"] = True
        if p.get("track_criticisms") is True:
            check(team_route is not None, "Criticism tracking requires team review")
            s["track_criticisms"] = True
            s["adaptive_search"] = p.get("adaptive_search") is True
            s["objection_actions"] = p.get("objection_actions") is True
        if team_route is not None:
            check(team_route in ("frontier", "specialist", "local"), "Unknown review route")
            s["team_route"] = "local" if s["private"] else team_route
            if p.get("evaluation_route") is not None:
                from .team import dispatch

                s["evaluation_route"] = "local" if s["private"] else p["evaluation_route"]
                check(
                    s["evaluation_route"] in ("local", "specialist", "frontier"),
                    "Invalid evaluator",
                )
                for node in s["nodes"]:
                    if node["kind"] == "synthesis":
                        dispatch(s, "team_evaluate", node["route"])
        s["coverage_plan"] = p.get("coverage_plan") is True
        s.update(iterative=True, rounds=[], reviewed={}, suggestions={}, followups={})
        return False
    k = p["id"]
    check(k in pending(s), "Choose an outstanding review")
    kind = nodes(s)[k]["kind"]
    version = digest(s["results"][k])
    check(version == p.get("version"), "Review the latest version")
    pid = p.get("passage_id")
    check(
        any(x["id"] == pid for doc in working_sources(s) for x in doc["passages"]),
        "Choose a current evidence passage",
    )
    choice = p["choice"]
    from . import researcher

    if choice == "author":
        check(s.get("researcher_led") and kind == "synthesis", "Choose researcher synthesis")
        prior = [
            r for r in s["rounds"] if r["node"] == k and r["epoch"] == s.get("epochs", {}).get(k, 0)
        ]
        return researcher.save(s, k, actor, p, prior)
    if (
        s.get("researcher_led")
        and choice == "accept"
        and kind == "synthesis"
        and s["mode"] == "live"
    ):
        check(
            researcher.current(s, k)
            or (not s["results"][k].get("hypotheses") and p.get("section_only") is True),
            "Save a researcher proposal or explicitly withhold the hypothesis",
        )
    check(
        choice
        in (
            "hold",
            "question",
            "answer",
            "revise",
            "accept",
            "retain",
            "claims",
            "original",
            "proposal",
        ),
        "Unknown review choice",
    )
    if choice in ("hold", "accept", "revise", "retain", "claims", "original", "proposal"):
        reviewer(actor)
    assessment = p.get("assessment") or None
    comparison = s.get("current_comparison", {}).get(k)
    if assessment is not None:
        check(
            comparison is not None
            and choice in ("revise", "accept")
            and assessment in ("improved", "unchanged", "weaker", "mixed", "uncertain"),
            "Invalid revision assessment",
        )
    if comparison is not None and choice == "accept" and s["mode"] == "live":
        check(assessment, "Record a revision assessment before continuing")
    loss = bool(comparison is not None and s["comparisons"][comparison]["lost"])
    if loss and choice == "accept":
        check(
            p.get("reviewed_losses") is True,
            "Review the removed or replaced evidence before continuing",
        )
    note = text(p.get("reason"), "Review response", 1600)
    history = [
        r
        for r in s["rounds"]
        if r["node"] == k
        and r["version"] == version
        and r["epoch"] == s.get("epochs", {}).get(k, 0)
    ]
    last = history[-1]["choice"] if history else None
    if choice == "hold":
        check(
            s.get("mandatory_review") and last != "question", "Finish the exchange before holding"
        )
    team_review = kind == "synthesis" and s.get("team_route") and s["mode"] == "live"
    response_decision = None
    uncertainty_decision = None
    if team_review and choice == "accept":
        check(p.get("reviewed_team") is True, "Review the evaluator status before continuing")
        evaluation = (s["suggestions"].get(k) or {}).get("evaluation")
        check(not evaluation or evaluation["version"] == version, "Stale evaluator response")
        if s.get("track_criticisms"):
            from .response_review import confirm

            response_decision = confirm(
                (s["suggestions"].get(k) or {}).get("responses"),
                s["results"][k],
                p.get("responses"),
            )
        team = (s["suggestions"].get(k) or {}).get("team") or {}
        notes = team.get("uncertainty")
        if notes is not None and s["results"][k].get("hypotheses"):
            from .uncertainty import issues

            action = p.get("uncertainty_choice")
            check(action in ("propose", "unresolved"), "Review uncertainty before continuing")
            holds = issues(notes)
            check(
                action != "propose" or not holds, "Resolve incomplete uncertainty notes or withhold"
            )
            uncertainty_decision = {
                "choice": action,
                "basis": digest([version, notes]),
                "issues": holds,
                "notes": notes,
                "reason": note,
            }

    attempt_id = (s["suggestions"].get(k) or {}).get("correction_attempt")
    comparison_id = None
    if choice in ("original", "proposal") or (
        choice == "accept" and attempt_id and s.get("meaning_review")
    ):
        task = next((a for a in s["attempts"] if a["id"] == attempt_id), None)
        check(
            team_review
            and task
            and task["node"] == k
            and task["status"] == "complete"
            and task["basis"] == digest(s["results"]["gateB"]),
            "No current correction",
        )
        repair = task["correction"]
        proposed = repair["decision"]["choice"] == "propose"
        check(digest(repair["proposal" if proposed else "original"]) == version, "Stale correction")
        study = repair.get("meaning")
        if study:
            check(
                study["before"] == digest(repair["original"])
                and study["after"] == digest(repair["proposal"]),
                "Stale meaning review",
            )
            comparison_id = digest(study)
            if choice == "accept":
                check(
                    p.get("reviewed_meaning") is True,
                    "Check the scientific meaning and explain the choice",
                )
        if choice == "proposal":
            check(
                last != "question"
                and not proposed
                and study
                and repair.get("can_reopen") is True
                and p.get("reviewed_meaning") is True
                and repair["reassessment"]["version"] == digest(repair["proposal"]),
                "Only an eligible revision can be reopened after checking the meaning",
            )
        if choice == "original":
            check(
                last != "question"
                and proposed
                and study
                and repair["initial"]["version"] == digest(repair["original"]),
                "No original available or question open",
            )
    if s.get("mandatory_review"):
        from . import dialogue

        check(choice != "answer", "Only the local executor can answer")
        if choice == "question":
            from ..evidence.retrieval import available

            check(pid in available(working_sources(s)), "Choose a current evidence passage")
    if choice == "answer":
        check(last == "question", "Ask a question first")
    if choice == "accept":
        check(last != "question", "Answer the open question first")
    if choice == "question":
        check(last != "question", "Answer the open question first")
    if choice == "claims":
        from .claim_review import targets

        check(
            last != "question" and kind in ("synthesis", "audit") and s["mode"] == "live",
            "Answer open questions and select a live section or audit",
        )
        target = next(iter(graph(s).predecessors(k))) if kind == "audit" else k
        targets(s["results"][target], p.get("claim_ids"))
    if choice == "retain":
        check(last != "question", "Answer the open question first")
        check(
            store and comparison is not None and kind in ("ingest", "matrix", "graph", "synthesis"),
            "No earlier research output",
        )
        delta = s["comparisons"][comparison]
        check(
            delta["node"] == k and delta["after"] == version and delta["before"] != version,
            "No distinct prior version",
        )
        prior = store.load(s["id"], actor, delta["base_revision"])
        check(
            k in prior["results"]
            and digest(prior["results"][k]) == delta["before"]
            and context(prior, k) == context(s, k),
            "Research context changed. Regenerate this step.",
        )
    outcome = None
    if s.get("guided") and choice == "accept":
        answered = (
            next((r["choice"] for r in reversed(history) if r["choice"] != "hold"), None)
            == "answer"
        )
        check(answered, "Record a question and answer for this version first")
        if kind == "synthesis" and s["mode"] == "live":
            from ..evidence.retrieval import available

            outcome = refinement(
                s["results"][k], p.get("refinement"), list(available(working_sources(s)).values())
            )
    if outcome and outcome["status"] == "reviewed" and response_decision:
        check(
            not response_decision["pending"] and not response_decision["losses"],
            "Withhold the hypothesis or address remaining criticisms",
        )
        outcome["responses"] = response_decision
    if outcome and outcome["status"] == "reviewed" and uncertainty_decision:
        check(
            uncertainty_decision["choice"] == "propose",
            "Withhold the hypothesis or resolve uncertainty first",
        )
        outcome["uncertainty"] = uncertainty_decision
    coverage = None
    if (
        choice == "accept"
        and kind == "synthesis"
        and s["mode"] == "live"
        and "gateB" in s["results"]
    ):
        from .completeness import review

        coverage = review(s, k, p.get("coverage"))
    extra = {}
    if choice == "question" and s.get("mandatory_review"):
        extra = {"assistant": p.get("assistant", "local"), "local_model": p.get("local_model")}
    if "path" in p:
        from .guidance import record

        check(choice == "hold" and s.get("mandatory_review"), "Guidance cannot advance a review")
        extra = record(s, history, p)
    s["rounds"].append(
        {
            **extra,
            "node": k,
            "version": version,
            "epoch": s.get("epochs", {}).get(k, 0),
            "revision": s["revision"],
            "actor": actor,
            "at": now(),
            "choice": choice,
            "direction": text(p["direction"], "Research decision", 800)
            if choice == "accept" and p.get("direction")
            else None,
            "coverage": coverage,
            "refinement": outcome,
            "uncertainty": uncertainty_decision,
            "responses": response_decision,
            "meaning_review_hash": comparison_id,
            "claim_ids": p["claim_ids"] if choice == "claims" else [],
            "assessment": assessment,
            "reviewed_team": bool(team_review and choice == "accept"),
            "reviewed_losses": loss and choice == "accept",
            "comparison": comparison,
            "passage_id": pid,
            "reason": note,
            "suggestion": s["suggestions"].get(k),
        }
    )
    if (
        choice == "question"
        and s.get("mandatory_review")
        and (
            p.get("assistant") == "manual"
            or (s["mode"] == "preview" and p.get("local_advice") is not True)
        )
    ):
        dialogue.finish(s)
    if choice == "accept":
        s["reviewed"][k] = version
        nodes(s)[k]["status"] = "complete"
        return True
    if choice in ("original", "proposal"):
        invalidate(s, [k])
        s["results"][k] = repair[choice]
        assessment = repair["initial" if choice == "original" else "reassessment"]
        quality.record(s, k, s["results"][k])
        s["suggestions"][k] = {
            "evaluation": assessment,
            "team": task.get("team"),
            "question": QUESTIONS[k],
            "answer": assessment.get("reason", "Review the selected draft again."),
        }
        nodes(s)[k]["status"] = "review"
        issue_run(s)
        return False
    if choice == "retain":
        invalidate(s, [k])
        s["results"][k] = prior["results"][k]
        quality.record(s, k, s["results"][k])
        nodes(s)[k]["status"] = "review"
        issue_run(s)
        return False
    if choice in ("revise", "claims"):
        target = next(iter(graph(s).predecessors(k))) if kind == "audit" else k
        previous = s["results"][target]
        feedback = {"question": note, "passage_id": pid, "prior_question": s["suggestions"].get(k)}
        if s.get("mandatory_review") and nodes(s)[target]["route"] == "local":
            feedback["discussion"] = [
                {"choice": r["choice"], "text": r["reason"][:480], "passage_id": r["passage_id"]}
                for r in history
                if r["choice"] in ("question", "answer")
            ][-10:]
        if kind == "audit":
            feedback["findings"] = s["results"][k]["findings"]
        if kind == "ingest":
            feedback["previous"] = {"extraction": previous.get("extraction")}
        else:
            feedback["previous"] = {
                key: value for key, value in previous.items() if key != "retrieval"
            }
        if choice == "claims":
            feedback["claim_ids"] = p["claim_ids"]
            feedback["version"] = digest(previous)
        invalidate(s, [target])
        s["followups"][target] = feedback
        issue_run(s)
        return True
    return False


def anchored(system, data, call):
    spans = quality.spans(data["passages"])
    check(spans, "No source spans")
    if data.get("team"):
        from .team import addresses

        data = dict(data, evidence_inventory=addresses(data["team"], data["passages"]))
        system += (
            " Work down evidence_inventory in order. For each supported entry use its listed span ID once "
            "and write a faithful standalone claim naming the method. Preserve every measured value with "
            "its unit, denominator, qualifier and original comparison. Do not reduce a specific result to "
            "a generic summary. Keep uncertainty words. If the challenge exposes an unanswered comparison, "
            "write it in gaps and link its sources in gap_evidence. State a specific result that would "
            "refute the proposed prediction in tests. Check every array before returning."
        )
    system += " Keep the entire answer below 350 words. Write third-person claims of at most 30 words. Never infer a head-to-head result from separate benchmarks. Name the original comparator of each quantity. Every clause must be supported by the chosen span. Never add a comparator, sector or outcome from another passage. Explicitly answer the research question in limitations. Preserve adverse evidence and dataset limits. Give one scoped gap with exactly one gap_evidence record, one directional hypothesis and a matched test with control, outcome and failure condition."
    result = call(
        "anchored",
        system
        + " For claims select one exact supporting span ID from spans instead of transcribing quote or passage_id. The server supplies both fields. At most one claim per passage. Use each passage once if supported.",
        {**data, "spans": spans},
    )
    lookup = {x["id"]: x for x in spans}
    claims = []
    for claim in result["claims"]:
        span = lookup.get(claim.get("span"))
        check(
            span and claim.get("passage_id", span["passage_id"]) == span["passage_id"],
            "Unknown or mismatched source span",
        )
        claims.append(
            {"text": claim["text"], "quote": span["text"], "passage_id": span["passage_id"]}
        )
    return dict(result, claims=claims)


REVISION = (
    " Revisit only the identified issue. The review is a proposal, never a source. "
    "Check the proposed correction against the passage and preserve every unaffected row, "
    "citation, qualifier and counterexample. If the evidence does not support changing "
    "the original, keep it. Return the complete artifact."
)
