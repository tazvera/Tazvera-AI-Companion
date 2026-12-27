"""Udhar khata: who owes the shop how much. No model is involved, so no guessing.

Only exact short commands are understood; anything else returns None and the
companion answers as usual. The book stays in one local file.
"""

import json
import os
import re
import tempfile
from datetime import datetime
from decimal import Decimal
from pathlib import Path
from threading import Lock

MAX_AMOUNT = Decimal("10000000")
_DIGITS = str.maketrans("०१२३४५६७८९", "0123456789")
_NAME = r"(?P<name>[^\d,]{1,40}?)"
_MONEY = r"(?:₹\s*)?(?P<amount>\d+(?:\.\d{1,2})?)\s*(?:रुपये|रुपए|रुपया|रु\.?|rs\.?)?"
ENTRY = re.compile(rf"{_NAME}\s+(?:(?:को|ने|ला|कडून)\s+)?{_MONEY}\s*(?P<kind>उधारी|उधार|जमा)(?:\s+(?:दिया|दिए|दिले|किया|किए|केले|केली))?")
ASK = re.compile(rf"{_NAME}\s*(?:(?:का|की|चा|ची|चं)\s+|चा\s*|ची\s*)(?:खाता|खाते|बाकी|उधार|उधारी|हिसाब|हिशोब)(?:\s+(?:बताओ|दिखाओ|सांग|सांगा|दाखवा|कितना है|किती आहे))?")
ALL = re.compile(r"(?:सबका|सब का|सभी का|कुल|सगळ्यांचा|सर्वांचा|एकूण)\s+(?:खाता|खाते|बाकी|उधार|उधारी|हिसाब|हिशोब)(?:\s+(?:बताओ|दिखाओ|सांग|सांगा|दाखवा))?")
UNDO = re.compile(r"(?:आखिरी|पिछली|शेवटची)\s+(?:एंट्री|नोंद)\s+(?:हटाओ|मिटाओ|काढा|काढ)")
MARATHI = re.compile("चा |ची |सगळ्यां|सर्वां|एकूण|शेवटची|नोंद|काढ|सांग|किती|कडून| ला |उधारी| दिले| केले")


def _rupees(value: Decimal) -> str:
    return f"₹{value:,.2f}".removesuffix(".00")


class Khata:
    def __init__(self, path: str | None = None) -> None:
        self.path = Path(path or os.environ.get("KHATA_PATH") or "khata.json")
        self._lock = Lock()

    def _load(self) -> list[dict]:
        if not self.path.exists():
            return []
        # A damaged book must stop here, never be silently replaced by an empty one.
        return json.loads(self.path.read_text(encoding="utf-8"))

    def _save(self, rows: list[dict]) -> None:
        handle, temp = tempfile.mkstemp(dir=self.path.parent or ".", suffix=".tmp")
        with os.fdopen(handle, "w", encoding="utf-8") as out:
            json.dump(rows, out, ensure_ascii=False, indent=1)
        os.replace(temp, self.path)

    @staticmethod
    def _balance(rows: list[dict], name: str) -> Decimal:
        return sum(
            (Decimal(r["amount"]) * (1 if r["kind"] == "udhar" else -1)
             for r in rows if r["name"] == name),
            Decimal(0),
        )

    def _line(self, rows: list[dict], name: str, marathi: bool) -> str:
        left = self._balance(rows, name)
        if left < 0:
            return (f"{name} यांचे {_rupees(-left)} आगाऊ जमा आहेत।" if marathi
                    else f"{name} के {_rupees(-left)} आगे से जमा हैं।")
        return (f"{name} कडे बाकी: {_rupees(left)}" if marathi
                else f"{name} पर बाकी: {_rupees(left)}")

    def answer(self, message: str) -> tuple[str, str] | None:
        """(reply, language) for a khata command, otherwise None."""
        text = " ".join((message or "").translate(_DIGITS).split()).strip(" .?!।")
        marathi = bool(MARATHI.search(f" {text} "))
        language = "mr" if marathi else "hi"
        with self._lock:
            if match := ENTRY.fullmatch(text):
                amount = Decimal(match["amount"])
                if not 0 < amount <= MAX_AMOUNT:
                    return None
                name = match["name"].strip()
                rows = self._load()
                kind = "jama" if match["kind"] == "जमा" else "udhar"
                rows.append({"name": name, "amount": str(amount), "kind": kind,
                             "when": datetime.now().isoformat(timespec="seconds")})
                self._save(rows)
                word = "जमा" if kind == "jama" else ("उधारी" if marathi else "उधार")
                head = f"{'लिहिले' if marathi else 'लिख लिया'}: {name}, {_rupees(amount)} {word}।"
                return f"{head}\n{self._line(rows, name, marathi)}", language
            if UNDO.fullmatch(text):
                rows = self._load()
                if not rows:
                    return ("खाते रिकामे आहे।" if marathi else "खाता खाली है।"), language
                last = rows.pop()
                self._save(rows)
                word = "जमा" if last["kind"] == "jama" else "उधार"
                head = f"{'काढली' if marathi else 'हटा दी'}: {last['name']}, {_rupees(Decimal(last['amount']))} {word}।"
                return f"{head}\n{self._line(rows, last['name'], marathi)}", language
            if ALL.fullmatch(text):
                rows = self._load()
                owing = {r["name"]: self._balance(rows, r["name"]) for r in rows}
                owing = {name: left for name, left in owing.items() if left > 0}
                if not owing:
                    return ("कोणाकडेही बाकी नाही।" if marathi else "किसी पर बाकी नहीं है।"), language
                lines = [f"{name}: {_rupees(left)}" for name, left in owing.items()]
                lines.append(f"{'एकूण' if marathi else 'कुल'}: {_rupees(sum(owing.values()))}")
                return "\n".join(lines), language
            if match := ASK.fullmatch(text):
                name = match["name"].strip()
                rows = self._load()
                # An unknown name is not a khata question: let the companion answer.
                if any(r["name"] == name for r in rows):
                    return self._line(rows, name, marathi), language
        return None
