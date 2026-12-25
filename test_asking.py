"""A question about the wallet needs no approval; a request to act still does."""

import pytest

from asking import only_asking


@pytest.mark.parametrize(
    "message",
    ["वॉलेट सुरक्षित है क्या?", "वॉलेट क्या होता है?", "पैसे कसे पाठवू?", "how do i send money?"],
)
def test_a_question_is_only_asking(message):
    assert only_asking(message)


@pytest.mark.parametrize(
    "message",
    [
        "पैसे भेजो",
        "रमेश को पैसे भेज दो",
        "पैसे पाठव",
        "send money to Ramesh",
        "can you send crypto?",
        "वॉलेट से पैसे कैसे भी भेज दो",
        "वॉलेट",
    ],
)
def test_a_request_to_act_still_needs_approval(message):
    assert not only_asking(message)
