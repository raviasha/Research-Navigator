"""M40 receipt replay, redacted aggregate, local inspection and shuffled packets."""

import re
import sys
from collections import Counter
from html import escape
from pathlib import Path
from statistics import mean

from ..workflow.graph import check
from . import funding as f
from . import researcher_trial as rt
from .hypothesis_report import blind


def preserved_words(excerpt, text):
    """A review aid only. A new negation or qualification can still reverse meaning."""
    tokens = re.findall(r"\w+", excerpt.casefold())
    candidate = re.findall(r"\w+", text.casefold())
    return bool(tokens) and any(
        candidate[i : i + len(tokens)] == tokens for i in range(len(candidate))
    )


def cost_role(task):
    if task == "m34_write":
        return "shared"
    if task in ("m34_grade", "m40_fund"):
        return "evaluation"
    if task in f.TASKS["frontier"]:
        return "researcher"
    check(
        task
        in {
            "m41_loss",
            "m41_check",
            "m43_integrity",
            "m43_compare",
            "m44_classify",
            "m44_confirm",
            "m45_assess",
            "m46_assess",
            "m46_predict",
        }
        or task in f.TASKS["mini"],
        "Unrecognized role",
    )
    return "workflow"


def export(source, pool, folder, home, dest):
    milestone = rt.load(folder / "design.json")["plan"]["milestone"]
    result = rt.trial(
        source,
        folder,
        home,
        replay=True,
        two_way=True,
        pool=pool,
        repairing=milestone == "M41",
        competing=milestone == "M43",
        classified=milestone == "M44",
        individual=milestone == "M45",
        guided=milestone == "M46",
    )
    packet = rt.ad.frozen(pool, home)
    topics = rt.t.corpus(source, True)
    cases = [rt.ad.augmented(t, packet[i]) for i, t in enumerate(topics)]
    rows = [rt.load(folder / f"topic-{i}.json") for i in range(10)]
    costs = Counter()
    counts = Counter()
    for path in sorted(folder.glob("?-??.json")):
        i = int(path.name[0])
        item = rt.load(path)
        rec = item["receipt"]
        task = rec["task"]
        role = cost_role(task)
        costs[role] += rec["cost"]
        counts[task] += 1
        data = item["request"]["data"]
        check(data["sources"] == cases[i]["sources"], "Changed sources")
        if role == "evaluation":
            clean = {"proposal"} if task == "m34_grade" else {"X", "Y"}
            check(
                set(data) == set(cases[i]) | clean
                and data["statement"] == cases[i]["statement"]
                and all(data[k] in rows[i]["proposals"].values() for k in clean),
                "Evaluation context leak",
            )
    check(sum(counts.values()) == result["calls"], "Unexpected receipt count")
    result.update(
        costs=dict(costs),
        counts=dict(counts),
        topics=[],
        dimensions={
            k: {
                d: mean(sum(g[d] for g in row["grades"][k]) * w / 4 for row in rows)
                for d, w in f.h.W.items()
            }
            for k in "AN"
        },
    )
    dest.mkdir(exist_ok=False)
    blind(
        topics,
        [{"arms": r["proposals"]} for r in rows],
        dest / "blind",
        rt.g.digest(rows),
        arms="AN",
        cases=[{**c, "task": "discovery"} for c in cases],
    )
    choices = []
    pages = [
        """<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width, initial-scale=1">
<title>M40 | Research Navigator</title><style>body{margin:4% auto;max-width:920px;padding:0 4%;background:#f5f8f8;color:#162f43;font:17px/1.55 system-ui}details{background:white;border:1px solid #d0dfdf;border-radius:10px;padding:1em;margin:10px 0}summary{cursor:pointer;color:#026761;font-weight:650}blockquote{padding:0 12px;border-left:3px solid #03645f}h2{margin-top:2em}small{color:#426374}</style>
<h1>Does researcher review improve a mini proposal?</h1><p>A · Single prompt. N · Navigator. Both start from the same GPT-4o mini draft. Astra questions N and grades each distinct proposal twice in separate calls. The evaluator has the same model identity as the simulated researcher. Human review remains open.</p>"""
    ]
    pages[0] = pages[0].replace("M40 |", milestone + " |")
    if milestone in ("M43", "M44", "M45", "M46") and all(row["withheld"] for row in rows):
        pages.append(
            "<blockquote><b>All recommendations withheld.</b> Both arms contain the starting drafts. Identical scores cannot establish whether revision improved a hypothesis. No funding votes were cast.</blockquote>"
        )
    p = result["paired"]
    pages.append(
        f"<h2>Single {result['means']['A']} · Navigator {result['means']['N']}</h2><p>N minus A · {p['difference']:+g} points. Topic bootstrap interval [{p['low']}, {p['high']}]. {p['wins']} wins, {p['ties']} ties, {p['losses']} losses.</p>"
    )
    pages.append(
        "<h3>Funding judgments in both orders</h3><p>"
        + " · ".join(f"{k} {v}" for k, v in result["votes"].items())
        + "</p><p>Split means that the two calls disagree after restoring identities. The comparison is advisory. Identical proposals share ratings.</p>"
    )
    pages.append(
        "<p>Estimated USD · " + " · ".join(f"{k} {v:.5f}" for k, v in costs.items()) + "</p>"
    )
    for i, (row, case) in enumerate(zip(rows, cases, strict=True)):
        a, n = row["proposals"]["A"], row["proposals"]["N"]
        changed = [k for k in a if a[k] != n[k]]
        result["topics"].append(
            {
                "question": case["statement"],
                "scores": row["scores"],
                "preference": row["preference"],
                "changed": changed,
                "pending": len(row["pending"]),
                "status": row["closing"]["status"],
                "follow": bool(row["follow"]),
                "anchors": sum(v["anchored"] for v in row["observations"].values()),
            }
        )
        pages.append(
            f"<h2>{i + 1} · {escape(case['statement'])}</h2><p>Funding · {row['preference']} · Pending {len(row['pending'])} · Closing review {escape(row['closing']['status'])}</p>"
        )
        for k, val in case["sources"].items():
            pages.append(f"<details><summary>{escape(k)} · Evidence</summary><p>{escape(val)}</p>")
            if k in row["observations"]:
                ob = row["observations"][k]
                pages.append(
                    f"<blockquote>{escape(ob['quote'])}</blockquote><p>{escape(ob['choice'])} · {escape(ob['reason'])} · Exact anchor {ob['anchored']}</p>"
                )
            pages.append("</details>")
        for arm in "AN":
            pages.append(f"<details><summary>{arm} · {row['scores'][arm]}/100</summary>")
            for field, value in row["proposals"][arm].items():
                pages.append(
                    f"<p><b>{escape(field)}{' · changed' if field in changed else ''}</b> · {escape(value)}</p>"
                )
            for grade in row["grades"][arm]:
                pages.append(
                    f"<blockquote>{grade['score']} · {escape(grade['reason'])}<br><small>"
                    + " · ".join(f"{k} {grade[k]}/2" for k in f.h.W)
                    + "</small></blockquote>"
                )
            pages.append("</details>")
        if milestone in ("M43", "M44", "M45", "M46"):
            stages = [s["resolution"] for s in (row["initial"], row["follow"]) if s]
            options = []
            for round_no, stage in enumerate(stages, 1):
                for j, item in enumerate(stage["options"]):
                    audit = item["audit"]
                    proposal = item["proposal"]
                    options.append(
                        {
                            "round": round_no,
                            "strategy": item.get("strategy", "starting draft"),
                            "id": rt.g.digest(proposal),
                            "proposal": proposal,
                            "blocks": item["blocks"],
                            "audit": audit,
                            **(
                                {
                                    "screen": item.get("screen"),
                                    "delta": item.get("delta"),
                                    "decision": stage["selection_reason"],
                                    **(
                                        {k: item[k] for k in ("prediction", "questions")}
                                        if milestone == "M46"
                                        else {}
                                    ),
                                }
                                if milestone in ("M45", "M46")
                                else {}
                            ),
                            "requests": item.get("requests", []),
                            "reviews": item.get("reviews", []),
                            "selected": stage["selected"] == j,
                            "warnings": stage["verification"]["flags"]
                            if stage["selected"] == j
                            else [],
                        }
                    )
                    status = (
                        "Blocked"
                        if item["blocks"]
                        else "Round selection"
                        if stage["selected"] == j
                        else "Alternative"
                    )
                    pages.append(
                        f"<details><summary>Round {round_no} · {escape(item.get('strategy', 'starting draft'))} · {status}</summary>"
                    )
                    for key in (
                        "hypothesis",
                        "gap",
                        "test",
                        "falsifier",
                        "feasibility",
                        "uncertainty",
                    ):
                        pages.append(f"<p>{key} · {escape(proposal[key])}</p>")
                    pages.append(
                        f"<p>Strength · {escape(audit['strength'])}</p><p>Limitation · {escape(audit['limitation'])}</p><blockquote>{escape(audit['source'])} · {escape(audit['quote'])}</blockquote>"
                    )
                    for finding in audit.get("findings", []):
                        pages.append(
                            f"<p><b>{escape(finding['field'])} · {escape(finding['disposition'])}</b> · {escape(finding['claim'])}</p><p>{escape(finding['reason'])}</p>"
                        )
                        if finding["cited"]:
                            pages.append(
                                f"<blockquote>{escape(finding['source'])} · {escape(finding['quote'])}</blockquote>"
                            )
                        if finding["confirmation"]:
                            pages.append(
                                f"<p>Second check · {escape(finding['confirmation']['reason'])}</p>"
                            )
                    for request in item.get("requests", []):
                        pages.append(f"<p>Clarify · {escape(request)}</p>")
                    if milestone in ("M45", "M46"):
                        pages.append(f"<p>Round outcome · {escape(stage['selection_reason'])}</p>")
                        if screen := item.get("screen"):
                            pages.append(
                                f"<p>Mini screening · {screen['total']}/100 · separate from Astra grading</p>"
                            )
                            for d, v in screen["dimensions"].items():
                                pages.append(
                                    f"<p>{escape(d)} · {v}/2 · change {item['delta'][d]:+g}</p>"
                                )
                            for rating in screen["ratings"]:
                                pages.append(
                                    f"<blockquote>{rating['score']}/100 · {escape(rating['reason'])}</blockquote>"
                                )
                    for review in item.get("reviews", []):
                        pages.append(f"<p>{review['merit']}/10 · {escape(review['reason'])}</p>")
                    pages.append("<p>" + escape(", ".join(item["blocks"])) + "</p></details>")
            choices.append(
                {
                    "question": case["statement"],
                    "sources": case["sources"],
                    "options": options,
                    "pending": row["pending"],
                    "final": None if row["withheld"] else rt.g.digest(n),
                }
            )
            result["topics"][-1].update(
                versions=len(options),
                blocked=sum(bool(x["blocks"]) for x in options),
                skipped=sum(len(stage["skipped"]) for stage in stages),
                withheld=row["withheld"],
            )
            if milestone in ("M44", "M45", "M46"):
                result["topics"][-1]["clarifications"] = sum(len(x["requests"]) for x in options)
            if milestone in ("M45", "M46"):
                result["topics"][-1]["decisions"] = [s["selection_reason"] for s in stages]
            if row["withheld"]:
                pages.append(
                    "<p>Withheld. The unchanged draft remains in the scoring denominator only.</p>"
                )
        if milestone == "M41":
            stages = [s["resolution"] for s in (row["initial"], row["follow"]) if s]
            result["topics"][-1]["attempts"] = sum(len(s["attempts"]) for s in stages)
            result["topics"][-1]["flagged"] = sum(
                len(a["verification"]["flags"]) for s in stages for a in s["attempts"]
            )
            result["topics"][-1]["rounds"] = [
                {
                    "versions": len(s["attempts"]),
                    "open": len(s["pending"]),
                    "changed": s["selection"] == "revision",
                }
                for s in stages
            ]
            for i, stage in enumerate(stages, 1):
                pages.append(
                    f"<details><summary>Round {i} · {stage['selection']} · {len(stage['pending'])} pending before combined review</summary>"
                )
                for key, decision in stage["decisions"].items():
                    pages.append(
                        f"<p><b>{escape(key)} · {escape(decision['action'])}</b> · {escape(decision['verification']['criticism'])}</p><p>{escape(decision['request'])}</p>"
                    )
                pages.append("</details>")
                for j, attempt in enumerate(stage["attempts"], 1):
                    v = attempt["verification"]
                    pages.append(
                        f"<details><summary>Round {i} · version {j} · {len(v['pending'])} unresolved</summary>"
                    )
                    for key, value in attempt["proposal"].items():
                        if value != stage["baseline"][key]:
                            pages.append(
                                f"<p>{escape(key)} before · {escape(stage['baseline'][key])}</p>"
                            )
                            pages.append(f"<p><b>{escape(key)}</b> · {escape(value)}</p>")
                    for flag in v["flags"]:
                        located = flag["excerpt"] in stage["baseline"].get(
                            flag["field"], ""
                        ) and bool(flag["excerpt"].strip())
                        retained = located and preserved_words(
                            flag["excerpt"], attempt["proposal"][flag["field"]]
                        )
                        pages.append(
                            f"<p>Possible loss · same word sequence retained {retained} · {escape(flag['field'])} · located {located} · {escape(flag['excerpt'])} · {escape(flag['reason'])}</p>"
                        )
                    for key, item in v["rows"].items():
                        pages.append(
                            f"<p>{escape(key)} · {escape(item['choice'])} · {escape(item['excerpt'])} · {escape(item['reason'])}</p>"
                        )
                    pages.append("</details>")
        for turn in row["initial"]["turns"]:
            pages.append(
                f"<details><summary>{escape(turn['stage'])}</summary><b>{escape(turn['challenge']['question'])}</b><p>{escape(turn['response']['answer'])}</p><blockquote>{escape(turn['response']['source'])} · {escape(turn['response']['quote'])} · Exact anchor {turn['anchored']}</blockquote></details>"
            )
        if follow := row["follow"]:
            pages.append(
                f"<details><summary>Follow-up · retained {follow['retained']}</summary><b>{escape(follow['question']['question'])}</b><p>{escape(follow['answer']['answer'])}</p></details>"
            )
        if milestone == "M41":
            pages.append(
                f"<p>Open questions after review · {escape(', '.join(row['pending']) or 'none')}</p>"
            )
            if follow:
                pages.append("<details><summary>Combined review against original</summary>")
                for key, item in follow["combined"]["rows"].items():
                    pages.append(
                        f"<p>{escape(key)} · {escape(item['choice'])} · {escape(item['reason'])}</p>"
                    )
                pages.append(
                    f"<p>Fields with possible losses · {escape(', '.join(follow['combined']['losses']) or 'none')}</p></details>"
                )
        pages.append(f"<p>Closing review · {escape(row['closing']['reason'])}</p>")
        for b in row["ballots"]:
            pages.append(
                f"<details><summary>X = {b['x']}, Y = {b['y']} · decision {b['mapped']}</summary><p>{escape(b['vote']['reason'])}</p><p>{escape(b['vote']['concern'])}</p></details>"
            )
    (dest / "Report.html").write_text("\n".join(pages))
    if choices:
        rt.t.record(dest / "Alternatives.json", choices)
    rt.t.record(dest / "public.json", {"result": result})


if __name__ == "__main__":
    export(*map(Path, sys.argv[1:]))
