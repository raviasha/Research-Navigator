"""T06. The application owns every source link, even on a model proposal."""

from pydantic import BaseModel, ConfigDict, Field


class Record(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid", str_min_length=1, str_max_length=8000)


class Row(Record):
    passage_id: str
    source_id: str
    claim_id: str
    locator: str
    claim: str
    theory: str = "unknown"
    construct_name: str = Field(default="unknown", alias="construct")
    mechanism: str = "unknown"
    intervention: str = "unknown"
    comparator: str = "unknown"
    population: str = "unknown"
    outcome: str = "unknown"
    estimate: str = "unknown"
    uncertainty: str = "unknown"
    limitations: str = "unknown"
    relation: str = "unknown"


class Matrix(Record):
    rows: list[Row] = Field(min_length=1)
    fixture: bool = False


def locate(item, passages, claim_key="claim_id"):
    p = passages.get(item.get("passage_id"))
    if p is None:
        raise ValueError("Missing or excluded passage")
    link = {claim_key: p["claim_id"], "source_id": p["source_id"], "locator": p["locator"]}
    if any(item.get(k, v) != v for k, v in link.items()):
        raise ValueError("Claim, source or locator does not match the passage")
    return {**item, **link}


def unique(items, key):
    keys = {item[key] for item in items}
    if len(keys) != len(items):
        raise ValueError(f"Duplicate {key}")
    return keys


def matrix(data, passages):
    checked = Matrix.model_validate(
        {**data, "rows": [locate(r, passages) for r in data["rows"]]}
    ).model_dump(by_alias=True)
    rows = checked["rows"]
    unique(rows, "claim_id")
    if {p["source_id"] for p in passages.values()} != {r["source_id"] for r in rows}:
        raise ValueError("Missing paper in the alignment matrix")
    return checked
