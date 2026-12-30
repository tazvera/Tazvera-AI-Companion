from chain_page import render


def test_chain_page_has_responsive_emerald_dashboard_tokens():
    body = render({"network": 2})
    assert "--surface-2:#132a20" in body
    assert "width:min(100%,640px)" in body
    assert "prefers-reduced-motion:reduce" in body


def test_chain_reading_labels_are_escaped_before_html_rendering():
    body = render({}, readings=[{"label": "<script>alert(1)</script>", "fetched_at": ""}])
    assert "<script>alert(1)</script>" not in body
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in body


def test_chain_page_visually_distinguishes_stale_and_empty_data():
    body = render({"network": 0}, readings=[{"label": "node", "fetched_at": "invalid"}])
    assert "li.empty" in body
    assert "li.stale" in body
