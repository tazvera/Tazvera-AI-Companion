"""Udhar khata: exact commands only, and the sums are right."""

from khata import Khata


def test_udhar_jama_and_balance(tmp_path):
    book = Khata(str(tmp_path / "k.json"))

    book.answer("रमेश 200 उधार")
    book.answer("रमेश को ५० रुपये उधार दिए")
    reply, language = book.answer("रमेश ने 100 जमा किए")

    assert "रमेश पर बाकी: ₹150" in reply and language == "hi"
    assert "₹150" in book.answer("रमेश का खाता")[0]


def test_marathi_total_and_undo(tmp_path):
    book = Khata(str(tmp_path / "k.json"))

    book.answer("सुरेश 300 उधारी")
    book.answer("गणेश 120.50 उधार")

    assert "एकूण: ₹420.50" in book.answer("सगळ्यांचा हिशोब सांगा")[0]
    book.answer("शेवटची नोंद काढा")
    assert "कुल: ₹300" in book.answer("सबका उधार")[0]


def test_ordinary_talk_is_left_alone(tmp_path):
    book = Khata(str(tmp_path / "k.json"))

    for text in ["उधार लेना अच्छा है क्या?", "बिजली का हिसाब", "पैसे भेजो", "रमेश 0 उधार"]:
        assert book.answer(text) is None
    assert not (tmp_path / "k.json").exists()
