import requests
from bs4 import BeautifulSoup

HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; NewsBot/1.0)"}


def fetch(url):
    response = requests.get(url, headers=HEADERS, timeout=10)
    response.raise_for_status()
    return response.content


def clean(html):
    return " ".join(BeautifulSoup(html, "html.parser").get_text().split())


def extract_text(html, selector):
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