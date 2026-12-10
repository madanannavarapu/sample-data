"""News fetcher — Google News RSS, free, no key.

Source: news.google.com RSS search (hl=en-IN, gl=IN, ceid=IN:en).
Returns up to 10 items: title, link, pubDate, source name.
Empty pulls set the news_empty flag via put_empty — never fake items.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from urllib.parse import quote_plus
import xml.etree.ElementTree as ET

import requests

from finance_mcp.cache import TTLCache

_NEWS_URL = ("https://news.google.com/rss/search?q={q}"
             "&hl=en-IN&gl=IN&ceid=IN:en")
_HEADERS = {"User-Agent": "finance-mcp/0.1.0"}


@dataclass
class NewsItem:
    title: str
    link: str = ""
    pub_date: str = ""
    source: str = ""


def _parse(xml_text: str) -> list[NewsItem]:
    root = ET.fromstring(xml_text)
    items: list[NewsItem] = []
    for it in root.iter("item"):
        title = (it.findtext("title") or "").strip()
        if not title:
            continue
        src_el = it.find("source")
        items.append(NewsItem(
            title=title,
            link=(it.findtext("link") or "").strip(),
            pub_date=(it.findtext("pubDate") or "").strip(),
            source=(src_el.text.strip() if src_el is not None and
                    src_el.text else ""),
        ))
        if len(items) >= 10:
            break
    return items


def fetch_news(query: str, cache: TTLCache | None = None) -> list[NewsItem]:
    """Return up to 10 news items for *query* (cached 30m via TTLCache)."""
    if cache is not None:
        entry = cache.get("news", query)
        if entry is not None and not entry.stale and not entry.empty:
            return [NewsItem(title=t) for t in str(entry.value).split("\n")
                    if t.strip()]
    try:
        r = requests.get(_NEWS_URL.format(q=quote_plus(query)),
                         headers=_HEADERS, timeout=15)
        if r.status_code != 200:
            if cache is not None:
                cache.put_empty("news", query)
            raise ConnectionError(f"news HTTP {r.status_code}")
        items = _parse(r.text)
    except (ConnectionError, ET.ParseError):
        raise
    except Exception as e:
        raise ConnectionError(f"news unavailable for {query}: {e}")
    if not items:
        if cache is not None:
            cache.put_empty("news", query)
        return []
    if cache is not None:
        cache.put("news", query, "\n".join(i.title for i in items),
                  data_source="gnews-rss")
    return items
