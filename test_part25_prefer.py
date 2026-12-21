"""Part 25: what the person said comes before what we ship."""

from knowledge_base import KnowledgeBase


def test_the_persons_own_words_survive_a_tight_limit(tmp_path):
    store = KnowledgeBase(path=str(tmp_path / "k.json"))
    # Documentation that scores well on the same words.
    for number in range(5):
        store.add(
            title=f"फी आणि व्यवहार {number}",
            body="व्यवहाराची फी चेनवर ठरते आणि ती बदलते",
            source=f"tazvera/chain @ {number}",
            origin="shipped",
        )
    store.add(title="माझी नोंद फी बद्दल", body="मी माझ्या व्यवहाराची फी स्वतः ठरवतो", source="मी सांगितलं")

    context = store.as_context("व्यवहाराची फी", limit=2)

    assert "मी माझ्या व्यवहाराची फी स्वतः ठरवतो" in context
    assert context.index("[What the person told you]") < context.index("[Shipped facts")


def test_shipped_facts_still_fill_the_rest(tmp_path):
    store = KnowledgeBase(path=str(tmp_path / "k.json"))
    store.add(title="फी", body="व्यवहाराची फी चेनवर ठरते", source="tazvera/chain @ 1", origin="shipped")

    context = store.as_context("व्यवहाराची फी", limit=2)

    assert "व्यवहाराची फी चेनवर ठरते" in context
    assert "[Shipped facts" in context
