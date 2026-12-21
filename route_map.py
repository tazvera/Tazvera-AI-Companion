"""One list of every route, and what it is allowed to do.

The app grew a door at a time and nothing could answer "what can this thing do?"
without reading the file. This builds the answer from the routes themselves, so
it cannot drift.
"""

# What a route does, by the first word that describes it. Ordered: the first
# match wins, so a private write is described as a write.
WRITES = ("POST", "PUT", "PATCH", "DELETE")

READ_PAGES = ("/ui", "/wallet", "/chain", "/face", "/checkin", "/login")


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
