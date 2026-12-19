"""M9 · T16 · R11 — local completeness pilot for a discovery report."""

from hashlib import sha256

import pytest
from research_navigator.discovery_sample import inspect_sample


def test_count_complete_records_without_retaining_raw_data():
    data = '\ufeffid, label ,private\r\n0,"line one,\nline ""two""",secret\r\n1,,hidden\r\n'
    assert inspect_sample(data, ["label", "id"], 1) == {
        "rows": 2,
        "complete": 1,
        "minimum": 1,
        "columns": ["label", "id"],
        "missing": [],
        "empty": {"label": 1, "id": 0},
        "outcome": "ready",
        "sha256": sha256(data.encode("utf-8")).hexdigest(),
    }


def test_incomplete_rows_count_once_even_when_multiple_cells_are_absent():
    sample = 'id,value\r\nNA,""\r\n,n/A\r\nx, Null \r\n0,False\r\n'
    result = inspect_sample(sample, ["id", "value"], 2)
    assert result["rows"] == 4 and result["complete"] == 1
    assert result["empty"] == {"id": 2, "value": 3}
    assert result["outcome"] == "insufficient"


def test_report_absent_required_columns_without_echoing_unrequested_fields():
    result = inspect_sample("id,SECRET\n1,SECRET\n,SECRET\n", ["new", "id", "other"], 1)
    assert result["outcome"] == "missing_columns"
    assert result["missing"] == ["new", "other"]
    assert result["empty"] == {"new": 2, "id": 1, "other": 2}
    assert result["complete"] == 0 and "SECRET" not in str(result)


def test_header_only_is_insufficient():
    result = inspect_sample("a,b\n", ["b"], 1)
    assert result["outcome"] == "insufficient"
    assert result["rows"] == result["complete"] == 0


@pytest.mark.parametrize(
    "content",
    [
        None,
        b"a\nSECRET",
        "",
        "\ufeff",
        "a,\n1,SECRET",
        "a,SECRET, SECRET \n1,b,c",
        "a,SECRET\nx",
        "a\nx,SECRET",
        'a\n"SECRET',
        'a\n"SECRET"other',
        'a\nSEC"RET',
        "a\nSECRET\0",
        "a\nSECRET\ud800",
        "a\n" + "é" * 500_000,
        "a\n" + "SECRET\n" * 5001,
        ",".join(str(i) for i in range(101)) + "\nSECRET",
    ],
    ids=[
        "null",
        "bytes",
        "empty",
        "bom",
        "empty_header",
        "duplicate",
        "short",
        "long",
        "unterminated",
        "trailing_text",
        "stray_quote",
        "nul",
        "surrogate",
        "bytes_limit",
        "rows_limit",
        "width_limit",
    ],
)
def test_reject_malformed_csv_without_disclosing_cells(content):
    with pytest.raises(ValueError) as caught:
        inspect_sample(content, ["a"], 1)
    assert "SECRET" not in str(caught.value)


@pytest.mark.parametrize(
    "columns", [None, "id", [], [" "], ["id", None], ["id", "id "], [str(i) for i in range(21)]]
)
def test_required_columns_are_bounded_nonempty_distinct_names(columns):
    with pytest.raises(ValueError):
        inspect_sample("id\n1", columns, 1)


@pytest.mark.parametrize("minimum", [None, False, True, 1.0, "1", 0, -1, 5001])
def test_minimum_must_be_a_bounded_integer(minimum):
    with pytest.raises(ValueError):
        inspect_sample("id\n1", ["id"], minimum)


def test_accept_exact_limits_and_keep_requested_names_independent_of_caller():
    names = [str(i) for i in range(100)]
    requested = names[:20]
    sample = ",".join(names) + "\n" + ("0," * 99 + "\n") * 5000
    sample = sample.rstrip("\n").ljust(1_000_000, "z")
    result = inspect_sample(sample, requested, 5000)
    requested.clear()
    assert result["outcome"] == "ready" and result["complete"] == 5000
    assert result["columns"] == names[:20]
    assert inspect_sample("a\n" + "é" * 499_999, ["a"], 1)["outcome"] == "ready"
