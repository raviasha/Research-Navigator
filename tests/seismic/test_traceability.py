"""M13–14. Keep the Seismic review tied to executable tests and production files."""

import ast
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MATRIX = ROOT / "docs/seismic-matrix.md"
INTENT = "tests/seismic/test_intent.py"

# Original T23 review order. One parametrized test covers two different defects.
GAPS = {
    "I01": "test_s06_judge_sees_the_actual_thesis",
    "I02": "test_s06_unrelated_examples_do_not_shape_the_review",
    "I03": "test_s02_keep_reviewed_counterevidence_citable",
    "I04": "test_s02_unsigned_gap_needs_a_source_or_a_scope_warning",
    "I05": "test_s06_style_cannot_reverse_the_result",
    "I06": "test_s06_second_ui_fragment_has_a_safe_patch",
    "I07": "test_s06_unmapped_inline_reference",
    "I08": "test_s06_rhetorical_residue[imperative]",
    "I09": "test_s06_rhetorical_residue[formulaic-contrast]",
}
CONTROLS = {
    "test_s01_cannot_wire_around_review",
    "test_s03_changing_one_branch_preserves_its_sibling",
    "test_s05_private_auditors_receive_same_evidence",
    "test_s02_unrelated_query_abstains",
    "test_s06_absent_quote_cannot_be_saved",
    "test_s06_detached_claim_blocks_even_if_models_pass",
    "test_s06_controlled_conflict_keeps_different_scopes_separate",
    "test_s06_style_cannot_change_the_number",
    "test_s06_known_ui_fragment_has_a_safe_patch",
    "test_s06_preserve_scientific_citation",
    "test_s06_keep_scientific_negation",
}


def test_t23_retains_all_twenty_mandatory_cases():
    tree = ast.parse((ROOT / INTENT).read_text())
    names = {n.name for n in tree.body if isinstance(n, ast.FunctionDef)}
    required = CONTROLS | {name.partition("[")[0] for name in GAPS.values()}
    assert not required - names, f"Missing original T23 probes: {required - names}"
    for node in ast.walk(tree):
        if isinstance(node, (ast.Attribute, ast.Name)):
            name = node.attr if isinstance(node, ast.Attribute) else node.id
            assert name not in {"skip", "skipif", "xfail"}, f"Disabled T23 case at {node.lineno}"
    style = next(n for n in tree.body if getattr(n, "name", None) == "test_s06_rhetorical_residue")
    ids = {
        kw.value.value
        for decorator in style.decorator_list
        for kw in ast.walk(decorator)
        if isinstance(kw, ast.keyword) and kw.arg == "id" and isinstance(kw.value, ast.Constant)
    }
    assert {"imperative", "formulaic-contrast"} <= ids


def check_references(key, cell, *, tests):
    refs = re.findall(r"`([^`]+)`", cell)
    assert refs, f"{key} needs a code reference in {cell!r}"
    for ref in refs:
        filename, sep, function = ref.partition("::")
        path = (ROOT / filename).resolve()
        assert not Path(filename).is_absolute() and path.is_relative_to(ROOT), (key, ref)
        assert path.is_file(), f"{key} missing file {filename}"
        if tests:
            assert (
                path.name.startswith("test_") or ".spec." in path.name or ".test." in path.name
            ), (key, ref)
        if sep:
            assert tests and path.suffix == ".py", (key, ref)
            names = {
                n.name
                for n in ast.parse(path.read_text()).body
                if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))
                and n.name.startswith("test_")
            }
            assert function.partition("[")[0] in names, f"{key} missing test {ref}"
    return set(refs)


def test_seismic_matrix_points_to_real_implementation_and_tests():
    required = (
        {f"S{i:02d}" for i in range(1, 9)}
        | set(GAPS)
        | {"M14-A", "M14-B", "M14-C"}
        | {f"P1-0{i}" for i in range(1, 7)}
    )
    seen = set()
    for line in MATRIX.read_text().splitlines():
        if not line.startswith("| "):
            continue
        cells = [v.strip() for v in line.strip().strip("|").split("|")]
        key = cells[0]
        if key not in required:
            continue
        assert key not in seen, f"Duplicate matrix row {key}"
        seen.add(key)
        assert len(cells) == 5 and all(cells), f"Incomplete matrix row {key}"
        check_references(key, cells[2], tests=False)
        refs = check_references(key, cells[3], tests=True)
        if key in GAPS:
            expected = f"{INTENT}::{GAPS[key]}"
            assert expected in refs, f"{key} needs {expected}"
    assert not required - seen, f"Missing Seismic rows: {sorted(required - seen)}"


def test_sponsor_register_and_test_matrix_stay_in_sync():
    import json

    def ids(text):
        return re.findall(r"^\| (S\d+|P1-\d+) \|", text, re.MULTILINE)

    original = (ROOT / "docs/requirements.md").read_text()
    matrix = MATRIX.read_text()
    register = json.loads((ROOT / "docs/verification/checks.json").read_text())
    assert sorted(ids(original)) == sorted(ids(matrix))
    assert sorted(r["check"] for r in register) == sorted(i for i in ids(matrix) if i.startswith("P"))
    for row in register:
        record = next(line for line in matrix.splitlines() if line.startswith(f"| {row['check']} |"))
        assert record.split("|")[-2].strip().startswith(
            {"blocked": "Deferred.", "passed": "Passed", "failed": "Failed"}[row["status"]]
        )
    assert "seismic-matrix.md" in original
    plan = (ROOT / "docs/superpowers/plans/2026-12-17-phase-1.md").read_text()
    acceptance = (ROOT / "docs/acceptance.md").read_text()
    for tid in ("T24", "T25", "T26"):
        assert all(tid in doc for doc in (plan, acceptance, original, matrix)), tid


def test_review_links_resolve_to_the_exact_files():
    matrix = MATRIX.read_text()
    links = re.findall(r"\[`([^`]+)`\]\(([^)]+)\)", matrix)
    assert links, "Provide clickable file links for reviewers"
    for label, target in links:
        expected = label.partition("::")[0]
        assert (MATRIX.parent / target).resolve() == (ROOT / expected).resolve(), target
    for line in matrix.splitlines():
        if line.startswith("| ") and "`" in line:
            for ref in re.findall(r"`([^`]+)`", line):
                assert f"[`{ref}`](" in line, ref
