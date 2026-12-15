"""
Offline Unicode Script Ranges, Character N-Gram & Lexical Profiles for 20+ Languages.
Zero external API dependencies. Designed for local-first execution and future Tazvera-SLM integration.
"""

from __future__ import annotations

from typing import Dict, FrozenSet, Sequence, Tuple


UNICODE_SCRIPT_RANGES: Sequence[Tuple[str, int, int]] = (
    ("Devanagari", 0x0900, 0x097F),
    ("Bengali", 0x0980, 0x09FF),
    ("Gurmukhi", 0x0A00, 0x0A7F),
    ("Gujarati", 0x0A80, 0x0AFF),
    ("Oriya", 0x0B00, 0x0B7F),
    ("Tamil", 0x0B80, 0x0BFF),
    ("Telugu", 0x0C00, 0x0C7F),
    ("Kannada", 0x0C80, 0x0CFF),
    ("Malayalam", 0x0D00, 0x0D7F),
    ("Sinhala", 0x0D80, 0x0DFF),
    ("Thai", 0x0E00, 0x0E7F),
    ("Tibetan", 0x0F00, 0x0FFF),
    ("Myanmar", 0x1000, 0x109F),
    ("Georgian", 0x10A0, 0x10FF),
    ("Hangul", 0xAC00, 0xD7AF),
    ("Hiragana", 0x3040, 0x309F),
    ("Katakana", 0x30A0, 0x30FF),
    ("CJK", 0x4E00, 0x9FFF),
    ("Arabic", 0x0600, 0x06FF),
    ("Hebrew", 0x0590, 0x05FF),
    ("Cyrillic", 0x0400, 0x04FF),
    ("Greek", 0x0370, 0x03FF),
    ("Latin", 0x0041, 0x024F),
)

UNIQUE_SCRIPT_DEFAULT_LANG: Dict[str, str] = {
    "Bengali": "bn",
    "Gurmukhi": "pa",
    "Gujarati": "gu",
    "Oriya": "or",
    "Tamil": "ta",
    "Telugu": "te",
    "Kannada": "kn",
    "Malayalam": "ml",
    "Sinhala": "si",
    "Thai": "th",
    "Tibetan": "bo",
    "Myanmar": "my",
    "Georgian": "ka",
    "Hangul": "ko",
    "Hiragana": "ja",
    "Katakana": "ja",
    "CJK": "zh",
    "Hebrew": "he",
    "Greek": "el",
}

# Shared-script lexicons with high-signal discriminating function words & morphological endings
DEVANAGARI_LEXICON: Dict[str, FrozenSet[str]] = {
    "mr": frozenset({
        "आहे", "आहेत", "आहोत", "आहेस", "नाही", "नाहीत", "काय", "कसे", "कसा", "कशी",
        "मला", "तुला", "तुम्ही", "आम्ही", "त्यांना", "माझं", "माझे", "माझी", "तुझं", "तुझे",
        "करा", "सांगा", "द्या", "घ्या", "झाले", "होते", "असते", "म्हणजे", "त्यामुळे", "पण",
        "आणि", "कसं", "कुठे", "केव्हा", "का", "हवे", "पाहिजे", "नको", "होय", "धन्यवाद",
        "नमस्कार", "बरे", "छान", "सुरू", "माहिती", "मदत", "आज", "उद्या", "येथे", "तिथे",
    }),
    "hi": frozenset({
        "है", "हैं", "हूँ", "हो", "नहीं", "क्या", "कैसे", "कैसा", "कैसी",
        "मुझे", "तुझे", "तुम", "आप", "हम", "मेरा", "मेरी", "मेरे", "तुम्हारा", "तुम्हारी",
        "करो", "बताओ", "दो", "लो", "हुआ", "था", "थी", "थे", "क्योंकि", "इसलिए", "लेकिन",
        "और", "कहाँ", "कब", "क्यों", "चाहिए", "मत", "हाँ", "धन्यवाद", "शुक्रिया",
        "नमस्ते", "ठीक", "अच्छा", "जानकारी", "मदद", "आज", "कल", "यहाँ", "वहाँ",
    }),
    "ne": frozenset({
        "छ", "छन्", "छु", "छौ", "होइन", "के", "कसरी", "मलाई", "तपाईं", "हामी",
        "मेरो", "तिम्रो", "गर्नुहोस्", "भन्नुहोस्", "भयो", "थियो", "किनभने", "र", "कहाँ",
        "नमस्ते", "कस्तो", "सहयोग", "जानकारी", "आज", "भोलि", "छैन", "हो",
    }),
    "kok": frozenset({
        "आसा", "आसात", "ना", "कितें", "कशें", "म्हाका", "तुका", "तुमी", "आमी",
        "म्हजें", "तुजें", "करात", "सांगात", "जालें", "पूण", "आनी", "खंय",
        "देव", "बरें", "करूं", "मजत", "म्हण", "हांगा", "थंय", "आयज", "फाल्यां",
    }),
}

LATIN_LEXICON: Dict[str, FrozenSet[str]] = {
    "en": frozenset({
        "the", "is", "are", "was", "were", "what", "how", "why", "where", "when",
        "please", "help", "can", "you", "my", "your", "this", "that", "with", "for",
        "hello", "thanks", "thank", "status", "check", "node", "memory", "language",
        "system", "today", "need", "verify", "security", "local", "privacy",
    }),
    "es": frozenset({
        "el", "la", "los", "las", "es", "son", "qué", "cómo", "por", "para",
        "hola", "gracias", "ayuda", "puedes", "mi", "tu", "esta", "este", "con", "idioma",
        "necesito", "hoy", "sistema", "estado", "favor", "buenos", "días", "sobre",
    }),
    "fr": frozenset({
        "le", "la", "les", "est", "sont", "quoi", "comment", "pourquoi", "où", "avec",
        "bonjour", "merci", "aide", "pouvez", "vous", "mon", "ton", "cette", "dans", "langue",
        "besoin", "aujourd", "hui", "système", "état", "vérifier", "pour", "des", "une",
    }),
    "de": frozenset({
        "der", "die", "das", "ist", "sind", "was", "wie", "warum", "wo", "mit",
        "hallo", "danke", "hilfe", "können", "sie", "mein", "dein", "nicht", "und", "sprache",
    }),
    "pt": frozenset({
        "o", "a", "os", "as", "é", "são", "que", "como", "por", "para",
        "olá", "obrigado", "ajuda", "pode", "meu", "seu", "esta", "com", "idioma", "você",
    }),
    "sw": frozenset({
        "habari", "asante", "msaada", "tafadhali", "nini", "vipi", "wapi", "lini",
        "mimi", "wewe", "sisi", "yangu", "yako", "ndiyo", "hapana", "lugha", "karibu",
    }),
}

ARABIC_LEXICON: Dict[str, FrozenSet[str]] = {
    "ur": frozenset({
        "ہے", "ہیں", "ہوں", "نہیں", "کیا", "کیسے", "مجھے", "آپ", "ہم", "میرا", "میری",
        "مدد", "شکریہ", "سلام", "اور", "لیکن", "کہاں", "کب", "کیوں", "زبان", "چاہیے",
        "السلام", "علیکم", "آج", "کام", "معلومات", "براہ", "کرم",
    }),
    "ar": frozenset({
        "هذا", "هذه", "كيف", "ماذا", "لماذا", "أين", "متى", "شكرا", "مرحبا", "مساعدة",
        "من", "في", "على", "إلى", "نعم", "لا", "اللغة", "أنا", "أنت", "نحن",
        "النظام", "اليوم", "أحتاج", "يرجى", "التحقق", "الخصوصية",
    }),
}

CYRILLIC_LEXICON: Dict[str, FrozenSet[str]] = {
    "ru": frozenset({
        "что", "как", "почему", "где", "когда", "привет", "спасибо", "помощь", "пожалуйста",
        "это", "мой", "твой", "язык", "да", "нет", "и", "в", "на", "с",
        "мне", "нужна", "сегодня", "проверить", "систему", "информация", "здравствуйте",
    }),
    "uk": frozenset({
        "що", "як", "чому", "де", "коли", "привіт", "дякую", "допомога", "будь", "ласка",
        "це", "мій", "твій", "мова", "так", "ні", "і", "в", "на", "з",
    }),
}

# Target 20 core evaluation languages
CORE_20_LANGUAGES: Tuple[str, ...] = (
    "en", "hi", "mr", "ne", "kok",
    "bn", "pa", "gu", "ta", "te",
    "kn", "ml", "ur", "ar", "es",
    "fr", "ru", "zh", "ja", "ko",
)

LANGUAGE_DISPLAY_NAMES: Dict[str, str] = {
    "en": "English",
    "hi": "Hindi (हिंदी)",
    "mr": "Marathi (मराठी)",
    "ne": "Nepali (नेपाली)",
    "kok": "Konkani (कोंकणी)",
    "bn": "Bengali (বাংলা)",
    "pa": "Punjabi (ਪੰਜਾਬੀ)",
    "gu": "Gujarati (ગુજરાતી)",
    "or": "Odia (ଓଡ଼ିଆ)",
    "ta": "Tamil (தமிழ்)",
    "te": "Telugu (తెలుగు)",
    "kn": "Kannada (ಕನ್ನಡ)",
    "ml": "Malayalam (മലയാളം)",
    "ur": "Urdu (اردو)",
    "ar": "Arabic (العربية)",
    "es": "Spanish (Español)",
    "fr": "French (Français)",
    "de": "German (Deutsch)",
    "pt": "Portuguese (Português)",
    "ru": "Russian (Русский)",
    "uk": "Ukrainian (Українська)",
    "ja": "Japanese (日本語)",
    "ko": "Korean (한국어)",
    "zh": "Chinese (中文)",
    "sw": "Swahili (Kiswahili)",
}
