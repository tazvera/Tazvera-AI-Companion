from brain_intent_router import classify
def test_wallet_requires_approval():
 r=classify("माझ्या वॉलेटमधून पैसे पाठव")
 assert r.name=="wallet_action" and r.requires_approval
def test_device_action_requires_approval():
 assert classify("delete the file").requires_approval
def test_memory_request_is_not_device_execution():
 r=classify("लक्षात ठेव की मला मराठी आवडते")
 assert r.name=="memory_request" and not r.requires_approval
def test_ordinary_question_is_conversation():
 assert classify("आज हवामान कसे आहे?").name=="conversation"
