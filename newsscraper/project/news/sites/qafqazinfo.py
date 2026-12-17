import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime

from bs4 import BeautifulSoup

from .lent_az import clean, extract_text, fetch, parse_description

SOURCE_NAME = "Qafqazinfo"
SOURCE_URL = "https://qafqazinfo.az"
RSS_URL = "https://qafqazinfo.az/rss"


def parse_rss(xml):
    items = []
    for item in ET.fromstring(xml.strip()).iter("item"):
        url = item.findtext("link").strip()
        items.append({
            "url": url.replace("://www.", "://"),
            "title": clean(item.findtext("title")),
            "category": "", 
            "published_date": parsedate_to_datetime(item.findtext("pubDate").strip()),
        })
    return items


def parse_category(html):
    tag = BeautifulSoup(html, "html.parser").select_one(".news-time a[href*='/news/category/']")
    return clean(str(tag)) if tag else ""


def parse_content(html):
    return extract_text(html, "div.news_text")