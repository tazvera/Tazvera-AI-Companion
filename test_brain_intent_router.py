from brain_intent_router import classify_intent

def test_wallet_intent_requires_approval():
    result = classify_intent("माझ्या वॉलेटमधून पैसे पाठव")
    assert result.name == "wallet_action" and result.requires_approval

def test_device_action_requires_approval():
    assert classify_intent("delete the file").requires_approval

def test_memory_request_is_not_device_execution():
    result = classify_intent("लक्षात ठेव की मला मराठी आवडते")
    assert result.name == "memory_request" and not result.requires_approval

def test_normal_question_is_conversation():
    assert classify_intent("आज हवामान कसे आहे?").name == "conversation"
