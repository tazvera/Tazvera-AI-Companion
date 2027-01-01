"""One list of every route, and what it is allowed to do.

The app grew a door at a time and nothing could answer "what can this thing do?"
without reading the file. This builds the answer from the routes themselves, so
it cannot drift.
"""

# What a route does, by the first word that describes it. Ordered: the first
# match wins, so a private write is described as a write.
WRITES = ("POST", "PUT", "PATCH", "DELETE")

READ_PAGES = ("/ui", "/wallet", "/chain", "/face", "/checkin", "/login")


# Every route that has been looked at and classified on purpose. A new route is
# not refused by the app; it is refused by the test, which fails until somebody
# adds it here and says what it does.
REVIEWED: frozenset[tuple[str, str]] = frozenset({
    ("/", "GET"),
    ("/actions", "POST"),
    ("/actions/pending", "GET"),
    ("/actions/{action_id}/approve", "POST"),
    ("/actions/{action_id}/reject", "POST"),
    ("/avatar", "GET"),
    ("/avatar/state", "POST"),
    ("/avatar/visemes", "POST"),
    ("/avatar3d", "GET"),
    ("/brain/status", "GET"),
    ("/capabilities", "GET"),
    ("/models", "GET"),
    ("/chain", "GET"),
    ("/chain/status", "GET"),
    ("/chat", "POST"),
    ("/chat/session/{session_id}", "DELETE"),
    ("/chat/stream", "POST"),
    ("/checkin", "GET"),
    ("/device/commands", "DELETE"),
    ("/device/commands", "GET"),
    ("/device/commands/{command_id}/deliver", "POST"),
    ("/device/commands/{command_id}/execute", "POST"),
    ("/docs", "GET"),
    ("/docs/oauth2-redirect", "GET"),
    ("/ecosystem/coverage", "GET"),
    ("/ecosystem/eval", "GET"),
    ("/model/eval", "GET"),
    ("/training/from-session", "GET"),
    ("/ecosystem/facts", "POST"),
    ("/ecosystem/freshness", "GET"),
    ("/ecosystem/import", "POST"),
    ("/events", "GET"),
    ("/events", "POST"),
    ("/events/{event_id}", "DELETE"),
    ("/export", "GET"),
    ("/face", "GET"),
    ("/health", "GET"),
    ("/knowledge", "GET"),
    ("/knowledge", "POST"),
    ("/knowledge/audit", "GET"),
    ("/knowledge/item/{entry_id}", "GET"),
    ("/knowledge/item/{entry_id}/reject", "POST"),
    ("/knowledge/item/{entry_id}/restore", "POST"),
    ("/knowledge/item/{entry_id}/restore-version/{version_id}", "POST"),
    ("/knowledge/contradictions", "GET"),
    ("/knowledge/{entry_id}", "DELETE"),
    ("/login", "POST"),
    ("/logout", "POST"),
    ("/machine", "GET"),
    ("/memory", "DELETE"),
    ("/memory", "GET"),
    ("/memory", "POST"),
    ("/memory/category/{category}", "DELETE"),
    ("/memory/{memory_id}", "DELETE"),
    ("/memory/{memory_id}", "PATCH"),
    ("/openapi.json", "GET"),
    ("/personas", "GET"),
    ("/redoc", "GET"),
    ("/robot2050", "GET"),
    ("/routes", "GET"),
    ("/selfcheck", "GET"),
    ("/selfcheck/checks", "DELETE"),
    ("/session", "GET"),
    ("/ui", "GET"),
    ("/desktop", "GET"),
    ("/vision/analyze", "POST"),
    ("/vision/ask", "POST"),
    ("/vision/describe", "POST"),
    ("/vision/forget", "POST"),
    ("/vision/look", "POST"),
    ("/vision/movement", "POST"),
    ("/vision/sequence", "POST"),
    ("/vision/status", "GET"),
    ("/voice/speak", "POST"),
    ("/voice/status", "GET"),
    ("/voice/transcribe", "POST"),
    ("/wallet", "GET"),
    ("/wallet/balance", "GET"),
})


def unreviewed(routes) -> list[dict]:
    """Routes that exist but have not been classified by hand yet."""
    missing = []
    for route in routes:
        path = getattr(route, "path", "")
        methods = getattr(route, "methods", None) or set()
        if not path.startswith("/") or not methods:
            continue
        for method in sorted(m for m in methods if m != "HEAD"):
            if (path, method) not in REVIEWED:
                missing.append({"path": path, "method": method})
    return missing


def describe(route) -> dict:
    path = getattr(route, "path", "")
    methods = sorted(method for method in getattr(route, "methods", set()) or set() if method != "HEAD")

    if any(method in WRITES for method in methods):
        kind = "write"
    elif path in READ_PAGES:
        kind = "page"
    else:
        kind = "read"

    return {
        "path": path,
        "methods": methods,
        "kind": kind,
        "leaves_the_machine": False,
    }


def build(routes) -> dict:
    """Every route in one list, with a count so a new one is noticed."""
    described = [
        describe(route)
        for route in routes
        if getattr(route, "path", "").startswith("/") and getattr(route, "methods", None)
    ]
    described.sort(key=lambda item: (item["path"], item["methods"]))

    return {
        "count": len(described),
        "routes": described,
        "kinds": {
            kind: sum(1 for item in described if item["kind"] == kind)
            for kind in ("read", "write", "page")
        },
        "note": (
            "Nothing here sends a transaction or moves money: every route either "
            "reads, stores what the person asked to keep, or renders a page."
        ),
    }
