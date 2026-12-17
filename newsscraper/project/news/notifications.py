import logging
from collections import Counter, defaultdict
from html import escape

from django.conf import settings
from django.core.mail import send_mail

from .models import Combination

logger = logging.getLogger(__name__)


def build_email(groups):
    """groups: {kateqoriya: {xəbər: [açar söz, ...]}}"""
    totals = {
        category: sum(len(words) for words in news_dict.values())
        for category, news_dict in groups.items()
    }
    summary = ", ".join(f"{category}: {count}" for category, count in totals.items())
    subject = f"{sum(totals.values())} açar söz tapıldı ({summary})"

    text, html = [], []
    for category, news_dict in groups.items():
        counts = Counter(word for words in news_dict.values() for word in words)
        details = ", ".join(f"{word}: {count}" for word, count in counts.most_common())
        header = f"Tapılan açar söz: {totals[category]} ({details})"

        text.append(f"\n{category}\n{header}")
        html.append(f"<h2>{escape(category)}</h2><p>{escape(header)}</p><ul>")
        for news, words in news_dict.items():
            found = ", ".join(words)
            text.append(f"- {news.title} [{found}]\n  {news.url}")
            html.append(
                f'<li><a href="{escape(news.url)}">{escape(news.title)}</a>'
                f"<br>Açar söz: <b>{escape(found)}</b></li>"
            )
        html.append("</ul>")
    return subject, "\n".join(text), "".join(html)


def send_email_notification():
    if not settings.EMAIL_USER or not settings.NOTIFY_EMAILS:
        logger.warning("Mail ayarları yoxdur, bildiriş göndərilmədi")
        return 0

    pending = list(
        Combination.objects.filter(notified=False).select_related("keyword", "news__category")
    )
    if not pending:
        return 0

    groups = defaultdict(lambda: defaultdict(list))
    for combo in pending:
        groups[combo.news.category.name][combo.news].append(combo.keyword.word)

    subject, text, html = build_email(groups)
    send_mail(subject, text, None, settings.NOTIFY_EMAILS, html_message=html)
    Combination.objects.filter(id__in=[c.id for c in pending]).update(notified=True)
    return len(pending)