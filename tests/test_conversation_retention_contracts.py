import pytest
from conversation import ConversationStore, MAX_SESSIONS, MAX_TURNS

def test_default_bounds_are_documented():
    s=ConversationStore(); assert s.max_turns==MAX_TURNS and s.max_sessions==MAX_SESSIONS

@pytest.mark.parametrize("kwargs",[{"max_turns":0},{"max_turns":-1},{"max_turns":True},{"max_sessions":0},{"max_sessions":-1},{"max_sessions":True}])
def test_invalid_bounds_rejected(kwargs):
    with pytest.raises(ValueError): ConversationStore(**kwargs)

def test_empty_session_id_is_ignored():
    s=ConversationStore(); s.add("","user","hello"); assert s.session_count()==0

@pytest.mark.parametrize("role",["system","tool","USER","",None])
def test_unknown_roles_rejected(role):
    with pytest.raises(ValueError): ConversationStore().add("s",role,"text")

def test_non_string_turn_rejected():
    with pytest.raises(TypeError): ConversationStore().add("s","user",None)

def test_turn_window_retains_latest_messages():
    s=ConversationStore(max_turns=2)
    s.add("s","user","one"); s.add("s","assistant","two"); s.add("s","user","three")
    assert [t.text for t in s.recent("s")]==["two","three"]

def test_session_capacity_evicts_oldest_session():
    s=ConversationStore(max_sessions=2)
    s.add("a","user","one"); s.add("b","user","two"); s.add("c","user","three")
    assert s.session_count()==2 and s.recent("a")==[] and s.recent("b")[0].text=="two"

def test_context_labels_roles():
    s=ConversationStore(); s.add("s","user","question"); s.add("s","assistant","answer")
    assert s.as_context("s")=="[Earlier in this conversation]\nUser: question\nTazvera: answer"

def test_purge_removes_matching_text_across_sessions_case_insensitively():
    s=ConversationStore()
    s.add("a","user","My secret is BlueBird"); s.add("a","assistant","BlueBird noted"); s.add("b","user","unrelated")
    assert s.purge_text("bluebird")==2
    assert s.as_context("a")=="" and s.recent("b")[0].text=="unrelated"

def test_empty_purge_is_noop():
    s=ConversationStore(); s.add("s","user","keep")
    assert s.purge_text("  ")==0 and s.session_count()==1

def test_forget_is_idempotent():
    s=ConversationStore(); s.add("s","user","hello")
    assert s.forget("s")==1 and s.forget("s")==0 and s.session_count()==0

def test_unknown_session_has_no_context():
    s=ConversationStore(); assert s.recent("missing")==[] and s.as_context("missing")==""
