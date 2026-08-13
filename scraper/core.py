"""Generisk webscraper til at hente og udtrække oplysninger fra hjemmesider."""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

DEFAULT_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (compatible; AiMedicinBot-Scraper/1.0; "
        "+https://github.com/doctorjens/ai_medicin_bot)"
    )
}


class ScraperError(Exception):
    """Fejl under hentning eller parsing af en side."""


@dataclass
class PageInfo:
    """Strukturerede oplysninger udtrukket fra en enkelt side."""

    url: str
    title: str | None = None
    meta_description: str | None = None
    headings: list[str] = field(default_factory=list)
    text: str = ""
    links: list[str] = field(default_factory=list)
    images: list[str] = field(default_factory=list)
    selected: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "url": self.url,
            "title": self.title,
            "meta_description": self.meta_description,
            "headings": self.headings,
            "text": self.text,
            "links": self.links,
            "images": self.images,
            "selected": self.selected,
        }


class WebScraper:
    """Henter en hjemmeside og udtrækker de vigtigste oplysninger fra den.

    Eksempel:
        scraper = WebScraper()
        info = scraper.scrape("https://example.com")
        print(info.title, info.text[:200])
    """

    def __init__(
        self,
        timeout: float = 10.0,
        max_retries: int = 3,
        delay_between_requests: float = 1.0,
        headers: dict | None = None,
    ) -> None:
        self.timeout = timeout
        self.max_retries = max_retries
        self.delay_between_requests = delay_between_requests
        self.session = requests.Session()
        self.session.headers.update(headers or DEFAULT_HEADERS)
        self._last_request_time: float = 0.0

    def fetch(self, url: str) -> str:
        """Henter rå HTML for en URL med simple retries og rate-limiting."""
        self._respect_rate_limit()

        last_exc: Exception | None = None
        for attempt in range(1, self.max_retries + 1):
            try:
                response = self.session.get(url, timeout=self.timeout)
                response.raise_for_status()
                return response.text
            except requests.RequestException as exc:
                last_exc = exc
                if attempt < self.max_retries:
                    time.sleep(2 ** (attempt - 1))
        raise ScraperError(f"Kunne ikke hente {url}: {last_exc}") from last_exc

    def _respect_rate_limit(self) -> None:
        elapsed = time.monotonic() - self._last_request_time
        wait = self.delay_between_requests - elapsed
        if wait > 0:
            time.sleep(wait)
        self._last_request_time = time.monotonic()

    def scrape(self, url: str, selector: str | None = None) -> PageInfo:
        """Henter siden og udtrækker titel, tekst, links, billeder m.m.

        Angiv `selector` (en CSS-selector) for også at udtrække tekst fra
        specifikke elementer, fx "article p" eller ".product-price".
        """
        html = self.fetch(url)
        return self.parse(html, url, selector=selector)

    def parse(self, html: str, url: str, selector: str | None = None) -> PageInfo:
        """Parser allerede hentet HTML uden at lave et nyt netværkskald."""
        soup = BeautifulSoup(html, "lxml")

        title = soup.title.get_text(strip=True) if soup.title else None

        meta_description = None
        meta_tag = soup.find("meta", attrs={"name": "description"})
        if meta_tag and meta_tag.get("content"):
            meta_description = meta_tag["content"].strip()

        headings = [
            h.get_text(strip=True)
            for h in soup.find_all(["h1", "h2", "h3"])
            if h.get_text(strip=True)
        ]

        links = self._extract_links(soup, url)
        images = self._extract_images(soup, url)
        text = self._extract_main_text(soup)

        selected: list[str] = []
        if selector:
            selected = [
                el.get_text(strip=True)
                for el in soup.select(selector)
                if el.get_text(strip=True)
            ]

        return PageInfo(
            url=url,
            title=title,
            meta_description=meta_description,
            headings=headings,
            text=text,
            links=links,
            images=images,
            selected=selected,
        )

    @staticmethod
    def _extract_main_text(soup: BeautifulSoup) -> str:
        for tag in soup(["script", "style", "nav", "footer", "header", "noscript"]):
            tag.decompose()
        paragraphs = [p.get_text(" ", strip=True) for p in soup.find_all("p")]
        paragraphs = [p for p in paragraphs if p]
        return "\n\n".join(paragraphs)

    @staticmethod
    def _extract_links(soup: BeautifulSoup, base_url: str) -> list[str]:
        links = set()
        for a in soup.find_all("a", href=True):
            href = a["href"].strip()
            if not href or href.startswith(("javascript:", "mailto:", "#")):
                continue
            absolute = urljoin(base_url, href)
            if urlparse(absolute).scheme in ("http", "https"):
                links.add(absolute)
        return sorted(links)

    @staticmethod
    def _extract_images(soup: BeautifulSoup, base_url: str) -> list[str]:
        images = set()
        for img in soup.find_all("img", src=True):
            src = img["src"].strip()
            if src:
                images.add(urljoin(base_url, src))
        return sorted(images)
