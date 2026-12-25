from brain_context_budget import Part,allocate
def test_priority_wins_and_original_order_is_preserved():
 r=allocate([Part("memory","MEM",1),Part("question","Q",9)],4)
 assert r.text=="Q\nM" and r.used<=4
def test_budget_never_exceeded():
 r=allocate([Part("a","😀😀",2),Part("b","hello",1)],2)
 assert len(r.text)<=2
def test_zero_budget_omits():
 r=allocate([Part("x","hello",1)],0)
 assert r.text=="" and r.omitted==("x",)
def test_negative_rejected():
 try: allocate([],-1)
 except ValueError: return
 assert False
