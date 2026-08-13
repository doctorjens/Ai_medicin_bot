"""CLI til at søge biludbud på Bilbasen.

Eksempler:
    python -m scraper.bilbasen_cli --make porsche --model cayman
    python -m scraper.bilbasen_cli --url "https://www.bilbasen.dk/brugt/bil/porsche/cayman?priceTo=500000"
"""

from __future__ import annotations

import argparse
import json
import sys

from .bilbasen import scrape_search
from .core import ScraperError


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Søg biludbud på Bilbasen.dk")
    parser.add_argument("--make", help="Bilmærke, fx porsche")
    parser.add_argument("--model", help="Model, fx cayman")
    parser.add_argument("--url", help="Færdig søge-URL (tilsidesætter --make/--model)")
    parser.add_argument("--output", help="Fil hvor resultatet gemmes som JSON")
    parser.add_argument(
        "--debug-dump",
        help="Hvis ingen udbud findes, gemmes den rå HTML her til fejlsøgning",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    if not args.url and not args.make:
        print("Angiv enten --url eller --make", file=sys.stderr)
        return 2

    try:
        listings = scrape_search(
            make=args.make,
            model=args.model,
            url=args.url,
            debug_dump_path=args.debug_dump,
        )
    except ScraperError as exc:
        print(f"Fejl: {exc}", file=sys.stderr)
        return 1

    if not listings:
        print(
            "Fandt ingen udbud via strukturerede data. "
            + (f"Rå HTML gemt i {args.debug_dump}." if args.debug_dump else "Prøv med --debug-dump for at gemme siden til inspektion."),
            file=sys.stderr,
        )

    output_json = json.dumps([l.to_dict() for l in listings], ensure_ascii=False, indent=2)
    if args.output:
        with open(args.output, "w", encoding="utf-8") as f:
            f.write(output_json)
        print(f"Gemte {len(listings)} udbud i {args.output}")
    else:
        print(output_json)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
