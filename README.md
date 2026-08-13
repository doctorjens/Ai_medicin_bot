# Web Scraper

En generisk Python-scraper der henter en hjemmeside og udtrækker oplysninger som titel, meta-beskrivelse, overskrifter, brødtekst, links og billeder. Kan også udtrække specifikke elementer via en CSS-selector.

## Installation

```bash
pip install -r requirements.txt
```

## Brug som kommandolinje-værktøj

```bash
python -m scraper.cli https://example.com
python -m scraper.cli https://example.com --selector "article p" --output resultat.json
```

## Brug som bibliotek

```python
from scraper import WebScraper

scraper = WebScraper()
info = scraper.scrape("https://example.com", selector=".price")

print(info.title)
print(info.meta_description)
print(info.headings)
print(info.text)
print(info.links)
print(info.selected)  # matches for CSS-selectoren, hvis angivet
```

## Bilbasen-søgning

Et specialiseret modul til at søge biludbud på Bilbasen.dk. I stedet for
at stole på faste CSS-klasser (som ændrer sig jævnligt) læser det
strukturerede data, som siden indlejrer (JSON-LD og/eller side-JSON som
`__NEXT_DATA__`).

```bash
python -m scraper.bilbasen_cli --make porsche --model cayman
python -m scraper.bilbasen_cli --url "https://www.bilbasen.dk/brugt/bil/porsche/cayman?priceTo=500000" --output cayman.json
```

Som bibliotek:

```python
from scraper.bilbasen import scrape_search

listings = scrape_search(make="porsche", model="cayman")
for l in listings:
    print(l.title, l.price_dkk, l.year, l.km, l.url)
```

**Vigtigt:** Modulet er bygget uden adgang til den live side og er derfor
ikke testet mod det faktiske output fra Bilbasen — kun mod syntetiske
eksempler på JSON-LD/`__NEXT_DATA__`-strukturer. Kør CLI'en med
`--debug-dump raw.html`, hvis den ikke finder nogen udbud; så gemmes
sidens HTML, som kan bruges til at justere feltnavnene i
`scraper/bilbasen.py` (`_TITLE_KEYS`, `_PRICE_KEYS` osv.) eller til at
tilføje et selector-baseret fallback.

## Bemærk

- Scraperen sender en tydelig User-Agent og venter som standard 1 sekund mellem forespørgsler for at være høflig mod servere.
- Respekter altid `robots.txt` og den enkelte hjemmesides betingelser for brug, før du scraper den.

## Tests

```bash
pip install pytest
pytest tests/
```
