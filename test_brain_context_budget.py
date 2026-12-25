from brain_context_budget import ContextPart, allocate_context

def test_priority_and_stable_order():
    result = allocate_context([ContextPart("memory","MEM",1), ContextPart("question","Q",9)], 4)
    assert result.text == "Q\nM"
    assert result.used_chars == 3

def test_budget_never_exceeded():
    result = allocate_context([ContextPart("a","😀😀",2), ContextPart("b","hello",1)], 2)
    assert len(result.text) <= 2

def test_zero_budget_omits_all():
    result = allocate_context([ContextPart("x","hello",1)], 0)
    assert result.text == "" and result.omitted == ("x",)

def test_negative_budget_rejected():
    try: allocate_context([], -1)
    except ValueError: pass
    else: raise AssertionError("expected ValueError")
