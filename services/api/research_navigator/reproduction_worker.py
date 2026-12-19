"""Figure 6 measurements only. See reproduction_assets/LICENSE and docs/reproduction.md.

Adapted from get_values in samestats.py (© 2017 jmatejka, MIT).
Read the verified groups from stdin. No file loading, networking or plugins.
"""

import json
import statistics
import sys


def measure(points):
    x, y = zip(*points, strict=True)
    return {
        "mean_x": statistics.mean(x),
        "mean_y": statistics.mean(y),
        "sd_x": statistics.stdev(x),
        "sd_y": statistics.stdev(y),
        "pearson_r": statistics.correlation(x, y),
    }


if __name__ == "__main__":
    groups = json.load(sys.stdin)
    json.dump({name: measure(data) for name, data in groups.items()}, sys.stdout, allow_nan=False)
