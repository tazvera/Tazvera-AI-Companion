from datetime import datetime,timezone,timedelta
from brain_memory_scoring import score
def test_recent_memory_scores_higher():
 now=datetime(2026,1,1,tzinfo=timezone.utc)
 a=score(relevance=.8,confidence=.9,created_at=now.isoformat(),now=now)
 b=score(relevance=.8,confidence=.9,created_at=(now-timedelta(days=365)).isoformat(),now=now)
 assert a.value>b.value
def test_max_score_is_one():
 now=datetime(2026,1,1,tzinfo=timezone.utc)
 assert score(relevance=1,confidence=1,created_at=now.isoformat(),now=now).value==1
def test_invalid_confidence_rejected():
 try: score(relevance=.5,confidence=2,created_at="2026-01-01T00:00:00Z")
 except ValueError: return
 assert False
def test_future_timestamp_capped():
 now=datetime(2026,1,1,tzinfo=timezone.utc)
 assert score(relevance=1,confidence=1,created_at="2030-01-01T00:00:00Z",now=now).recency==1
