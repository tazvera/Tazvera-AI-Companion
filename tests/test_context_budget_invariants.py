import pytest
from context_budget import TurnCache, dedupe_lines, fit_context, trim_thread

def test_guaranteed_persona_and_safety_survive_budget_pressure():
    r=fit_context({"persona":"persona","safety":"safety","memory":"m"*100},24)
    assert "persona" in r.kept and "safety" in r.kept

def test_priority_order_prefers_language_to_memory():
    r=fit_context({"memory":"old memory","language":"Marathi","persona":"Tazvera"},40)
    assert r.kept[:2]==["persona","language"]
    assert "memory" in r.dropped

def test_result_character_count_matches_text():
    r=fit_context({"persona":"one","facts":"two"},30)
    assert r.as_dict()["chars"]==len(r.text)<=30

@pytest.mark.parametrize("budget",[0,-1,True,1.5,"20"])
def test_invalid_budgets_are_rejected(budget):
    with pytest.raises(ValueError): fit_context({"persona":"x"},budget)

def test_thread_trim_keeps_newest_turns_in_order():
    r=trim_thread("old\nmiddle\nnew",80)
    assert r.endswith("middle\nnew") and "old" not in r

def test_thread_trim_removes_blank_lines():
    assert trim_thread("\n old \n\n new \n",80)=="old\nnew"

def test_single_thread_line_needs_no_omission_marker():
    assert trim_thread("latest",20)=="latest"

def test_dedupe_ignores_case_punctuation_and_spacing():
    assert dedupe_lines("Wallet ready\n- wallet ready!\nChain online")=="Wallet ready\nChain online"

def test_dedupe_keeps_distinct_unicode_and_blank_lines():
    assert dedupe_lines("पहिला\n\nदुसरा\nदुसरा")=="पहिला\n\nदुसरा"

def test_cache_returns_independent_mutable_copies():
    c=TurnCache(); first=c.fit({"persona":"Tazvera"},100); first.kept.append("bad")
    second=c.fit({"persona":"Tazvera"},100)
    assert second.kept==["persona"] and c.hits==1 and c.misses==1

def test_cache_invalidates_for_changed_parts_and_budget():
    c=TurnCache(); c.fit({"persona":"A"},100); c.fit({"persona":"B"},100); c.fit({"persona":"B"},101)
    assert c.misses==3

def test_empty_context_is_empty():
    r=fit_context({"memory":" ","facts":""},10)
    assert r.text=="" and r.kept==[]
