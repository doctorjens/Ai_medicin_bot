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

## Bemærk

- Scraperen sender en tydelig User-Agent og venter som standard 1 sekund mellem forespørgsler for at være høflig mod servere.
- Respekter altid `robots.txt` og den enkelte hjemmesides betingelser for brug, før du scraper den.

## Tests

```bash
pip install pytest
pytest tests/
```
