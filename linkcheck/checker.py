"""Core logic for linkcheck."""

from __future__ import annotations

import re
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable
from urllib.parse import urlparse

import requests

LINK_RE = re.compile(r"\[([^\]]*)\]\(([^)]+)\)")
BARE_URL_RE = re.compile(r"(?:^|\s|<)(https?://[^\s>]+)")

HEADERS = {"User-Agent": "linkcheck/1.0"}


@dataclass
class LinkResult:
    url: str
    status: str  # "ok" | "broken" | "timeout" | "error"
    detail: str
    line: int  # line number in the file, or -1


def extract_links(markdown: str) -> Iterable[tuple[int, str]]:
    """Yield (line_number, url) for every http(s) link in markdown text."""
    for line_no, line in enumerate(markdown.splitlines(), start=1):
        for match in LINK_RE.finditer(line):
            url = match.group(2).strip()
            if _is_http_url(url):
                yield line_no, url
        for match in BARE_URL_RE.finditer(line):
            url = match.group(1).strip().rstrip(".,;:!?")
            if _is_http_url(url):
                yield line_no, url


def _is_http_url(url: str) -> bool:
    if not url:
        return False
    return urlparse(url).scheme.lower() in ("http", "https")


def check_url(url: str, timeout: float) -> LinkResult:
    try:
        with requests.Session() as session:
            response = session.get(
                url, timeout=timeout, allow_redirects=True, headers=HEADERS
            )
        if response.status_code < 400:
            return LinkResult(url, "ok", str(response.status_code), -1)
        return LinkResult(url, "broken", f"HTTP {response.status_code}", -1)
    except requests.Timeout:
        return LinkResult(url, "timeout", "timed out", -1)
    except requests.RequestException as exc:
        return LinkResult(url, "error", str(exc), -1)


def check_file(path: Path, timeout: float, concurrency: int) -> list[LinkResult]:
    text = path.read_text(encoding="utf-8", errors="replace")
    links = list(extract_links(text))

    # Deduplicate while preserving first-seen order
    seen: set[str] = set()
    unique_links: list[tuple[int, str]] = []
    for line_no, url in links:
        if url not in seen:
            seen.add(url)
            unique_links.append((line_no, url))

    results: list[LinkResult] = []
    with ThreadPoolExecutor(max_workers=concurrency) as pool:
        futures = {
            pool.submit(check_url, url, timeout): (line_no, url)
            for line_no, url in unique_links
        }
        for future in as_completed(futures):
            line_no, _ = futures[future]
            result = future.result()
            result.line = line_no
            results.append(result)
    results.sort(key=lambda r: r.line)
    return results
