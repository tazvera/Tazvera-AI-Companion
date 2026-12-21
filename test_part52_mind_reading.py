"""Part 52: it may ask how you are. It may not claim to sense it."""

import checks_log
from reasoning import ReasoningEngine

ENGINE = ReasoningEngine()
QUESTION = "आज मला बरं वाटत नाही असं वाटतंय"


def issues(answer: str) -> tuple[str, ...]:
    return ENGINE.self_check(QUESTION, answer, "mr").issues


def test_claiming_to_sense_a_feeling_is_caught():
    found = issues("मला जाणवतंय तू दुखी आहेस, काळजी करू नको.")

    assert any("sense a feeling" in issue for issue in found)


def test_claiming_a_heartbeat_is_caught():
    found = issues("तुम्हारी धड़कन तेज़ हो रही है, ऐसा मुझे लगता है.")

    assert any("sense a feeling" in issue for issue in found)


def test_asking_instead_is_allowed():
    found = issues("भाऊ, काय झालं? बरा आहेस ना? सांग मला.")

    assert not any("sense a feeling" in issue for issue in found)


def test_the_counter_names_it():
    assert checks_log.kind("Answer claims to sense a feeling, a thought or a heartbeat.") == "mind_reading"
