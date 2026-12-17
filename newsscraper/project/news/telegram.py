import logging
import time
from collections import Counter, defaultdict
from html import escape

import requests
from django.conf import settings

from .models import Combination

logger = logging.getLogger(__name__)

NEWS_PER_MESSAGE = 10


class TelegramError(Exception):
    pass


def call_telegram(method, **data):
    url = f"https://api.telegram.org/bot{settings.TELEGRAM_BOT_TOKEN}/{method}"
    try:
        result = requests.post(url, json=data, timeout=10).json()
    except (requests.RequestException, ValueError) as exc:
    
        raise TelegramError(f"Telegram-a qoşulmaq olmadı: {type(exc).__name__}") from None
    if not result.get("ok"):
        raise TelegramError(f"Telegram xətası: {result.get('description')}")
    return result["result"]


def print_chat_ids():
    for update in call_telegram("getUpdates"):
        chat = update.get("message", {}).get("chat")
        if chat:
            print(chat["id"], chat.get("first_name") or chat.get("title"))


def build_message(category, news_items):
    """news_items: [(news, [combination, ...]), ...]"""
    counts = Counter(c.keyword.word for _, combos in news_items for c in combos)
    details = ", ".join(f"{word}: {count}" for word, count in counts.most_common())
    lines = [
        f"📂 <b>{escape(category)}</b>",
        f"🔑 Tapılan açar söz: {counts.total()} ({escape(details)})",
        f"📰 Xəbər sayı: {len(news_items)}",
    ]
    for news, combos in news_items:
        words = ", ".join(c.keyword.word for c in combos)
        lines.append(f'\n• <a href="{escape(news.url)}">{escape(news.title)}</a>')
        lines.append(f"   Açar söz: {escape(words)}")
    return "\n".join(lines)


def send_notifications():
    if not settings.TELEGRAM_BOT_TOKEN or not settings.TELEGRAM_CHAT_ID:
        logger.warning("Telegram token və ya chat id yoxdur, bildiriş göndərilmədi")
        return 0

   
    groups = defaultdict(lambda: defaultdict(list))
    pending = Combination.objects.filter(telegram_notified=False).select_related(
        "keyword", "news__category"
    )
    for combo in pending:
        groups[combo.news.category.name][combo.news].append(combo)

    sent = 0
    for category, news_dict in groups.items():
        news_items = list(news_dict.items())
        for i in range(0, len(news_items), NEWS_PER_MESSAGE):
            part = news_items[i : i + NEWS_PER_MESSAGE]
            call_telegram(
                "sendMessage",
                chat_id=settings.TELEGRAM_CHAT_ID,
                text=build_message(category, part),
                parse_mode="HTML",
            )
            ids = [c.id for _, combos in part for c in combos]
            Combination.objects.filter(id__in=ids).update(telegram_notified=True)
            sent += 1
            time.sleep(1)
    return sent