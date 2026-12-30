"""Short by default, longer only when the question asks for it.

A small model writes long. A person on a phone wants the answer, not an essay.
This decides the budget from the question itself, and trims at a sentence
boundary so nothing is cut mid-word.
"""

DETAIL_WORDS = (
    "explain", "detail", "step by step", "steps", "why", "compare", "example",
    "सविस्तर", "तपशील", "पायरी", "पायऱ्या", "उदाहरण", "समजावून",
    "विस्तार", "विस्तृत", "कदम", "उदाहरण", "क्यों", "समझाओ",
)

SHORT_SENTENCES = 3
DETAIL_SENTENCES = 12


def wants_detail(message: str) -> bool:
    text = (message or "").lower()
    return any(word in text for word in DETAIL_WORDS)


def sentence_limit(message: str) -> int:
    return DETAIL_SENTENCES if wants_detail(message) else SHORT_SENTENCES


def shorten(reply: str, limit: int) -> str:
    """Keep the first `limit` sentences; cut only at a sentence end."""
    if isinstance(limit, bool) or not isinstance(limit, int) or limit <= 0:
        raise ValueError("sentence limit must be a positive integer")
    text = (reply or "").strip()
    if not text:
        return text

    sentences: list[str] = []
    current = ""
    for character in text:
        current += character
        if character in ".!?।":
            sentences.append(current)
            current = ""
            if len(sentences) >= limit:
                break

    if len(sentences) < limit and current.strip():
        sentences.append(current)

    if len(sentences) < limit:
        return text

    kept = "".join(sentences).strip()
    return kept if kept == text else kept.rstrip() + " …"


def instruction(message: str) -> str:
    """The line the model is given about length."""
    if wants_detail(message):
        return "Answer fully, with the steps or the reasoning the question asks for."
    return (
        f"Answer in at most {SHORT_SENTENCES} short sentences. "
        "No preamble, no summary at the end."
    )
