import re
import sys
import time
from datetime import date
from pathlib import Path
from urllib.parse import urlparse
from urllib.robotparser import RobotFileParser

import requests
from bs4 import BeautifulSoup
from robots_check import allowed

SOURCES = Path("data/sources.txt")
OUT = Path("data/raw")
HEADERS = {"User-Agent": "Academic-RAG-project (student research)"}
DELAY = 2  # seconds between requests

OUT.mkdir(parents=True, exist_ok=True)
robots_cache = {}


def allowed_old(url: str) -> bool:
    parts = urlparse(url)
    base = f"{parts.scheme}://{parts.netloc}"
    if base not in robots_cache:
        rp = RobotFileParser()
        rp.set_url(base + "/robots.txt")
        try:
            rp.read()
        except Exception:
            pass
        robots_cache[base] = rp
    return robots_cache[base].can_fetch(HEADERS["User-Agent"], url)


def clean_text(html: str):
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(["script", "style", "nav", "footer", "header", "form", "aside", "noscript"]):
        tag.decompose()
    title = soup.title.get_text(strip=True) if soup.title else ""
    main = soup.find("main") or soup.find("article") or soup.body or soup
    lines = []
    for el in main.find_all(["h1", "h2", "h3", "h4", "p", "li", "td", "th"]):
        text = el.get_text(" ", strip=True)
        if not text:
            continue
        if el.name in ("h1", "h2", "h3", "h4"):
            lines.append("\n" + "#" * int(el.name[1]) + " " + text)
        elif el.name == "li":
            lines.append("- " + text)
        else:
            lines.append(text)
    return title, "\n".join(lines).strip()


def slug(url: str) -> str:
    parts = urlparse(url)
    s = re.sub(r"[^a-zA-Z0-9]+", "_", parts.netloc + parts.path).strip("_")
    return s[:80] or "page"


def main():
    if not SOURCES.exists():
        sys.exit("Create data/sources.txt first (one 'URL lang' per line).")
    count = 0
    for line in SOURCES.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        count += 1
        url, *rest = line.split()
        lang = rest[0] if rest else "unk"
        if not allowed(url):
            print(f"SKIP (robots.txt): {url}")
            continue
        try:
            r = requests.get(url, headers=HEADERS, timeout=30)
            r.raise_for_status()
        except Exception as e:
            print(f"FAIL: {url} -> {e}")
            continue
        if r.encoding in (None, "ISO-8859-1"):
            r.encoding = r.apparent_encoding
        title, text = clean_text(r.text)
        if len(text) < 200:
            print(f"WARN (little text, maybe JavaScript page): {url}")
        name = f"{slug(url)}_{lang}.txt"
        header = f"SOURCE: {url}\nTITLE: {title}\nLANGUAGE: {lang}\nRETRIEVED: {date.today()}\n\n"
        (OUT / name).write_text(header + text, encoding="utf-8")
        print(f"OK: {name} ({len(text)} chars)")
        time.sleep(DELAY)
    if count == 0:
        print("No URLs found in data/sources.txt")


if __name__ == "__main__":
    main()

