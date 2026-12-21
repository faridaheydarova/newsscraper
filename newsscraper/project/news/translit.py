import difflib
import re
from functools import lru_cache

from anyascii import anyascii

from .keywords import fold, keyword_in_tokens, tokenize

# Rus və köhnə Azərbaycan kirili → sadələşdirilmiş latın
CYRILLIC = str.maketrans({
    "а": "a", "б": "b", "в": "v", "г": "g", "д": "d", "е": "e", "ё": "yo", "ж": "j",
    "з": "z", "и": "i", "й": "y", "к": "k", "л": "l", "м": "m", "н": "n", "о": "o",
    "п": "p", "р": "r", "с": "s", "т": "t", "у": "u", "ф": "f", "х": "x", "ц": "s",
    "ч": "c", "ш": "s", "щ": "s", "ъ": "", "ы": "i", "ь": "", "э": "e", "ю": "yu", "я": "ya",
    "ә": "e", "ө": "o", "ү": "u", "ғ": "g", "ҝ": "g", "ҹ": "c", "һ": "h", "ј": "y",
})


@lru_cache(maxsize=50_000)
def to_latin(text):
    text = fold(text).replace("дж", "c").replace("гя", "ge").translate(CYRILLIC)
    return fold(anyascii(text))


def sound(word):
    return word.replace("q", "k").replace("g", "k").replace("x", "h")


def skeleton(word):
    return re.sub(r"[aeiouyw ]", "", sound(word))


def closest_word(query, words, min_score):
    key = skeleton(query)
    if len(key) < 2:
        return None
    best, best_score = None, min_score
    for word in words:
        latin = to_latin(word)
        if skeleton(latin) == key:
            score = difflib.SequenceMatcher(None, sound(query), sound(latin)).ratio()
            if score > best_score or (best is None and score == best_score):
                best, best_score = word, score
    return best


def find_spelling(user_input, words):
    query = to_latin(user_input)
    tokens = tokenize(query)
    if not tokens:
        return None
    # 1. Eyni söz və ya şəkilçili forması: бакыда → Bakı
    for word in words:
        latin = to_latin(word)
        if len(tokenize(latin)) == len(tokens) and keyword_in_tokens(latin, tokens):
            return word
    # Ərəb yazısında saitlər yazılmır, ona görə orada təxmini müqayisə etmirik
    words = [w for w in words if not re.search(r"[\u0600-\u06FF]", w)]
    # 2. Saitləri fərqli yazılış: Баку → Bakı
    found = closest_word(query, words, min_score=0.6)
    if found:
        return found
    # 3. Hərf səhvi
    by_latin = {to_latin(w): w for w in words}
    close = difflib.get_close_matches(query, by_latin, n=1, cutoff=0.8)
    return by_latin[close[0]] if close else None