import difflib
import re
from functools import lru_cache

AZ_FOLD = str.maketrans("əıöüşçğ", "eiouscg")
ARABIC_FOLD = str.maketrans({
    "أ": "ا", "إ": "ا", "آ": "ا", "ٱ": "ا",
    "ي": "ی", "ى": "ی", "ئ": "ی",
    "ك": "ک", "ة": "ه", "ؤ": "و",
    "\u200c": "", 
})
ARABIC_MARKS = re.compile(r"[\u064B-\u065F\u0670\u0640]")


def fold(text):
    """Kiçik hərf, Azərbaycan hərfləri latına, ərəb yazısının variantları birə."""
    text = text.replace("İ", "i").replace("I", "ı").lower().translate(AZ_FOLD)
    return ARABIC_MARKS.sub("", text).translate(ARABIC_FOLD)


def tokenize(text):
    return re.findall(r"\w+", fold(text))

LANGUAGES = {
    "az": {
        "prefixes": (),
        "suffixes": (
            "lar", "ler", "da", "de", "ta", "te", "dan", "den", "tan", "ten",
            "a", "e", "ya", "ye", "i", "u", "ni", "nu", "yi", "yu",
            "in", "un", "nin", "nun", "im", "um", "imiz", "umuz", "iniz", "unuz",
            "miz", "muz", "niz", "nuz", "si", "su", "sin", "sun",
            "ki", "dir", "dur", "tir", "tur",
        ),
    },
    "fa": {
        "prefixes": (),
        "suffixes": ("ها", "های", "هایی", "ان", "ی", "ای", "یی", "م", "ت", "ش", "مان", "تان", "شان"),
    },
    "ar": {
        "prefixes": ("و", "ف", "ب", "ل", "ک", "ال", "لل"),
        "suffixes": ("ات", "ون", "ین", "ان", "ه", "ها", "هم", "هن", "کم", "نا", "ی"),
    },
    "ru": {
        "prefixes": (),
        "suffixes": (
            "а", "я", "ы", "и", "е", "у", "ю", "ом", "ем", "ам", "ям", "ах", "ях",
            "ами", "ями", "ов", "ев", "ей", "ой", "ий", "ый", "ая", "ую", "ых", "их",
        ),
    },
    "tr": {
        "prefixes": (),
        "suffixes": (
            "lar", "ler", "da", "de", "ta", "te", "dan", "den", "tan", "ten",
            "in", "un", "nin", "nun", "a", "e", "ya", "ye", "i", "u",
            "li", "lu", "siz", "sız", "ki", "dir", "dur", "tir", "tur",
        ),
    },
    "en": {
        "prefixes": (),
        "suffixes": (
            "s", "es", "ed", "ing", "er", "ers", "ly", "ion", "ions",
            "ment", "ments", "ness", "able", "al", "ist", "ism",
        ),
    },
}
for rules in LANGUAGES.values():
    rules["prefixes"] = tuple(fold(p) for p in rules["prefixes"])
    rules["suffixes"] = tuple(fold(s) for s in rules["suffixes"])


@lru_cache(maxsize=None)
def is_chain(rest, parts):
    if not rest:
        return True
    return any(rest.startswith(p) and is_chain(rest[len(p):], parts) for p in parts)


def word_forms(word, language):
    """Sözün dəyişən formaları: az: uşaq → uşağı, ar: مدرسة → مدرسات."""
    forms = {word}
    if language == "az" and len(word) > 3 and word[-1] in "qk":
        forms.add(word[:-1] + ("g" if word[-1] == "q" else "y"))
    if language == "ar" and len(word) > 3 and word.endswith("ه"):
        forms.add(word[:-1])
    return forms


def word_matches(token, word, language):
    rules = LANGUAGES[language]
    for form in word_forms(word, language):
        start = token.find(form)
        while start != -1:
            prefix, rest = token[:start], token[start + len(form):]
            if is_chain(prefix, rules["prefixes"]) and is_chain(rest, rules["suffixes"]):
                return True
            start = token.find(form, start + 1)
    return False


def keyword_in_tokens(keyword, tokens, language="az"):
    words = tokenize(keyword)
    if not words:
        return False
    n = len(words)
    for i in range(len(tokens) - n + 1):
        window = tokens[i:i + n]
        if all(word_matches(t, w, language) for t, w in zip(window, words)):
            return True
    return False


def find_keyword(user_input, keywords):
    query = tokenize(user_input)
    for language in LANGUAGES:
        for spelling, keyword in keywords.items():
            if len(tokenize(spelling)) == len(query) and keyword_in_tokens(spelling, query, language):
                return keyword
    folded = {" ".join(tokenize(s)): k for s, k in keywords.items()}
    close = difflib.get_close_matches(" ".join(query), folded, n=1, cutoff=0.8)
    return folded[close[0]] if close else None