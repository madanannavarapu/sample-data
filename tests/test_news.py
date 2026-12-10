"""Tests for finance_mcp news fetcher."""

from __future__ import annotations

import pytest
import xml.etree.ElementTree as ET

from finance_mcp.cache import TTLCache
from finance_mcp.news import NewsItem, _parse, fetch_news


_RSS = """<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0"><channel><title>Test</title>
<item><title>HDFC Bank Q3 profit rises</title>
<link>https://example.com/1</link>
<pubDate>Mon, 01 Jan 2025 00:00:00 GMT</pubDate>
<source url="https://example.com">Example</source></item>
<item><title>HDFC Bank falls on weak guidance</title>
<link>https://example.com/2</link>
<pubDate>Tue, 02 Jan 2025 00:00:00 GMT</pubDate></item>
</channel></rss>"""


class _Resp:
    def __init__(self, status=200, text=""):
        self.status_code = status
        self.text = text


class TestParse:
    def test_two_items(self):
        items = _parse(_RSS)
        assert len(items) == 2
        assert items[0].title == "HDFC Bank Q3 profit rises"
        assert items[0].source == "Example"
        assert items[1].link == "https://example.com/2"

    def test_empty_channel(self):
        items = _parse("<rss><channel></channel></rss>")
        assert items == []

    def test_skips_untitled(self):
        items = _parse("<rss><channel><item><link>x</link></item>"
                       "</channel></rss>")
        assert items == []


class TestFetchNews:
    def test_caches_and_returns(self, monkeypatch):
        monkeypatch.setattr("finance_mcp.news.requests.get",
                            lambda *a, **k: _Resp(200, _RSS))
        c = TTLCache()
        items = fetch_news("HDFCBANK", cache=c)
        assert len(items) == 2
        assert items[0].title.startswith("HDFC Bank Q3")

    def test_cache_hit_skips_network(self, monkeypatch):
        c = TTLCache()
        c.put("news", "HDFCBANK", "Cached headline")
        def boom(*a, **k):
            raise AssertionError("network should not be hit")
        monkeypatch.setattr("finance_mcp.news.requests.get", boom)
        items = fetch_news("HDFCBANK", cache=c)
        assert [i.title for i in items] == ["Cached headline"]

    def test_http_error_raises_and_flags_empty(self, monkeypatch):
        monkeypatch.setattr("finance_mcp.news.requests.get",
                            lambda *a, **k: _Resp(500, ""))
        c = TTLCache()
        with pytest.raises(ConnectionError):
            fetch_news("HDFCBANK", cache=c)
        assert c.get("news", "HDFCBANK").empty

    def test_no_items_returns_empty_list(self, monkeypatch):
        monkeypatch.setattr("finance_mcp.news.requests.get",
                            lambda *a, **k: _Resp(
                                200, "<rss><channel></channel></rss>"))
        c = TTLCache()
        assert fetch_news("HDFCBANK", cache=c) == []
        assert c.get("news", "HDFCBANK").empty
