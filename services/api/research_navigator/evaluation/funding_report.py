"""M40 receipt replay, redacted aggregate, local inspection and shuffled packets."""

import sys
from collections import Counter
from html import escape
from pathlib import Path
from statistics import mean

from ..workflow.graph import check
from . import funding as f
from . import researcher_trial as rt
from .hypothesis_report import blind


def cost_role(task):
    if task == "m34_write":
        return "shared"
    if task in ("m34_grade", "m40_fund"):
        return "evaluation"
    if task in f.TASKS["frontier"]:
        return "researcher"
    check(task in f.TASKS["mini"], "Unrecognized role")
    return "workflow"


def export(source, pool, folder, home, dest):
    result = rt.trial(source, folder, home, replay=True, two_way=True, pool=pool)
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
    pages = [
        """<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width, initial-scale=1">
<title>M40 | Research Navigator</title><style>body{margin:4% auto;max-width:920px;padding:0 4%;background:#f5f8f8;color:#162f43;font:17px/1.55 system-ui}details{background:white;border:1px solid #d0dfdf;border-radius:10px;padding:1em;margin:10px 0}summary{cursor:pointer;color:#026761;font-weight:650}blockquote{padding:0 12px;border-left:3px solid #03645f}h2{margin-top:2em}small{color:#426374}</style>
<h1>Does researcher review improve a mini proposal?</h1><p>A · Single prompt. N · Navigator. Both start from the same GPT-4o mini draft. Astra questions N and grades each distinct proposal twice in separate calls. The evaluator has the same model identity as the simulated researcher. Human review remains open.</p>"""
    ]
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
        for turn in row["initial"]["turns"]:
            pages.append(
                f"<details><summary>{escape(turn['stage'])}</summary><b>{escape(turn['challenge']['question'])}</b><p>{escape(turn['response']['answer'])}</p><blockquote>{escape(turn['response']['source'])} · {escape(turn['response']['quote'])} · Exact anchor {turn['anchored']}</blockquote></details>"
            )
        if follow := row["follow"]:
            pages.append(
                f"<details><summary>Follow-up · retained {follow['retained']}</summary><b>{escape(follow['question']['question'])}</b><p>{escape(follow['answer']['answer'])}</p></details>"
            )
        pages.append(f"<p>Closing review · {escape(row['closing']['reason'])}</p>")
        for b in row["ballots"]:
            pages.append(
                f"<details><summary>X = {b['x']}, Y = {b['y']} · decision {b['mapped']}</summary><p>{escape(b['vote']['reason'])}</p><p>{escape(b['vote']['concern'])}</p></details>"
            )
    (dest / "Report.html").write_text("\n".join(pages))
    rt.t.record(dest / "public.json", {"result": result})


if __name__ == "__main__":
    export(*map(Path, sys.argv[1:]))
