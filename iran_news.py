#!/usr/bin/env python3
"""
Hourly Iran War News Updater
Fetches and displays the latest news about the war/conflict in Iran
from multiple RSS feeds. Scheduled to run every hour between 8am and 11pm.
"""

import urllib.request
import xml.etree.ElementTree as ET
import datetime
import sys
import os
import re

# RSS feeds covering Middle East / Iran conflict news
RSS_FEEDS = [
    {
        "name": "BBC Middle East",
        "url": "https://feeds.bbci.co.uk/news/world/middle_east/rss.xml",
    },
    {
        "name": "Al Jazeera",
        "url": "https://www.aljazeera.com/xml/rss/all.xml",
    },
    {
        "name": "Reuters World News",
        "url": "https://feeds.reuters.com/reuters/worldnews",
    },
    {
        "name": "AP News",
        "url": "https://rsshub.app/apnews/topics/ap-top-news",
    },
]

IRAN_KEYWORDS = [
    "iran", "tehran", "irgc", "iranian", "persian",
    "khamenei", "pezeshkian", "nuclear", "strait of hormuz",
    "middle east war", "israel iran", "us iran",
]

LOG_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "iran_news.log")


def is_iran_related(title: str, description: str) -> bool:
    """Return True if the article is related to Iran."""
    text = (title + " " + description).lower()
    return any(kw in text for kw in IRAN_KEYWORDS)


def fetch_feed(name: str, url: str) -> list[dict]:
    """Fetch and parse an RSS feed, returning Iran-related articles."""
    articles = []
    try:
        req = urllib.request.Request(
            url,
            headers={"User-Agent": "IranNewsBot/1.0 (news aggregator)"},
        )
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = resp.read()

        root = ET.fromstring(data)

        # Handle both RSS 2.0 and Atom namespaces
        ns = {"atom": "http://www.w3.org/2005/Atom"}
        items = root.findall(".//item") or root.findall(".//atom:entry", ns)

        for item in items[:20]:  # Check latest 20 items per feed
            title_el = item.find("title") or item.find("atom:title", ns)
            desc_el = (
                item.find("description")
                or item.find("summary")
                or item.find("atom:summary", ns)
            )
            link_el = item.find("link") or item.find("atom:link", ns)
            pub_el = item.find("pubDate") or item.find("published") or item.find("atom:published", ns)

            title = (title_el.text or "").strip() if title_el is not None else ""
            desc = (desc_el.text or "").strip() if desc_el is not None else ""
            # Strip HTML tags from description
            desc = re.sub(r"<[^>]+>", "", desc)
            link = ""
            if link_el is not None:
                link = link_el.text or link_el.get("href", "") or ""
            pub = (pub_el.text or "").strip() if pub_el is not None else ""

            if title and is_iran_related(title, desc):
                articles.append(
                    {
                        "source": name,
                        "title": title,
                        "description": desc[:300] + ("..." if len(desc) > 300 else ""),
                        "link": link.strip(),
                        "published": pub,
                    }
                )
    except Exception as exc:
        print(f"  [WARNING] Could not fetch {name}: {exc}", file=sys.stderr)

    return articles


def deduplicate(articles: list[dict]) -> list[dict]:
    """Remove near-duplicate articles based on similar titles."""
    seen_words: set[frozenset] = set()
    unique = []
    for art in articles:
        words = frozenset(art["title"].lower().split())
        # Consider duplicates if they share >60% of title words
        is_dup = any(
            len(words & prev) / max(len(words | prev), 1) > 0.6
            for prev in seen_words
        )
        if not is_dup:
            seen_words.add(words)
            unique.append(art)
    return unique


def display_and_log(articles: list[dict]) -> None:
    """Print the news update to stdout and append to the log file."""
    now = datetime.datetime.now().strftime("%A, %B %d %Y %I:%M %p")
    separator = "=" * 70

    lines = [
        "",
        separator,
        f"  IRAN WAR NEWS UPDATE  —  {now}",
        separator,
    ]

    if not articles:
        lines.append("  No new Iran-related articles found in this update cycle.")
    else:
        lines.append(f"  Found {len(articles)} article(s):\n")
        for i, art in enumerate(articles, 1):
            lines.append(f"  [{i}] {art['title']}")
            lines.append(f"      Source : {art['source']}")
            if art["published"]:
                lines.append(f"      Date   : {art['published']}")
            if art["description"]:
                lines.append(f"      Summary: {art['description']}")
            if art["link"]:
                lines.append(f"      Link   : {art['link']}")
            lines.append("")

    lines.append(separator)
    output = "\n".join(lines)

    print(output)

    # Append to log file
    with open(LOG_FILE, "a", encoding="utf-8") as fh:
        fh.write(output + "\n")


def main() -> None:
    now = datetime.datetime.now()
    hour = now.hour

    # Safety check: only run between 8am (hour 8) and 11pm (hour 23)
    if not (8 <= hour <= 23):
        print(f"Outside scheduled window (8am–11pm). Current hour: {hour}. Exiting.")
        sys.exit(0)

    print(f"Fetching Iran news from {len(RSS_FEEDS)} source(s)...")
    all_articles: list[dict] = []

    for feed in RSS_FEEDS:
        results = fetch_feed(feed["name"], feed["url"])
        print(f"  {feed['name']}: {len(results)} relevant article(s) found")
        all_articles.extend(results)

    unique_articles = deduplicate(all_articles)
    display_and_log(unique_articles)

    print(f"\nLog saved to: {LOG_FILE}")


if __name__ == "__main__":
    main()
