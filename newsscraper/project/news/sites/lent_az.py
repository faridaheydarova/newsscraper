import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime

import requests
from bs4 import BeautifulSoup

SOURCE_NAME = "Lent.az"
SOURCE_URL = "https://lent.az"
RSS_URL = "https://lent.az/rss"
HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; NewsBot/1.0)"}

def fetch(url):
    response = requests.get(url, headers=HEADERS, timeout=10)
    response.raise_for_status()
    return response.content


def clean(html):
    """HTML teqlərini və artıq boşluqları silir."""
    return " ".join(BeautifulSoup(html, "html.parser").get_text().split())


def extract_text(html, selector):
    """Səhifədən verilən blokun təmiz mətnini çıxarır."""
    body = BeautifulSoup(html, "html.parser").select_one(selector)
    if body is None:
        raise ValueError(f"{selector} tapılmadı, saytın strukturu dəyişib")
    for junk in body.select("script, style, iframe"):
        junk.decompose()
    lines = (" ".join(line.split()) for line in body.get_text().splitlines())
    return "\n".join(line for line in lines if line)


def parse_description(html):
    tag = BeautifulSoup(html, "html.parser").select_one("meta[name=description]")
    return clean(tag.get("content", "")) if tag else ""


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