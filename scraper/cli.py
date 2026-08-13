"""Kommandolinje-værktøj til at scrape hjemmesider.

Eksempler:
    python -m scraper.cli https://example.com
    python -m scraper.cli https://example.com --selector "article p" --output resultat.json
"""

from __future__ import annotations

import argparse
import json
import sys

from .core import ScraperError, WebScraper


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Hent oplysninger fra en eller flere hjemmesider.")
    parser.add_argument("urls", nargs="+", help="En eller flere URL'er der skal scrapes")
    parser.add_argument(
        "--selector",
        help="CSS-selector for at udtrække specifikke elementer, fx '.price' eller 'article p'",
    )
    parser.add_argument("--output", help="Fil hvor resultatet gemmes som JSON (ellers udskrives det)")
    parser.add_argument("--timeout", type=float, default=10.0, help="Timeout pr. forespørgsel i sekunder")
    parser.add_argument(
        "--delay",
        type=float,
        default=1.0,
        help="Minimum ventetid mellem forespørgsler i sekunder (høflig scraping)",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    scraper = WebScraper(timeout=args.timeout, delay_between_requests=args.delay)

    results = []
    exit_code = 0
    for url in args.urls:
        try:
            info = scraper.scrape(url, selector=args.selector)
            results.append(info.to_dict())
        except ScraperError as exc:
            print(f"Fejl ved {url}: {exc}", file=sys.stderr)
            exit_code = 1

    output_json = json.dumps(results, ensure_ascii=False, indent=2)
    if args.output:
        with open(args.output, "w", encoding="utf-8") as f:
            f.write(output_json)
        print(f"Gemte {len(results)} resultat(er) i {args.output}")
    else:
        print(output_json)

    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
