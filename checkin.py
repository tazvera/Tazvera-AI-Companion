"""A gentle check-in, and the honest limits of what a camera can tell.

A camera can see a face. It cannot see a feeling. So this module never claims to
know that somebody is sad: it notices only that a check-in is worth offering, and
the words it produces are a question, not a diagnosis.

Heartbeat is not here at all. Reading a pulse from a webcam is unreliable and it
is a medical measurement; guessing at it would be worse than saying nothing.
"""

CHECKIN_WORDS = (
    "एकटा", "दुखी", "कष्ट", "तणाव", "थकलो", "रडत",
    "अकेला", "उदास", "तनाव", "थका", "परेशान",
    "alone", "sad", "tired", "stressed", "upset",
)

# One short line per language, always a question, never a verdict.
LINES = {
    "mr": "भाऊ, काय करत आहेस? बरा आहेस ना? काही बोलायचं असेल तर सांग.",
    "hi": "भाऊ, क्या कर रहे हो? ठीक हो ना? कुछ कहना हो तो बताओ.",
    "en": "Bhau, what are you doing? Are you all right? Tell me if something is wrong.",
}


def asks_for_a_checkin(message: str) -> bool:
    text = (message or "").lower()
    return any(word in text for word in CHECKIN_WORDS)


def line_for(language: str) -> str:
    return LINES.get(language, LINES["en"])


def note() -> str:
    """What this feature may and may not claim."""
    return (
        "A camera can notice a face; it cannot read a feeling, and it cannot read "
        "a heartbeat. This asks how you are instead of deciding for you."
    )
