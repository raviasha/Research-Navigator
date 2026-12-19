"""M11 · P03 · T19. One pinned offline experiment on public release data.

The caller controls reviewer authorisation, persistence and admissibility.
No user-supplied repository, command, path or data enters the worker.
"""

import hashlib
import json
import math
import subprocess
import sys
import time
from pathlib import Path

ASSETS = Path(__file__).with_name("reproduction_assets")
DATA = ASSETS / "DatasaurusDozen.tsv"
WORKER = Path(__file__).with_name("reproduction_worker.py")
REPO = "https://github.com/jmatejka/same-stats-different-graphs"
COMMIT = "b4d82f3a2ff8ef5849fecbdfab6dccafccbc1370"
UPSTREAM = f"{REPO}/blob/{COMMIT}"
DATA_SHA = "62d417ba1fda3d4ea76f316827df88f9898c9436f70cb3b84130e93b64333096"
METHOD_SHA = "dd2ae015b712f1c406ce8ada766b637840ed8cc930bb7d0f9eb47837ff71356c"
WORKER_SHA = "18e949f7595b88b4ebaa1e8f774a7d8be8f4f251a49ce155fad115aebf3ab6f4"
GROUPS = {
    "away",
    "bullseye",
    "circle",
    "dino",
    "dots",
    "h_lines",
    "high_lines",
    "slant_down",
    "slant_up",
    "star",
    "v_lines",
    "wide_lines",
    "x_shape",
}
N = 142
TIMEOUT = 5
# Keep targets in integer hundredths. Float multiplication can move a target
# below the edge of its own bin.
CAPTION = {"mean_x": 5426, "mean_y": 4783, "sd_x": 1676, "sd_y": 2693, "pearson_r": -6}


def protocol() -> dict:
    """Public preflight. Does not read the coordinates or start a worker."""
    return {
        "id": "RN-DATASAURUS-F6-1",
        "title": "Same Stats, Different Graphs · Figure 6",
        "question": "Do 13 different point patterns share the five published statistics?",
        "paper": "https://justinmatejka.com/publication/same-stats/",
        "doi": "10.1145/3025453.3025912",
        "authors": "Justin Matejka and George Fitzmaurice · CHI 2017",
        "repository": f"{REPO}/tree/{COMMIT}",
        "commit": COMMIT,
        "data_url": f"{UPSTREAM}/samestats/datasets/generated/DatasaurusDozen.tsv",
        "data_sha256": DATA_SHA,
        "method_url": f"{UPSTREAM}/samestats/samestats.py#L110-L151",
        "method_sha256": METHOD_SHA,
        "worker_sha256": WORKER_SHA,
        "license": "MIT · © 2017 jmatejka",
        "license_url": f"{UPSTREAM}/LICENSE",
        "method": (
            "Recompute means, sample standard deviations and Pearson’s r from the released "
            "coordinates. Apply the authors’ floor rule to each value multiplied by 100."
        ),
        "scope": (
            "Figure 6 summary statistics across the Datasaurus Dozen, including the dinosaur "
            "seed. The check omits the simulated annealing that generated the patterns."
        ),
        "threshold": (
            "Require all 65 values to match the seed and the caption in exact hundredth bins. "
            "Also show truncation toward zero as a separate sensitivity check."
        ),
        "limits": (
            "One local CPU process, 5 seconds, 65,893 input bytes, no downloads or model calls. "
            "Stop on a changed file, incomplete sample or invalid measurement."
        ),
        "timeout_s": TIMEOUT,
        "cost_usd": 0,
        "expected": {k: v / 100 for k, v in CAPTION.items()},
        "groups": len(GROUPS),
        "n": N * len(GROUPS),
    }


def _checked(path: Path, expected: str) -> bytes:
    message = "Restore the pinned reproduction files before running this protocol."
    try:
        if path.is_symlink() or not path.is_file():
            raise ValueError(message)
        with path.open("rb") as source:
            data = source.read(66_000)
    except OSError:
        raise ValueError(message) from None
    if hashlib.sha256(data).hexdigest() != expected:
        raise ValueError(message)
    return data


def load_points() -> dict[str, list[tuple[float, float]]]:
    """Load only the public pinned TSV, retaining group and source order."""
    header, *lines = _checked(DATA, DATA_SHA).decode("ascii").splitlines()
    groups = {}
    for line in lines:
        name, x, y = line.split("\t")
        groups.setdefault(name, []).append((float(x), float(y)))
    if (
        header != "dataset\tx\ty"
        or groups.keys() != GROUPS
        or any(len(points) != N for points in groups.values())
    ):
        raise ValueError("The pinned release must contain 13 sets of 142 points.")
    return groups


def _compare(observations: dict, points: dict) -> dict:
    """Port is_error_still_ok. Apply the authors' binning before comparing to the seed."""
    if (
        not isinstance(observations, dict)
        or observations.keys() != GROUPS
        or any(
            not isinstance(values, dict)
            or values.keys() != CAPTION.keys()
            or any(type(v) not in (int, float) or not -100 <= v <= 100 for v in values.values())
            or not -1 <= values["pearson_r"] <= 1
            or min(values["sd_x"], values["sd_y"]) <= 0
            for values in observations.values()
        )
    ):
        raise ValueError("Missing or invalid Figure 6 measurements.")

    seed = {k: math.floor(v * 100) for k, v in observations["dino"].items()}
    rows = []
    equal = matched = truncated = 0
    for name, observed in observations.items():
        floor = {k: math.floor(v * 100) for k, v in observed.items()}
        trunc = {k: math.trunc(v * 100) for k, v in observed.items()}
        equal += sum(floor[k] == seed[k] for k in CAPTION)
        matched += sum(floor[k] == CAPTION[k] for k in CAPTION)
        truncated += sum(trunc[k] == CAPTION[k] for k in CAPTION)
        rows.append(
            {
                "dataset": name,
                "n": len(points[name]),
                "observed": observed,
                "floor": {k: v / 100 for k, v in floor.items()},
                "truncated": {k: v / 100 for k, v in trunc.items()},
            }
        )

    total = len(rows) * len(CAPTION)
    if matched == total:
        verdict = "reproduced"
        interpretation = "Every value shares its seed’s hundredth bin and matches Figure 6."
    elif equal == total:
        verdict = "partial"
        interpretation = (
            "The shapes share the same five statistics under the repository’s floor rule. "
            "Some values differ from the printed caption."
        )
        if truncated == total:
            interpretation += (
                " Truncating toward zero matches the caption, including the negative correlation. "
                "The caption’s display convention remains unconfirmed."
            )
    else:
        verdict = "discrepancy"
        interpretation = "At least one statistic falls outside the seed’s hundredth bin."
    return {
        "verdict": verdict,
        "metric": (
            f"{equal}/{total} match the seed, {matched}/{total} match the caption with floor, "
            f"{truncated}/{total} match the caption with truncation."
        ),
        "interpretation": interpretation,
        "comparisons": total,
        "equal_to_seed": equal,
        "matched": matched,
        "truncated_matches": truncated,
        "rows": rows,
    }


def run() -> dict:
    """Only the reviewer-authorised service calls this for an actual experiment."""
    start = time.monotonic()
    plan = protocol()
    points = load_points()
    _checked(WORKER, WORKER_SHA)
    try:
        child = subprocess.run(
            [sys.executable, "-I", "-B", "-S", str(WORKER)],
            input=json.dumps(points, allow_nan=False).encode(),
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            env={},
            timeout=TIMEOUT - (time.monotonic() - start),
            check=True,
        )
        result = _compare(json.loads(child.stdout), points)
    except subprocess.TimeoutExpired:
        raise ValueError("Figure 6 exceeded its 5-second limit.") from None
    except (OSError, subprocess.CalledProcessError, json.JSONDecodeError, UnicodeDecodeError):
        raise ValueError("The local Figure 6 measurement worker failed.") from None
    elapsed = time.monotonic() - start
    if elapsed > TIMEOUT:
        raise ValueError("Figure 6 exceeded its 5-second limit.")
    return {
        "title": plan["title"],
        "limitation": plan["scope"],
        "groups": len(points),
        "n": sum(map(len, points.values())),
        "elapsed_ms": round(elapsed * 1000, 3),
        "runtime": f"Python {sys.version.split()[0]} · stdlib statistics",
        "cost_usd": 0,
        **result,
    }
