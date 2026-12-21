"""Run an isolated local trial. No project, hosted dispatch or approval access."""

import argparse
import json
from pathlib import Path

from ..models.gateway import Gateway, digest
from .adjudication import KEY
from .comparison import CASES, OPTIONAL, freeze, run


def execute(folder: Path, repeats: int, enabled: list):
    manifest = freeze(repeats, enabled)
    folder.mkdir(exist_ok=False, parents=True)
    gateway = Gateway(folder / "runtime")

    def write(name, data):
        with (folder / name).open("x") as f:
            json.dump(data, f, ensure_ascii=False, allow_nan=False)

    write(
        "manifest.json",
        {"manifest": manifest, "hash": digest(manifest), "cases": CASES, "key_hash": digest(KEY)},
    )

    def save(slot):
        write(f"pair-{slot['repeat']}-{slot['case']}.json", slot)
        print(
            slot["repeat"],
            slot["case"],
            [(k, v["status"]) for k, v in slot["arms"].items()],
            flush=True,
        )

    def ask(task, system, payload, receipts):
        return gateway.ask("local", task, system, payload, True, receipts)

    run(manifest, ask, save)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--repeats", type=int, default=2)
    parser.add_argument("--enable", nargs="*", default=list(OPTIONAL), choices=OPTIONAL)
    parser.add_argument("--run-local", action="store_true", required=True)
    args = parser.parse_args()
    execute(args.folder, args.repeats, args.enable)
