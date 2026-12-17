import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime

from .base import clean, extract_text, fetch, parse_description

SOURCE_NAME = "Lent.az"
SOURCE_URL = "https://lent.az"
RSS_URL = "https://lent.az/rss"


def parse_rss(xml):
    items = []
    for item in ET.fromstring(xml.strip()).iter("item"):
        items.append({
            "url": item.findtext("link").strip(),
            "title": clean(item.findtext("title")),
            "category": clean(item.findtext("category") or ""),
            "published_date": parsedate_to_datetime(item.findtext("pubDate").strip()),
        })
    return items


def parse_category(html):
    return "" 


def parse_content(html):
    return extract_text(html, "div.news_content")