from __future__ import annotations

import httpx

from app.crawler import crawl_site


class _MockResponse:
    def __init__(self, text: str, status_code: int = 200):
        self.text = text
        self.status_code = status_code


class _MockClient:
    def __init__(self, mapping: dict[str, _MockResponse]):
        self._mapping = mapping

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False

    def get(self, url: str):
        if url not in self._mapping:
            raise httpx.HTTPError("not found")
        return self._mapping[url]


def test_crawl_site_respects_depth(monkeypatch):
    mapping = {
        "https://example.com": _MockResponse('<a href="/about">About</a>'),
        "https://example.com/about": _MockResponse('<a href="/deep">Deep</a>'),
        "https://example.com/deep": _MockResponse("ok"),
    }

    monkeypatch.setattr("app.crawler.httpx.Client", lambda **kwargs: _MockClient(mapping))
    data = crawl_site("https://example.com", max_depth=1, max_pages=10)

    urls = {page["url"] for page in data["pages"]}
    assert "https://example.com" in urls
    assert "https://example.com/about" in urls
    assert "https://example.com/deep" not in urls
