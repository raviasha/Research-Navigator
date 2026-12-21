"""Offline M37 and M38 export. Only public.json is suitable for inclusion in the app."""

import sys
from collections import Counter
from html import escape
from pathlib import Path

from . import researcher_trial as rt
from .hypothesis_report import blind

LABELS = {
    "A": "Mini single prompt",
    "B": "Mini with mini review",
    "C": "Mini with Astra review",
    "D": "Astra single prompt",
}


def attempts_html(trace):
    pages = []
    for i, attempt in enumerate(trace["attempts"], 1):
        pages.append(f"<details><summary>Compare attempt {i} with the original</summary>")
        changes = [k for k, v in attempt["proposal"].items() if v != trace["baseline"][k]]
        if not changes:
            pages.append("<p>Original retained.</p>")
        for k in changes:
            pages.append(
                f"<p><b>{escape(k)}</b></p><p>Original · {escape(trace['baseline'][k])}</p><p>Attempt · {escape(attempt['proposal'][k])}</p>"
            )
        pages.append(
            "<p>Lost qualifications · "
            + escape(", ".join(attempt["verification"]["losses"]) or "None flagged")
            + "</p>"
        )
        pages.append(
            "<p>New flags · " + escape(", ".join(attempt["defects"]) or "None") + "</p></details>"
        )
    return "".join(pages)


def export(source, folder, home, dest, pool=None):
    packet = rt.ad.frozen(pool, home) if pool else None
    actions = rt.load(folder / "design.json")["plan"].get("milestone") == "M38"
    report = rt.trial(source, folder, home, replay=True, actions=actions, pool=pool)
    topics = rt.t.corpus(source, True)
    rows = [rt.load(folder / f"topic-{i}.json") for i in range(10)]
    # Only read the calls already verified by protocol replay. Two baselines,
    # two dialogues (five Q/A pairs, revision and closing review), then grading.

    counts = Counter()
    for i, row in enumerate(rows):
        sequence = ["A", "D"]
        for arm in "BC":
            trace = row[arm].get("resolution")
            extra = (
                (
                    len(trace["attempts"])
                    + int(any(v["action"] == "revise" for v in trace["plan"].values()))
                )
                if trace
                else 0
            )
            sequence.extend([arm] * (len(rt.r.STAGES) * 2 + 2 + extra))
        grades = {rt.g.digest(a["proposal"]): len(a["grades"]) for a in row.values()}
        for j, arm in enumerate([*sequence, *(["Grader"] * sum(grades.values()))]):
            receipt = rt.load(folder / f"{i}-{j:02}.json")["receipt"]
            counts[arm, receipt["model"], receipt["task"]] += 1
    rt.check(sum(counts.values()) == report["calls"], "Unexpected role counts")
    report["roles"] = [
        {"arm": a, "model": m, "task": k, "count": v} for (a, m, k), v in sorted(counts.items())
    ]
    dest.mkdir(exist_ok=False)
    blind(
        topics,
        [{"arms": {k: v["proposal"] for k, v in row.items()}} for row in rows],
        dest / "blind",
        rt.g.digest([rt.design(), rows]),
        arms="ABCD",
        cases=[{**rt.ad.augmented(t, packet[i]), "task": "discovery"} for i, t in enumerate(topics)]
        if packet
        else None,
    )
    pages = [
        """<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width, initial-scale=1">
<title>M37 | Research Navigator</title><style>body{font:17px/1.55 system-ui;margin:5% auto;padding:0 4%;max-width:860px;color:#193448;background:#f7fafb}summary{cursor:pointer;color:#076755;font-weight:650}details{padding:1em;background:white;margin:.65em 0;border:1px solid #bed5da;border-radius:.6em}blockquote{border-left:3px solid #247365;padding-left:1em}h2{margin-top:2em}b{color:#075c63}</style>
<h1>Who should question the draft?</h1><p>Ten paired topics · 20 ICML abstracts · two blind GPT-4o mini ratings per distinct answer. Human review pending. B and C use the same draft A. Each reviewer asks five questions and checks the revision.</p>"""
    ]
    for k, label in LABELS.items():
        pages.append(f"<p><b>{k} · {label}</b> &nbsp; {report['means'][k]}/100</p>")
    for k, p in report["pairs"].items():
        pages.append(
            f"<div>{k[0]} minus {k[1]} · {p['difference']:+g} points [{p['low']}, {p['high']}] · {p['wins']} wins, {p['ties']} ties, {p['losses']} losses</div>"
        )
    pages.append(
        "<p>Paired bootstrap 95% intervals. Model preferences and reuse of topics limit generalization. Only the reviewed abstracts define the gap.</p>"
    )
    if actions:
        pages[0] = pages[0].replace("M37 |", "M38 |")
        pages.append(
            "<p>Each objection gets a targeted revision, a defense, a request for new literature or a human escalation. Requests remain open. No additional evidence was fetched.</p>"
        )
    if packet:
        report["evidence"] = rt.g.digest(packet)
        pages[0] = (
            pages[0]
            .replace("M37 |", "M39 |")
            .replace("20 ICML abstracts", "20 ICML abstracts plus matched supplementary extracts")
            .replace("GPT-4o mini ratings", "GPT-4.1 ratings")
        )
        pages = [p.replace("reviewed abstracts", "reviewed sources") for p in pages]
        pages.append(
            "<p>Search was driven by earlier open questions before generation. Each arm saw the same passages. Textual similarity is not confirmation.</p>"
        )
    actions = actions or packet is not None
    report["topics"] = []
    for i, (topic, row) in enumerate(zip(topics, rows, strict=True), 1):
        item = {
            "question": topic["question"],
            "scores": {k: v["score"] for k, v in row.items()},
            "reviews": [],
        }
        report["topics"].append(item)
        pages.append(f"<h2>{i}. {escape(topic['question'])}</h2>")
        for j, paper in enumerate(topic["papers"], 1):
            pages.append(
                f"<details><summary>S{j} · {escape(paper.get('title', 'Source'))}</summary><p>{escape(paper['abstract'])}</p>{escape(paper.get('url', ''))}</details>"
            )
        if packet:
            search = packet[i - 1]
            item["retrieved"] = [
                {key: p[key] for key in ("key", "title", "url", "locator", "matched_queries")}
                for p in search["selected"]
            ]
            item["unmatched"] = search["unmatched"]
            for p in search["selected"]:
                pages.append(
                    f"<details><summary>{escape(p['key'])} · {escape(p['title'])} · {escape(p['locator'])}</summary><p>{escape(p['text'])}</p><p>Search trigger · {escape(search['queries'][p['trigger']])}</p>{escape(p['url'])}</details>"
                )
        for k, label in LABELS.items():
            a = row[k]
            pages.append(f"<details><summary>{k} · {label} · {a['score']}/100</summary>")
            changed = [f for f in rt.h.FIELDS if a["proposal"][f] != row["A"]["proposal"][f]]
            if "turns" in a:
                pages.append(
                    "<p>Changes from A · " + (", ".join(changed) or "No fields changed") + "</p>"
                )
            for field, value in a["proposal"].items():
                pages.append(f"<p><b>{escape(field.title())}</b> · {escape(value)}</p>")
            for alert in a["alerts"].values():
                pages.append(f"<p>Flag · {escape(alert)}</p>")
            for grade in a["grades"]:
                marks = " · ".join(f"{name} {grade[name]}/2" for name in rt.h.W)
                pages.append(
                    f"<p>Blind rating {grade['score']} · {escape(grade['reason'])}<br><small>{marks}</small></p>"
                )
            if "turns" in a:
                item["reviews"].append(
                    {
                        "label": label,
                        "changed": changed,
                        "status": a["close"]["status"],
                        "anchors": sum(t["anchored"] for t in a["turns"]),
                    }
                )
                if actions:
                    trace = a["resolution"]
                    pages.append(attempts_html(trace))
                    item["reviews"][-1]["actions"] = [
                        d["action"] for d in trace["decisions"].values()
                    ]
                    item["reviews"][-1]["pending"] = len(trace["pending"])
                    pages.append(
                        f"<p>{len(trace['pending'])}/5 objections pending · {len(trace['attempts'])} fresh assessments</p>"
                    )
                for j, turn in enumerate(a["turns"], 1):
                    if actions:
                        d = trace["decisions"][f"Q{j}"]
                        v = d["verification"]
                        planned = trace["plan"][f"Q{j}"]
                        pages.append(
                            f"<h4>Q{j} · {escape(d['action'])}</h4><p>Initial plan · {escape(planned['action'])} · {escape(planned['field'])} · {escape(planned['reason'])}</p><p>{escape(d['request'])}</p><p>Assessment · {escape(v['reason'])}</p><blockquote>{escape(v['target'])} {escape(v['excerpt'])}</blockquote>"
                        )
                    q = turn["challenge"]
                    ans = turn["response"]
                    pages.append(
                        f"<details><summary>{escape(turn['stage'])}</summary><p>{escape(q['prior'])} · {escape(q['reason'])}</p><b>{escape(q['question'])}</b><p>{escape(ans['answer'])}</p><blockquote>{escape(ans['source'])} · {escape(ans['quote'])} · {'exact match' if turn['anchored'] else 'unverified'}</blockquote></details>"
                    )
                pages.append(
                    f"<p>Simulated review · {escape(a['close']['status'])} · {escape(a['close']['reason'])}</p>"
                )
            pages.append("</details>")
    for k in "BC":
        unchanged = sum(row["A"]["proposal"] == row[k]["proposal"] for row in rows)
        holds = sum(row[k]["close"]["status"] != "resolved" for row in rows)
        pages.insert(
            5,
            f"<p>{k} · {unchanged}/10 drafts unchanged · {holds}/10 with outstanding concerns</p>",
        )
    rt.t.record(dest / "public.json", {"result": report})
    (dest / "Report.html").write_text("\n".join(pages))


if __name__ == "__main__":
    export(*map(Path, sys.argv[1:]))
