"""M39 · fixed evidence snapshots for a matched research simulation."""

import json
from pathlib import Path

from ..evidence.adaptive import retrieve
from ..models.gateway import digest
from ..workflow.graph import check
from .hypothesis_trial import question

EVALUATOR = "gpt-4.1-2025-04-14"


def prepare(topics, docs, queries):
    check(len(queries) == len(topics), "Missing question set")
    packet = []
    for i, (topic, qs) in enumerate(zip(topics, queries, strict=True)):
        # Each pair is linked to two adjacent candidates in the approved catalogue.
        group = docs[2 * i : 2 * i + 2] + docs[20 + 2 * i : 22 + 2 * i]
        original = question(topic)
        lookup = {d["id"]: d for d in group}
        result = retrieve(group, qs, original["sources"])
        for j, p in enumerate(result["selected"], 1):
            doc = lookup[p["source_id"]]
            p.update(title=doc["title"], url=doc["url"], key=f"E{j}")
        packet.append(result)
    return packet


def frozen(path, home):
    approval = home / "m39-approved-evidence.sha256"
    check(approval.is_file(), "Public evidence snapshot approval missing")
    packet = json.loads(Path(path).read_text())
    check(
        len(packet) == 10 and digest(packet) == approval.read_text().strip(),
        "Evidence snapshot differs from approved public selection",
    )
    return packet


def augmented(topic, entry):
    case = question(topic)
    for p in entry["selected"]:
        case["sources"][p["key"]] = p["title"] + " · " + p["locator"] + "\n" + p["text"]
    return case


def validate_role(route, task):
    allowed = {
        "m34_grade": {"specialist"},
        "response_verify": {"specialist"},
        "m37_question": {"mini", "frontier"},
        "m37_close": {"mini", "frontier"},
        "m34_write": {"mini", "frontier"},
        "m37_answer": {"mini"},
        "response_patch": {"mini"},
        "objection_plan": {"mini"},
    }
    check(route in allowed.get(task, set()), "Unapproved evaluator or generation route")
