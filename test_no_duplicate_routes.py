"""Two routes must never answer the same path and method.

A merged memory PR added /events a second time: FastAPI keeps both, the first one
wins, and the new tests then fail against the old shape of the answer.
"""

import tempfile
from pathlib import Path

from fastapi.testclient import TestClient

from config import Settings
from main import create_app


def test_no_path_and_method_is_registered_twice():
    tmp = Path(tempfile.mkdtemp())
    api = TestClient(create_app(Settings(knowledge_path=str(tmp / "k.json"), ecosystem_seed=False)))

    seen = {}
    for route in api.app.routes:
        methods = getattr(route, "methods", None)
        if not methods:
            continue
        for method in methods:
            key = (route.path, method)
            seen[key] = seen.get(key, 0) + 1

    duplicates = {k: v for k, v in seen.items() if v > 1}
    assert duplicates == {}, f"registered more than once: {sorted(duplicates)}"
