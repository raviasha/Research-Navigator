"""Local-only simulated reviewer CLI. Store the transcript outside source control."""

import argparse
import json
import os
import secrets
from pathlib import Path

from ..models import gateway
from ..workflow import dialogue
from ..workflow.graph import check
from . import m50


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "packet", type=Path, help="JSON with docs (ingested public sources) and anchors (S1 and S2)"
    )
    parser.add_argument("folder", type=Path)
    parser.add_argument("--action", choices=["ask", "hold", "accept"])
    parser.add_argument("--reason")
    parser.add_argument("--max-questions", type=int, help="Maximum per simulated stage")
    args = parser.parse_args()
    saved = args.folder / "protocol.json"
    cap = args.max_questions
    if cap is None and saved.exists():
        cap = json.loads(saved.read_text())["cap"]
    check(type(cap) is int and cap > 0, "Specify --max-questions for a new simulation")
    check(os.getenv("RN_OFFLINE") == "1", "Offline mode required")
    packet = json.loads(args.packet.read_text())
    docs = packet["docs"]
    anchors = packet["anchors"]
    check(
        set(anchors) == {"S1", "S2"}
        and all(
            any(
                p["text"] == a
                for d in docs
                if not d.get("private") and not d.get("excluded")
                for p in d["passages"]
                if not p.get("rejected") and p["id"] not in d.get("rejected", [])
            )
            for a in anchors.values()
        ),
        "Use exact public anchor passages",
    )
    check(all(not d.get("private") for d in docs), "Public trial only")
    root = args.folder
    root.mkdir(mode=0o700, parents=True, exist_ok=True)
    g = gateway.Gateway(root)

    def write(name, obj):
        with (root / name).open("x") as stream:
            json.dump(obj, stream, indent=2, ensure_ascii=False)

    def freeze(name, obj):
        if (root / name).exists():
            check(json.loads((root / name).read_text()) == obj, "Trial context changed")
        else:
            write(name, obj)

    freeze(
        "protocol.json", dict(**m50.PROTOCOL, cap=cap, docs=gateway.digest(docs), anchors=anchors)
    )
    if (root / "blinded.json").exists():
        return
    history = []
    index = 0

    def dispatch(role, task, prompt, data):
        nonlocal index
        index += 1
        stem = f"{index:02}-{role}"
        freeze(stem + ".json", {"prompt": prompt, "task": task, "data": data})
        path = root / (stem + ".out")
        if path.exists():
            return json.loads(path.read_text())
        if role == "researcher":
            if not args.action:
                print("Awaiting simulation decision", root / (stem + ".json"))
                raise SystemExit(0)
            result = dialogue.decision(
                {"action": args.action, "reason": args.reason}, data["remaining"]
            )
            args.action = None
        else:
            receipts = []
            try:
                result = g.ask("local", task, prompt, data, False, receipts)
            finally:
                write(stem + "-" + secrets.token_hex(4) + ".receipt", receipts)
        write(path.name, result)
        return result

    try:
        pair = m50.run(docs, anchors, dispatch, history, cap=cap)
        if pair[1]:
            index_first = secrets.randbelow(2)
            write(
                "blinded.json",
                dict(
                    question=m50.QUESTION,
                    **anchors,
                    first=pair[index_first],
                    second=pair[1 - index_first],
                    rubric=m50.JUDGE,
                ),
            )
            write("key.json", {"first": "Navigator" if index_first else "Single"})
    finally:
        (root / "history.json").write_text(json.dumps(history, indent=2))


if __name__ == "__main__":
    main()
