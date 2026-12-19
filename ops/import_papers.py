"""E01. Check the two public papers locally. Download missing inputs only by explicit request."""

import argparse
import hashlib
import json
import os
from pathlib import Path

import httpx
import jsonschema

ROOT = Path(__file__).resolve().parents[1]


def prepare(row, folder, download):
    path = folder / row["file"]
    if path.is_file():
        content = path.read_bytes()
    elif not download or os.getenv("RN_OFFLINE") == "1":
        raise FileNotFoundError(f"Place the pinned PDF at {path} or use --download while online")
    else:
        response = httpx.get(row["url"], follow_redirects=False, timeout=40)
        response.raise_for_status()
        content = response.content
    if hashlib.sha256(content).hexdigest() != row["hash"]:
        raise ValueError(f"Unexpected digest for {path.name}. Review the version before import.")
    if not path.exists():
        with path.open("xb") as file:
            file.write(content)
    print("Verified", row["file"], row["hash"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--download", action="store_true")
    args = parser.parse_args()
    rows = json.loads((ROOT / "fixtures/corpus/manifest.json").read_text())
    jsonschema.validate(rows, json.loads((ROOT / "contracts/manifest.schema.json").read_text()))
    folder = ROOT / ".local/papers"
    folder.mkdir(parents=True, exist_ok=True)
    for row in rows:
        prepare(row, folder, args.download)


if __name__ == "__main__":
    main()
