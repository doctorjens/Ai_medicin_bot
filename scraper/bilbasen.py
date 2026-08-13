"""Scraper til biludbud på Bilbasen.dk (fx søgning på mærke/model).

Bilbasens markup ændrer sig jævnligt, så i stedet for at stole på faste
CSS-klasser prøver denne scraper først at læse strukturerede data, som
de fleste biludbudssider indlejrer i siden:

1. JSON-LD (``<script type="application/ld+json">``) — standard SEO-data.
2. Indlejret side-JSON, fx et ``__NEXT_DATA__``-script fra Next.js.

Hvis intet af dette findes, gemmes den rå HTML til en fil, så man kan
inspicere siden og evt. tilføje et selector-baseret fallback.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from urllib.parse import quote

from bs4 import BeautifulSoup

from .core import WebScraper

BASE_URL = "https://www.bilbasen.dk"

# Nøgler vi leder efter, når vi gennemsøger indlejret JSON heuristisk.
# Bilbasens interne feltnavne kendes ikke med sikkerhed uden adgang til
# den live side, så flere sandsynlige varianter forsøges.
_TITLE_KEYS = ("heading", "title", "headline", "make", "modelName")
_PRICE_KEYS = ("price", "priceValue", "priceDkk", "amount")
_YEAR_KEYS = ("modelYear", "year", "registrationYear", "regDate")
_KM_KEYS = ("km", "mileage", "kilometers", "odometer")
_URL_KEYS = ("url", "link", "detailUrl", "detailsUrl")
_IMAGE_KEYS = ("image", "imageUrl", "thumbnail")


@dataclass
class Listing:
    """Ét biludbud."""

    title: str | None = None
    price_dkk: int | float | str | None = None
    year: int | str | None = None
    km: int | str | None = None
    url: str | None = None
    image_url: str | None = None

    def to_dict(self) -> dict:
        return {
            "title": self.title,
            "price_dkk": self.price_dkk,
            "year": self.year,
            "km": self.km,
            "url": self.url,
            "image_url": self.image_url,
        }


def slugify(value: str) -> str:
    value = value.strip().lower()
    value = re.sub(r"[^a-z0-9æøå]+", "-", value)
    return value.strip("-")


def build_search_url(make: str, model: str | None = None) -> str:
    """Bygger en søge-URL ud fra mærke og evt. model, fx porsche/cayman.

    Bilbasen understøtter typisk filtrering direkte i URL'en, fx
    ``/brugt/bil/porsche/cayman``. For mere avancerede filtre (pris, km,
    årgang osv.) er det mest robust selv at bygge søgningen i browseren
    og give hele URL'en videre til :func:`scrape_search`.
    """
    parts = [BASE_URL, "brugt", "bil", quote(slugify(make))]
    if model:
        parts.append(quote(slugify(model)))
    return "/".join(parts)


def _find_listing_dicts(obj, found: list[dict]) -> None:
    """Gennemsøger en indlejret JSON-struktur heuristisk for udbuds-lignende dicts."""
    if isinstance(obj, dict):
        keys = set(obj.keys())
        has_price = any(k in keys for k in _PRICE_KEYS)
        has_title = any(k in keys for k in _TITLE_KEYS)
        if has_price and has_title:
            found.append(obj)
        for value in obj.values():
            _find_listing_dicts(value, found)
    elif isinstance(obj, list):
        for item in obj:
            _find_listing_dicts(item, found)


def _first(d: dict, keys: tuple[str, ...]):
    for key in keys:
        if key in d and d[key] not in (None, ""):
            return d[key]
    return None


def _listing_from_dict(d: dict) -> Listing:
    url = _first(d, _URL_KEYS)
    if isinstance(url, str) and url.startswith("/"):
        url = BASE_URL + url
    return Listing(
        title=_first(d, _TITLE_KEYS),
        price_dkk=_first(d, _PRICE_KEYS),
        year=_first(d, _YEAR_KEYS),
        km=_first(d, _KM_KEYS),
        url=url,
        image_url=_first(d, _IMAGE_KEYS),
    )


def _parse_json_ld(soup: BeautifulSoup) -> list[Listing]:
    listings: list[Listing] = []
    for script in soup.find_all("script", attrs={"type": "application/ld+json"}):
        try:
            data = json.loads(script.string or "")
        except (json.JSONDecodeError, TypeError):
            continue
        found: list[dict] = []
        _find_listing_dicts(data, found)
        listings.extend(_listing_from_dict(d) for d in found)
    return listings


def _parse_embedded_json(soup: BeautifulSoup) -> list[Listing]:
    listings: list[Listing] = []
    candidates = soup.find_all("script", id=re.compile(r"__NEXT_DATA__|__NUXT__|state", re.I))
    for script in candidates:
        try:
            data = json.loads(script.string or "")
        except (json.JSONDecodeError, TypeError):
            continue
        found: list[dict] = []
        _find_listing_dicts(data, found)
        listings.extend(_listing_from_dict(d) for d in found)
    return listings


def parse_search_results(html: str, debug_dump_path: str | None = None) -> list[Listing]:
    """Udtrækker biludbud fra HTML'en for en Bilbasen-søgeside.

    Hvis der ikke findes strukturerede data, og ``debug_dump_path`` er
    angivet, gemmes den rå HTML dér, så siden kan inspiceres manuelt.
    """
    soup = BeautifulSoup(html, "lxml")

    listings = _parse_json_ld(soup)
    if not listings:
        listings = _parse_embedded_json(soup)

    if not listings and debug_dump_path:
        with open(debug_dump_path, "w", encoding="utf-8") as f:
            f.write(html)

    # Fjern evt. dubletter (samme URL optræder ofte flere steder i JSON'en).
    seen: set[str] = set()
    unique: list[Listing] = []
    for listing in listings:
        key = listing.url or f"{listing.title}-{listing.price_dkk}"
        if key not in seen:
            seen.add(key)
            unique.append(listing)
    return unique


def scrape_search(
    make: str | None = None,
    model: str | None = None,
    url: str | None = None,
    scraper: WebScraper | None = None,
    debug_dump_path: str | None = None,
) -> list[Listing]:
    """Henter en Bilbasen-søgeside og udtrækker udbuddene på den.

    Angiv enten ``url`` (en færdig søge-URL, fx kopieret fra browseren
    efter at have sat filtre) eller ``make``/``model``.
    """
    if not url:
        if not make:
            raise ValueError("Angiv enten 'url' eller 'make' (og evt. 'model').")
        url = build_search_url(make, model)

    scraper = scraper or WebScraper()
    html = scraper.fetch(url)
    return parse_search_results(html, debug_dump_path=debug_dump_path)
