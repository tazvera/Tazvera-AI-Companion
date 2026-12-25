from brain_tool_policy import decide
def test_unknown_tool_denied():
 assert not decide("run_python",{}).allowed
def test_signing_and_transfer_denied():
 assert not decide("transfer_funds",{}).allowed
 assert not decide("export_private_key",{}).allowed
def test_read_only_tool_allowed():
 r=decide("get_time",{})
 assert r.allowed and not r.requires_approval
def test_side_effect_tool_requires_approval():
 r=decide("send_message",{"to":"x"})
 assert r.allowed and r.requires_approval
def test_arguments_must_be_object():
 assert decide("get_time",[]).reason=="arguments_must_be_object"
