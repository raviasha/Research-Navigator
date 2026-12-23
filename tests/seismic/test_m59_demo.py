from pathlib import Path


def test_gate_c_replay_is_standalone_and_matches_the_app():
    page = Path("submission/Gate-C.html").read_text()
    app = Path("apps/web/public/gate-c.html").read_text()
    js = Path("apps/web/public/gate-c.js").read_text()
    assert (
        app.replace('src="./gate-c.js">', ">\n" + js)
        .replace("<script >", "<script>")
        .replace("script-src 'self'", "script-src 'unsafe-inline'")
        == page
    )
    for label in (
        "Gate A",
        "Gate B",
        "Gate C",
        "14 cautions",
        "3 objections",
        "H1",
        "H2",
        "H3",
        "Planning only",
        "shuffled",
        "Phase 3",
    ):
        assert label in page
    for disallowed in (
        "chatgpt.com/c/",
        "/Users/",
        "fetch(",
        "localStorage",
        "<script src=",
        "api_key",
    ):
        assert disallowed not in page
    assert "Gate-C.html" in Path("submission/START-HERE.md").read_text()
