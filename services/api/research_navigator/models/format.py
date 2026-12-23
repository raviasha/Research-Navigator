"""Provider response schemas. The normal validators still check each returned object."""

import re


def obj(**fields):
    return {
        "type": "object",
        "properties": fields,
        "required": list(fields),
        "additionalProperties": False,
    }


def array(item, **limits):
    return {"type": "array", "items": item, **limits}


def enum(values):
    return {"type": "string", "enum": list(values)}


string = {"type": "string"}


def output(task, data, *, hosted=False):
    if task in ("planning_coherence","planning_style","planning_topology") and not hosted:
        return obj(verdict=enum(["pass","warning","critical"]),anchor=enum(data["evidence_ids"]),rationale=string,edit=string)
    if task == "m50_review":
        return obj(
            action=enum(["accept", "hold"] + (["ask"] if data["remaining"] else [])), reason=string
        )
    if task == "m50_stage":
        return obj(**{key: string for key in data["fields"]})
    if task == "m50_answer":
        if data.get("review_stage"):
            from ..workflow.guidance import OPTIONS

            return obj(
                answer=string,
                source=enum(data["passages"]),
                recommendation=enum(OPTIONS),
                why=string,
                focus=string,
            )
        return obj(answer=string, source=enum(data["passages"]))
    if task == "m46_predict":
        return obj(
            comparator=string,
            direction=enum(["higher", "lower", "unknown"]),
            signal=string,
            outcome=string,
            refutation=string,
            refutes={"type": "boolean"},
        )
    if task == "m46_assess":
        from ..evaluation.hypotheses import W

        return obj(
            **{k: {"type": "integer", "enum": [0, 1, 2]} for k in W},
            reason=string,
            anchors=obj(**{k: string for k in W}),
        )
    if task == "response_patch" and data.get("passages"):
        return obj(
            **{
                k: enum(data["passages"][k]) if k in data["passages"] else string
                for k in data["fields"]
            }
        )
    if task == "m44_classify":
        source = enum([*data["sources"], ""])
        finding = obj(
            field=enum(data["proposal"]),
            claim=string,
            kind=enum(["prediction", "supported", "unsupported", "contradiction", "fabrication"]),
            source=source,
            quote=string,
            reason=string,
            request=string,
        )
        return obj(
            strength=string, limitation=string, source=source, quote=string, findings=array(finding)
        )
    if task == "m44_confirm":
        return obj(
            decision=enum(["insufficient", "proposal", "contradiction", "fabrication"]),
            reason=string,
        )
    if task == "m43_integrity":
        return obj(
            verdict=enum(["clear", "block"]),
            strength=string,
            limitation=string,
            source=enum(data["sources"]),
            quote=string,
        )
    if task == "m43_compare":
        return obj(
            **{
                k: obj(merit={"type": "integer", "minimum": 0, "maximum": 10}, reason=string)
                for k in data["options"]
            }
        )
    if task == "m40_evidence":
        entry = obj(
            choice=enum(["supports", "challenges", "limits", "irrelevant"]),
            quote=string,
            reason=string,
        )
        return obj(**{k: entry for k in data["sources"] if k.startswith("E")})
    if task == "m40_follow":
        return obj(question=string, reason=string)
    if task == "m40_fund":
        return obj(choice=enum(["X", "Y", "tie", "neither"]), reason=string, concern=string)
    if task == "objection_plan":
        item = obj(
            action=enum(["revise", "defend", "literature", "human"]),
            field=enum(data["fields"]),
            reason=string,
            request=string,
        )
        return obj(**{key: item for key in data["criticisms"]})
    if task == "m37_question":
        return obj(
            question=string, prior=enum(["initial", "resolved", "partial", "open"]), reason=string
        )
    if task == "m37_answer":
        return obj(
            source=enum([*data.get("sources", {"S1": "", "S2": ""}), "neither"]),
            quote=string,
            answer=string,
        )
    if task == "m37_close":
        return obj(status=enum(["resolved", "partial", "open"]), reason=string)
    if task == "response_patch":
        return obj(**{k: string for k in data["fields"]})
    if task == "m41_loss":
        return obj(losses=array(obj(field=enum(data["changed"]), excerpt=string, reason=string)))
    if task == "m41_check":
        return obj(
            choice=enum(["incorporated", "rejected", "unresolved"]),
            field=enum([*data["candidate"], ""]),
            source=enum([*data["sources"], ""]),
            excerpt=string,
            reason=string,
        )
    if task == "response_verify":
        decision = obj(
            choice=enum(["incorporated", "rejected", "unresolved"]),
            field=string,
            source=string,
            excerpt=string,
            reason=string,
        )
        return obj(
            decisions=obj(**{k: decision for k in data["criticisms"]}),
            losses=array(enum(data["original"])),
        )
    if task == "m35_review":
        from ..workflow.uncertainty import FIELDS as review_fields

        return obj(**{k: string for k in review_fields})
    if task.startswith("m34_") or task == "m45_assess":
        from ..evaluation.hypotheses import FIELDS, W

        if task in ("m34_grade", "m45_assess"):
            return obj(**{k: {"type": "integer", "enum": [0, 1, 2]} for k in W}, reason=string)
        if task == "m34_patch":
            return obj(**{k: string for k in data["repair"]})
        if task == "m34_write":
            return obj(**{k: string for k in FIELDS})
    if task == "lab_plan":
        return obj(**{k: string for k in ("for", "against", "missing")})
    if task == "lab_answer":
        return obj(
            verdict=enum(["supported", "contradicted", "insufficient"]),
            source=enum(["S1", "S2"]),
            quote=string,
            claim=string,
            reason=string,
            hypothesis=string,
            test=string,
            limitations=string,
        )
    passages = [v["id"] for v in data.get("passages", []) if "id" in v]
    pid = enum(passages) if passages else string
    if hosted and task == "style" and "comparison" in data and "candidate_hash" in data:
        from ..assurance.style_review import options

        ids = list(options(data["draft"]))
        return obj(selections=array(enum(ids) if ids else string, maxItems=len(ids)))
    if task == "merge":
        return obj(
            **{
                key: obj(
                    text=string,
                    spans=array(
                        enum(
                            [
                                s["id"]
                                for s in data["spans"]
                                if item["original"].get("passage_id", s["passage_id"])
                                == s["passage_id"]
                            ]
                        )
                    ),
                )
                for key, item in data["targets"].items()
            }
        )
    if task == "meaning":
        target = list(data["revision"])
        evidence = enum([x["id"] for x in data["spans"]])
        item = obj(
            status=enum(["preserved", "merged", "lost", "changed", "uncertain", "corrected"]),
            unsupported=string,
            replacement=string,
            evidence=string,
            target=enum([*target, "none"]),
            span=evidence,
            reason=string,
        )
        mapping = dict.fromkeys(data["original"], item)
        if data.get("locked_keys"):
            mapping = {
                k: obj(
                    **{
                        **item["properties"],
                        "target": enum([k]),
                        "span": enum(
                            [
                                s["id"]
                                for s in data["spans"]
                                if s["passage_id"] == v.get("passage_id", s["passage_id"])
                            ]
                        ),
                    }
                )
                for k, v in data["original"].items()
            }
        return obj(
            mapping=obj(**mapping),
            gains=array(
                obj(
                    target=enum(target),
                    span=evidence,
                    reason=string,
                    status=enum(["addition", "uncertain", "unsupported"]),
                )
            ),
            question=string,
        )
    if task == "correction" and "patch_targets" in data:
        return obj(
            **{
                k: obj(
                    replacement=string,
                    spans=array(enum(v["spans"])),
                    **(
                        {"rationale": string}
                        if any(t["claim_id"] == k for t in data.get("review_requests", []))
                        else {}
                    ),
                )
                for k, v in data["patch_targets"].items()
            }
        )
    if task == "correction":
        schema = output("synthesis", data, hosted=hosted)
        if "fixed_hypotheses" in data:
            del schema["properties"]["hypotheses"]
            schema["required"].remove("hypotheses")
        schema["properties"]["claims"] = obj(
            **{
                k: obj(spans=array(enum([x["id"] for x in v])), text=string)
                for k, v in data["groups"].items()
            }
        )
        return schema
    if task == "anchored":
        schema = output("synthesis", data, hosted=hosted)
        schema["properties"]["claims"] = array(
            obj(span=enum([x["id"] for x in data["spans"]]), text=string), maxItems=len(passages)
        )
        return schema
    if task == "team_clarify":
        return obj(questions=array(string, minItems=data["count"], maxItems=data["count"]))
    if task == "team_plan":
        return obj(questions=array(string, minItems=2, maxItems=5))
    if task == "team_alternative":
        return obj(interpretation=string, unknown=string, evidence=array(pid, minItems=1))
    if task == "team_challenge":
        from ..workflow.uncertainty import FIELDS as challenge_fields

        return obj(
            objection=string,
            test=string,
            evidence=array(pid, minItems=1),
            uncertainty=obj(**{k: string for k in challenge_fields}),
        )
    if task == "team_evaluate":
        return obj(
            design=obj(
                kind=enum(["opportunity", "missing", "answered", "uncertain"]),
                prediction=enum(["higher", "lower", "equal", "unknown"]),
                refutation=enum(
                    ["at_most", "at_least", "different", "higher", "lower", "equal", "unknown"]
                ),
                aligned={"type": "boolean"},
                outcome=string,
                controls=string,
                failure=string,
            ),
            verdict=enum(["ready", "revise"]),
            reason=string,
            action=string,
            evidence=array(pid, minItems=1),
        )
    if task in ("evidence_plan", "team_extract"):
        return obj(
            **{
                key: obj(span=enum([x["id"] for x in group]), point=string, limit=string)
                for key, group in data["groups"].items()
            }
        )
    if task == "claim_review":
        if data["phase"] == "verify":
            return obj(decision=enum(["keep", "replace"]), reason=string)
        return obj(span=enum([v["id"] for v in data["spans"]]), wording=string, reason=string)
    if task == "stage_review":
        if data.get("targets") and data.get("spans"):
            return obj(
                target=enum([t["id"] for t in data["targets"]]),
                span=enum([x["id"] for x in data["spans"]]),
                question=string,
                answer=string,
                correction=string,
            )
        return obj(question=string, answer=string, passage_id=pid)
    if task in ("coherence", "style", "topology"):
        from ..assurance.auditors import observations

        claims = [v["id"] for v in data.get("draft", data).get("claims", []) if "id" in v]
        claims.extend(f"gap-{i + 1}" for i, _ in enumerate(data.get("draft", data).get("gaps", [])))
        verdicts = (
            ["supported", "contradicted", "category mismatch", "insufficient"]
            if task == "coherence"
            else ["pass", "flag"]
        )
        issue = obj(
            claim_id=enum(claims) if claims else string,
            category=string,
            severity=enum(["warning", "critical"]),
            rationale=string,
            repair={"anyOf": [{"type": "null"}, obj(before=string, after=string)]},
        )
        if data.get("section_review") and task == "coherence":
            # A factual diagnosis can cite the source but cannot rewrite it.
            # Leave factual edits to the reviewer on the manuscript revision path.
            issue["properties"]["repair"] = {"type": "null"}
        if (hosted or data.get("section_review")) and task == "style":
            # Only a human can rewrite free text in a submitted manuscript. Constrain
            # small-model deletion proposals to unquoted, unique UI commands.
            from ..assurance.findings import UI_LABEL, unquoted

            labels = set()
            for claim in data.get("draft", data).get("claims", []):
                text = claim["text"]
                for label in UI_LABEL.findall(unquoted(text)):
                    if text.count(label) == 1:
                        labels.add(label)
            patch = {"type": "null"}
            if labels:
                patch = {"anyOf": [patch, obj(before=enum(sorted(labels)), after={"const": ""})]}
            issue["properties"]["repair"] = patch
        if hosted:
            return obj(
                rationale=string,
                evidence_ids=array(pid, minItems=1),
                verdict=enum(verdicts),
                findings=array(issue),
            )
        # Give the local decoder room to describe the evidence before choosing a verdict.
        focus = observations(task, data)
        base = {"observations": {"const": focus}} if focus else {}
        base.update(rationale=string, evidence_ids=array(pid, minItems=1))
        if task == "coherence" and any("source_metrics" in r for r in focus or []):
            # Let the small decoder inspect and describe a transfer before naming its verdict.
            return {
                "anyOf": [
                    obj(**base, findings={"const": []}, verdict=enum(verdicts[:1])),
                    obj(**base, findings=array(issue, minItems=1), verdict=enum(verdicts[1:])),
                ]
            }
        return {
            "anyOf": [
                obj(**base, verdict=enum(verdicts[:1]), findings={"const": []}),
                obj(**base, verdict=enum(verdicts[1:]), findings=array(issue, minItems=1)),
            ]
        }
    if task == "ingest":
        return obj(evidence=array(obj(construct=string, metric=string), minItems=1))
    if task == "matrix":
        fields = [
            "claim",
            "theory",
            "construct",
            "mechanism",
            "intervention",
            "comparator",
            "population",
            "outcome",
            "estimate",
            "uncertainty",
            "limitations",
            "relation",
        ]
        return obj(
            rows=array(
                obj(passage_id=pid, **dict.fromkeys(fields, string)),
                minItems=len(passages),
                maxItems=len(passages),
            )
        )
    if task == "graph":
        claims = [v["claim_id"] for v in data["passages"]]
        # Additional concept IDs have their own namespace. A metric name such as
        # Recall@5 alone supplies no numeric estimate for a constraint.
        auxiliary = [f"concept-{i + 1}" for i in range(12)]
        numeric = any(re.search(r"(?<![\w@])\d", p.get("text", "")) for p in data["passages"])
        condition = [
            "metric",
            "unit",
            "left",
            "right",
            "population",
            "dataset_version",
            "split",
            "protocol",
            "estimate_id",
            "uncertainty",
            "qualifier",
        ]
        rule = obj(
            claim_id=enum(claims),
            passage_id=pid,
            op=enum(["=", "<", "<=", ">", ">="]),
            value={"type": "number"},
            cap={"type": ["integer", "null"]},
            **dict.fromkeys(condition, string),
        )
        if hosted:
            rule["properties"]["op"]["enum"].append("between")
            rule["properties"].update(
                upper={"type": ["number", "null"]},
                rounding={"type": ["integer", "null"]},
                ambiguous={"type": "boolean"},
            )
            rule["required"] = list(rule["properties"])
            guidance = {
                "cap": "For 'at N words per session' use integer N. Use null for an unstated word limit.",
                "estimate_id": "Use the named study or run for the same estimate across passages, even if statements disagree. Never derive from passage IDs, claim IDs or results. Use unknown if absent.",
                "protocol": "Protocol name and version only. Store run and word limit separately.",
                "metric": "Only the measure being compared. Directions and conditions have separate fields.",
                "qualifier": "Shared additional restriction for this estimate. Use unqualified if there is no additional restriction. Never leave blank.",
                "rounding": "Decimal places of rounded point estimates only. Always null for inequalities and intervals.",
                "uncertainty": "Use unknown when no uncertainty is reported. Never leave blank.",
            }
            for key, description in guidance.items():
                rule["properties"][key] = {**rule["properties"][key], "description": description}
        return obj(
            claims=array(
                obj(passage_id=pid, claim=string), minItems=len(passages), maxItems=len(passages)
            ),
            nodes=array(
                obj(
                    id=enum(auxiliary),
                    type=enum(["construct", "hypothesis", "experiment"]),
                    label=string,
                )
            ),
            relations=array(
                obj(
                    source=enum(passages + claims + auxiliary),
                    target=enum(claims + auxiliary),
                    type=enum(["supports", "contradicts", "qualifies", "measures", "derived-from"]),
                    passage_id=pid,
                )
            ),
            rules=array(rule) if numeric or hosted else {"const": []},
        )
    if hosted and task in ("baseline", "original"):
        # Do not prevent a model from inventing a citation in the measured drafts.
        return None
    if task in ("synthesis", "baseline", "original"):
        return obj(
            claims=array(obj(passage_id=pid, text=string, quote=string), maxItems=len(passages)),
            counterevidence=array(pid),
            limitations=array(string),
            gaps=array(string),
            gap_evidence=array(
                obj(
                    support=array(pid, minItems=1), against=array(pid), scope=string, missing=string
                )
            ),
            hypotheses=array(string),
            tests=array(string),
        )
    return None
