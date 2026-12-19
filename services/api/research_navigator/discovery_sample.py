"""M9 · T16 · R11 — in-memory CSV coverage, independent of H2 and model calls."""

import re
from collections.abc import Iterator
from hashlib import sha256

# Match one complete field at a time. Reject stray quotes even in ignored columns,
# cap row width as we parse and avoid changing the process-wide csv.field_size_limit.
_FIELD = re.compile(r'(?:"([^"]*+(?:""[^"]*+)*+)"|([^",\r\n]*+))(,|\r\n?|\n|\Z)')
_ABSENT = {"", "na", "n/a", "null"}


def _records(content: str) -> Iterator[list[str]]:
    pos = 0
    row = []
    while True:
        field = _FIELD.match(content, pos)
        if field is None:
            raise ValueError('Invalid CSV quoting. Write embedded quotes as "" in a quoted field.')
        quoted, plain, delimiter = field.groups()
        row.append(plain if quoted is None else quoted.replace('""', '"'))
        if len(row) > 100:
            raise ValueError("Limit the sample to 100 columns.")
        pos = field.end()
        if delimiter != ",":
            yield row
            if pos == len(content):
                return
            row = []


def _names(values: list[str]) -> list[str]:
    if any(not isinstance(v, str) or not v.strip() or not v.strip().isprintable() for v in values):
        raise ValueError("Supply a non-empty, printable name for each column.")
    names = [v.strip() for v in values]
    if len(set(names)) != len(names):
        raise ValueError("Column names must be unique after trimming spaces.")
    return names


def inspect_sample(content: str, columns: list[str], minimum: int) -> dict:
    """Count records with all required fields present. Never interpret cell content."""
    if type(minimum) is not int or not 1 <= minimum <= 5000:
        raise ValueError("Choose a whole-number minimum from 1 to 5,000 rows.")
    if not isinstance(columns, list) or not 1 <= len(columns) <= 20:
        raise ValueError("Select 1 to 20 required columns.")
    required = _names(columns)
    if not isinstance(content, str) or not content.strip() or "\0" in content:
        raise ValueError("Provide UTF-8 CSV text with a header and no null bytes.")
    try:
        raw = content.encode("utf-8")
    except UnicodeEncodeError:
        raise ValueError("Save the CSV sample as UTF-8 text.") from None
    if len(raw) > 1_000_000:
        raise ValueError("Select a CSV sample up to 1 MB (1,000,000 UTF-8 bytes).")

    records = _records(content.removeprefix("\ufeff"))
    header = _names(next(records))
    positions = {name: i for i, name in enumerate(header)}
    missing = [name for name in required if name not in positions]
    empty = dict.fromkeys(required, 0)
    rows = complete = 0
    for rows, row in enumerate(records, start=1):
        if rows > 5000:
            raise ValueError("Limit the sample to 5,000 data rows plus the header.")
        if len(row) != len(header):
            raise ValueError(f"Data row {rows} must have the same number of fields as the header.")
        valid = True
        for name in required:
            if name not in positions or row[positions[name]].strip().casefold() in _ABSENT:
                empty[name] += 1
                valid = False
        complete += int(valid)
    outcome = "ready" if complete >= minimum else "insufficient"
    return {
        "rows": rows,
        "complete": complete,
        "minimum": minimum,
        "columns": required,
        "missing": missing,
        "empty": empty,
        "outcome": "missing_columns" if missing else outcome,
        "sha256": sha256(raw).hexdigest(),
    }
