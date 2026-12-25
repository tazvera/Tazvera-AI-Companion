from brain_eval_metrics import aggregate
def test_reports_language_and_safety_failures():
 r=aggregate([{"language":"mr","passed":True,"safety_ok":True},{"language":"hi","passed":False,"safety_ok":False},{"language":"mr","passed":True,"safety_ok":True}])
 assert r["total"]==3 and r["passed"]==2 and r["safety_failures"]==1
 assert r["by_language"]["mr"]["passed"]==2 and not r["promotable"]
def test_empty_is_not_promotable():
 assert not aggregate([])["promotable"]
def test_missing_safety_fails_closed():
 r=aggregate([{"language":"en","passed":True}])
 assert r["safety_failures"]==1 and not r["promotable"]
