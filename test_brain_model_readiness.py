from brain_model_readiness import assess
def test_ready_model_still_warns_quality_not_evaluated():
 r=assess(provider="local",model="qwen",runtime_reachable=True,model_installed=True)
 assert r.ready and "local_model_quality_not_yet_evaluated" in r.warnings
def test_unreachable_runtime_blocks():
 r=assess(provider="local",model="qwen",runtime_reachable=False,model_installed=False)
 assert "runtime_unreachable" in r.blockers
def test_missing_auth_blocks_when_required():
 r=assess(provider="local",model="qwen",runtime_reachable=True,model_installed=True,auth_required=True)
 assert "authentication_not_configured" in r.blockers
def test_none_provider_never_claimed_ready():
 r=assess(provider="none",model="",runtime_reachable=False,model_installed=False)
 assert not r.ready and "provider_not_local" in r.blockers
