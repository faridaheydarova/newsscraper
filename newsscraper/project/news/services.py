import logging
import re
import time

from django.db import transaction

from .models import OutboxEvent
from .models import Category, Combination, Keyword, News, NewsArchive, Source
from .sites import lent_az, qafqazinfo



logger = logging.getLogger(__name__)

SITES = {
    "lent_az": lent_az,
    "qafqazinfo": qafqazinfo,
}


def normalize(text):
    return text.replace("İ", "i").replace("I", "ı").lower()


def match_keywords(news_list):
    """Yeni yaradılmış birləşmələrin id-lərini qaytarır."""
    keywords = list(Keyword.objects.all())
    combination_ids = []
    for news in news_list:
        text = normalize(f"{news.title}\n{news.description}\n{news.content}")
        for keyword in keywords:
            word = normalize(keyword.word.strip())
            if word and re.search(r"(?<!\w)" + re.escape(word), text):
                combo, created = Combination.objects.get_or_create(keyword=keyword, news=news)
                if created:
                    combination_ids.append(combo.id)
    return combination_ids


def archive_old_news(source, latest_urls):
    old_news = News.objects.filter(source=source, archive__isnull=True).exclude(
        url__in=latest_urls
    )
    archived = NewsArchive.objects.bulk_create([NewsArchive(news=n) for n in old_news])
    return len(archived)


def get_category(name):
    """'SİYASƏT' və 'Siyasət' eyni kateqoriya sayılır."""
    for category in Category.objects.all():
        if normalize(category.name) == normalize(name):
            return category
    return Category.objects.create(name=name)


def save_news(site_name, limit=20):
    site = SITES[site_name]
    source, _ = Source.objects.get_or_create(
        url=site.SOURCE_URL, defaults={"name": site.SOURCE_NAME}
    )
    items = site.parse_rss(site.fetch(site.RSS_URL))
    items.sort(key=lambda i: i["published_date"], reverse=True)
    items = items[:limit]
    if not items:
        raise ValueError(f"{site_name}: RSS boş gəldi")

    latest_urls = [i["url"] for i in items]
    existing = set(News.objects.filter(url__in=latest_urls).values_list("url", flat=True))

    created_count = 0
    for item in items:
        if item["url"] in existing:
            continue
        try:
            html = site.fetch(item["url"])
            content = site.parse_content(html)
            category_name = item["category"] or site.parse_category(html) or "Digər"
            with transaction.atomic():
                news = News.objects.create(
                    url=item["url"],
                    title=item["title"],
                    description=site.parse_description(html),
                    content=content,
                    published_date=item["published_date"],
                    source=source,
                    category=get_category(category_name),
                )
                combination_ids = match_keywords([news])
                if combination_ids:
                    OutboxEvent.objects.create(
                        event_type="news_matched",
                        payload={"combination_ids": combination_ids},
                    )
            created_count += 1
            print("Saxlandı:", item["title"], "| açar söz:", len(combination_ids))
        except Exception:
            logger.exception("Xəbər saxlanmadı: %s", item["url"])
        time.sleep(1) 

    print("Arxivə keçdi:", archive_old_news(source, latest_urls))
    return created_count


def save_news_item(news_data, matched_keywords):
    with transaction.atomic():
        news = News.objects.create(**news_data)
        combination_ids = [
            Combination.objects.create(keyword=kw, news=news).id
            for kw in matched_keywords
        ]
        if combination_ids:
            OutboxEvent.objects.create(
                event_type="news_matched",
                payload={"combination_ids": combination_ids},
            )
    return news