"""Part 33: notice a fact that quotes an older commit."""

from types import SimpleNamespace

from fact_freshness import stale_facts, summary


def fact(repository: str, commit: str, title: str = "f"):
    return SimpleNamespace(repository=repository, commit=commit, title=title)


def test_a_fact_behind_its_repository_is_named():
    entries = [fact("tazvera/chain", "aaa111", "old"), fact("tazvera/chain", "bbb222", "new")]

    behind = stale_facts(entries)

    assert [entry["title"] for entry in behind] == ["old"]
    assert behind[0]["newest"] == "bbb222"


def test_the_newest_fact_is_not_reported():
    entries = [fact("tazvera/chain", "bbb222", "new")]

    assert stale_facts(entries) == []


def test_facts_from_different_repositories_are_not_compared():
    entries = [fact("tazvera/chain", "aaa111", "chain"), fact("tazvera/wallet", "zzz999", "wallet")]

    assert stale_facts(entries) == []


def test_the_summary_says_nothing_is_fetched():
    body = summary([fact("tazvera/chain", "aaa111")])

    assert body["checked"] == 1
    assert "Nothing is fetched" in body["note"]
