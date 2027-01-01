"""Is a message only asking about something, rather than asking for it to be done?

Used to skip the approval step for plain questions. When in doubt the answer is
no, and approval is still asked for.
"""

import re

# A word that shows a question about how something is or works.
ASKING = re.compile(
    "क्या है|क्या होता|कैसे|कब|क्यों|सुरक्षित|म्हणजे|कसे|कसा|कसं|कधी|का बर|"
    "what is|how do i|how to|how does|is it safe"
)
# Anything that sounds like a request to act wins over the question words.
COMMAND = re.compile(
    "भेजो|भेज दो|भेज दीजिए|भेज देना|कर दो|कर दीजिए|करो|करें|सकते|सकता|सकती|"
    "पाठवा|पाठव(?![\u0900-\u097F])|कर ना|करून दे|शकतोस|शकता|शकतो|"
    "please|can you|could you|for me|how do i send|how to send|send money|transfer|\\bsync\\b"
)


def only_asking(message: str) -> bool:
    text = (message or "").lower()
    return bool(ASKING.search(text)) and not COMMAND.search(text)
