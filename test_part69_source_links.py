"""Part 69: the links sit under the answer, not only in the JSON."""

from fastapi.testclient import TestClient

from config import Settings
from main import create_app


class Echo:
    name = "echo"

    def generate(self, message, language, context=""):
        return "फी चेनवर ठरते असे नोंदीत आहे."


def client(tmp_path):
    return TestClient(
        create_app(
            Settings(knowledge_path=str(tmp_path / "k.json"), ecosystem_seed=False),
            provider=Echo(),
        )
    )


def test_the_page_renders_the_links(tmp_path):
    page = client(tmp_path).get("/ui").text

    assert "sourcesFor" in page
    assert 'className = "sources"' in page


def test_the_answer_passes_its_sources_to_the_bubble(tmp_path):
    page = client(tmp_path).get("/ui").text

    assert "body.sources" in page


def test_a_link_points_at_the_fact_route(tmp_path):
    page = client(tmp_path).get("/ui").text

    assert "item.href" in page
    assert "/knowledge/item/" in page or "item.href ||" in page


def test_no_sources_means_no_block(tmp_path):
    page = client(tmp_path).get("/ui").text

    assert "if (!list || !list.length) { return null; }" in page
