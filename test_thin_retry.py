"""A one-line answer to a detailed question gets one more try."""

from fastapi.testclient import TestClient

from config import Settings
from main import create_app

THIN = "हो."
DETAILED = (
    "आधी एक छोटं पाऊल कर. मग ते पूर्ण झाल्यावर पुढचं पाऊल घे. "
    "असं केल्याने काम तुकड्यात पूर्ण होतं आणि थकवा कमी जाणवतो."
)


class ThinThenDetailed:
    name = "thin"

    def __init__(self):
        self.calls = []

    def generate(self, message, language, context=""):
        self.calls.append(context)
        return THIN if len(self.calls) == 1 else DETAILED


def test_a_thin_answer_is_retried_with_a_request_for_detail():
    model = ThinThenDetailed()
    client = TestClient(create_app(Settings(knowledge_path="knowledge.json"), provider=model))

    body = client.post(
        "/chat",
        json={"message": "मला हे काम पूर्ण करायचं आहे, कुठून सुरुवात करू आणि काय काय लक्षात ठेवू?"},
    ).json()

    assert body["reply"] == DETAILED
    assert len(model.calls) == 2
    assert "a little more detail" in model.calls[1]
