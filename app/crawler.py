from __future__ import annotations

from collections import deque
from urllib.parse import urldefrag, urljoin, urlparse

import httpx
from bs4 import BeautifulSoup


def crawl_site(
    start_url: str,
    max_depth: int = 2,
    max_pages: int = 25,
    paths_to_skip: list[str] | None = None,
) -> dict[str, list[dict[str, str | int]]]:
    skip = [p.strip() for p in (paths_to_skip or []) if p.strip()]
    base_host = urlparse(start_url).netloc

    visited: set[str] = set()
    pages: list[dict[str, str | int]] = []
    links: list[dict[str, str]] = []
    queue: deque[tuple[str, int]] = deque([(start_url, 0)])

    with httpx.Client(timeout=10.0, follow_redirects=True) as client:
        while queue and len(pages) < max_pages:
            url, depth = queue.popleft()
            clean_url, _ = urldefrag(url)
            if clean_url in visited or depth > max_depth:
                continue
            if any(path in clean_url for path in skip):
                continue
            visited.add(clean_url)

            try:
                response = client.get(clean_url)
            except httpx.HTTPError:
                pages.append({"url": clean_url, "status_code": 0, "depth": depth})
                continue

            pages.append({"url": clean_url, "status_code": response.status_code, "depth": depth})
            if response.status_code >= 400:
                continue

            soup = BeautifulSoup(response.text, "html.parser")
            for anchor in soup.find_all("a", href=True):
                href = anchor.get("href")
                if not href:
                    continue
                target = urljoin(clean_url, href)
                target, _ = urldefrag(target)
                parsed_target = urlparse(target)
                if not parsed_target.scheme.startswith("http"):
                    continue
                links.append({"source": clean_url, "target": target})
                if parsed_target.netloc == base_host and depth < max_depth:
                    queue.append((target, depth + 1))

    return {"pages": pages, "links": links}
