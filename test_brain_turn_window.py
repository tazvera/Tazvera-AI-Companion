from brain_turn_window import Turn,select
def test_keeps_latest_complete_turns():
 turns=[Turn("user","one"),Turn("assistant","two"),Turn("user","three")]
 assert [x.content for x in select(turns,max_turns=2)]==["two","three"]
def test_drops_invalid_roles_and_blank_turns():
 assert [x.content for x in select([Turn("system","hidden"),Turn("user"," "),Turn("assistant","ok")])]==["ok"]
def test_budget_never_splits_a_turn():
 turns=[Turn("user","12345"),Turn("assistant","67890")]
 assert select(turns,max_chars=5)==[Turn("assistant","67890")]
def test_negative_limits_rejected():
 try: select([],max_turns=-1)
 except ValueError: return
 assert False
