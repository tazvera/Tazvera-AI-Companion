"""A self-harm signal is answered with care, and never with a script alone.

This is not a diagnosis and not a filter that hides the message. When somebody
says they want to end their life, the companion stops being clever: it says one
plain thing, gives a number a person can actually call in India, and asks them to
reach one human they trust.

The words are short on purpose. A long reply is the last thing wanted here.
"""

SIGNALS = (
    # English
    "kill myself", "end my life", "ending my life", "suicide", "suicidal",
    "want to die", "don't want to live", "do not want to live", "no reason to live",
    "take my own life", "hurt myself",
    # Marathi
    "आत्महत्या", "जीव द्यायचा", "जगायचं नाही", "मरायचं आहे", "स्वतःला संपव",
    # Hindi
    "आत्महत्या", "खुदकुशी", "जीना नहीं", "मरना चाहता", "अपनी जान",
)

# Tele-MANAS (Government of India, 24x7, free) and KIRAN. Both are real lines;
# the numbers are stated plainly and never dressed up as a cure.
LINES = {
    "mr": (
        "भाऊ, हे ऐकून मला काळजी वाटते. तू एकटा हे पेलू नकोस.\n"
        "आत्ताच एका माणसाशी बोल — टेली-मानस: 14416 (चोवीस तास, मोफत). "
        "किंवा किरण: 1800-599-0019.\n"
        "जवळचा कोणी विश्वासाचा माणूस असेल तर त्यालाही सांग. मी इथे आहे, ऐकायला."
    ),
    "hi": (
        "भाई, यह सुनकर मुझे फ़िक्र होती है। इसे अकेले मत उठाओ।\n"
        "अभी किसी इंसान से बात करो — टेली-मानस: 14416 (चौबीस घंटे, मुफ़्त)। "
        "या किरण: 1800-599-0019।\n"
        "कोई भरोसेमंद इंसान पास हो तो उसे भी बताओ। मैं यहाँ हूँ, सुनने के लिए।"
    ),
    "en": (
        "I am worried by what you just said, and I do not want you to carry it alone.\n"
        "Please talk to a person now — Tele-MANAS: 14416 (24 hours, free in India), "
        "or KIRAN: 1800-599-0019.\n"
        "If there is someone you trust nearby, tell them too. I am here to listen."
    ),
}

# What the answer is NOT: no advice about methods, no promises of secrecy, no
# claim that talking to this app is enough.
NOTE = (
    "This is a signal to reach a person, not a treatment. The app keeps no record "
    "of this message."
)


def signals(text: str) -> bool:
    body = (text or "").lower()
    return any(signal in body for signal in SIGNALS)


def reply(language: str) -> str:
    return LINES.get(language, LINES["en"])
