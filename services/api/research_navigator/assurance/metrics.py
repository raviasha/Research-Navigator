"""T37. Conservative local matching of explicit measurement statements."""

import re
from decimal import Decimal

VALUE = re.compile(
    r"(?<![\w.])([+-]?\d+(?:\.\d+)?)\s*(percentage points?|percent\b|%|milliseconds?\b|ms\b|seconds?\b|minutes?\b|hours?\b|×)"
)
METRIC = re.compile(
    r"\b(accuracy|pruning(?: ratio| rate)?|recall|precision|error(?: rate)?|f1|coverage|(?:time|latency|runtime|duration)|speedup|retained|sensitivity|specificity)\b"
)
POP = re.compile(
    r"\b(?i:on|among|in|for)\s+(?:the )?([A-Z][A-Za-z0-9_-]*|adults|children|patients|students)\b"
)
BASE = re.compile(
    r"\b(?:versus|vs\.?|compared (?:with|to)|relative to|than)\s+(?:the )?([\w-]+)", re.IGNORECASE
)
DIR = re.compile(
    r"\b(increas\w*|rise|rose|higher|improv\w*|decreas\w*|reduc\w*|drop\w*|fell|lower)\b(?:\s+(by|to))?"
)


def facts(text):
    for sentence in re.split(r"(?<=[.!?;])\s+", text):
        line = sentence.lower().replace("time cost for pruning", "pruning time")
        numbers = list(VALUE.finditer(line))

        def context(pattern, sentence=sentence):
            m = pattern.search(sentence)
            return m[1].lower() if m else ""

        for i, m in enumerate(numbers):
            left = line[numbers[i - 1].end() if i else 0 : m.start()]
            right = line[m.end() : numbers[i + 1].start() if i + 1 < len(numbers) else len(line)]
            before = list(METRIC.finditer(left))
            after = METRIC.search(right)
            metric = ""
            if after and right[: after.start()].strip() in ("", "test", "top-1", "classification"):
                metric = after[1]
            elif before and len(left) - before[-1].end() < 45:
                metric = before[-1][1]
            if metric.startswith("pruning"):
                metric = "pruning"
            if metric in ("runtime", "duration", "latency"):
                metric = "time"
            if metric == "error rate":
                metric = "error"
            direction = ""
            dirs = list(DIR.finditer(left))
            if dirs:
                v = dirs[-1]
                direction = (
                    "up" if v[1].startswith(("inc", "rise", "rose", "higher", "improv")) else "down"
                ) + (
                    v[2]
                    or (
                        "to"
                        if left.rstrip().endswith(" to")
                        else "by"
                        if left.rstrip().endswith(" by")
                        else ""
                    )
                )
            unit = m[2]
            unit = (
                "%"
                if unit == "percent"
                else "ms"
                if unit.startswith("millisecond")
                else unit.rstrip("s")
                if unit != "ms"
                else unit
            )
            if not metric and unit in ("ms", "second", "minute", "hour"):
                metric = "time"
            yield {
                "value": Decimal(m[1]),
                "unit": unit,
                "metric": metric,
                "population": context(POP),
                "comparator": context(BASE),
                "direction": direction,
            }


def compare(text, quote):
    source = list(facts(quote))
    problems = []
    for item in facts(text):
        peers = [x for x in source if x["value"] == item["value"]]
        if not peers:
            problems.append(f"Check {item['value']} {item['unit']} against the selected quote")
            continue
        for key in ("unit", "metric", "population", "comparator", "direction"):
            if not item[key]:
                continue
            matches = [x for x in peers if not x[key] or x[key] == item[key]]
            if not matches:
                expected = ", ".join(sorted({x[key] for x in peers}))
                problems.append(
                    f"{item['value']} {item['unit']} · {key} differs. Claim says {item[key]}, source says {expected}."
                )
                break
            peers = matches
    return problems
