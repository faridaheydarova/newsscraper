from .keywords import keyword_in_tokens, tokenize
from .models import Keyword, KeywordAlias, News
from .translit import closest_word, find_spelling, to_latin


def resolve_query(user_input, vocabulary):
    """İstifadəçinin yazdığını axtarılacaq Azərbaycan sözünə çevirir."""
    spellings = {k.word: k.word for k in Keyword.objects.all()}
    for alias in KeywordAlias.objects.select_related("keyword"):
        spellings[alias.word] = alias.keyword.word
    found = find_spelling(user_input, spellings)
    if found:
        return spellings[found]

  
    query = to_latin(user_input)
    if query in vocabulary:
        return query
    return closest_word(query, vocabulary, min_score=0.75) or query


def search_news(user_input):
    news_tokens = [
        (news, tokenize(f"{news.title}\n{news.description}\n{news.content}"))
        for news in News.objects.filter(source__language="az").select_related("source", "category")
    ]
    vocabulary = {token for _, tokens in news_tokens for token in tokens}
    word = resolve_query(user_input, vocabulary)
    return word, [news for news, tokens in news_tokens if keyword_in_tokens(word, tokens)]