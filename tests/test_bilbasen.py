import json

from scraper.bilbasen import build_search_url, parse_search_results, slugify

JSON_LD_HTML = """
<html><head>
<script type="application/ld+json">
{json_ld}
</script>
</head><body></body></html>
"""

NEXT_DATA_HTML = """
<html><body>
<script id="__NEXT_DATA__" type="application/json">
{next_data}
</script>
</body></html>
"""


def test_slugify():
    assert slugify("Porsche") == "porsche"
    assert slugify("718 Cayman S") == "718-cayman-s"


def test_build_search_url():
    assert build_search_url("porsche", "cayman") == "https://www.bilbasen.dk/brugt/bil/porsche/cayman"
    assert build_search_url("Porsche") == "https://www.bilbasen.dk/brugt/bil/porsche"


def test_parse_json_ld_listings():
    json_ld = json.dumps(
        {
            "@context": "https://schema.org",
            "@type": "ItemList",
            "itemListElement": [
                {
                    "title": "Porsche Cayman S",
                    "price": 449000,
                    "modelYear": 2015,
                    "km": 68000,
                    "url": "/bil/porsche/cayman/123456",
                    "image": "https://img.bilbasen.dk/123456.jpg",
                }
            ],
        }
    )
    html = JSON_LD_HTML.format(json_ld=json_ld)
    listings = parse_search_results(html)

    assert len(listings) == 1
    listing = listings[0]
    assert listing.title == "Porsche Cayman S"
    assert listing.price_dkk == 449000
    assert listing.year == 2015
    assert listing.km == 68000
    assert listing.url == "https://www.bilbasen.dk/bil/porsche/cayman/123456"


def test_parse_embedded_next_data_listings():
    next_data = json.dumps(
        {
            "props": {
                "pageProps": {
                    "searchResult": {
                        "listings": [
                            {
                                "heading": "Porsche 718 Cayman",
                                "priceValue": 599000,
                                "registrationYear": 2018,
                                "mileage": 32000,
                                "detailUrl": "/bil/porsche/718-cayman/654321",
                            }
                        ]
                    }
                }
            }
        }
    )
    html = NEXT_DATA_HTML.format(next_data=next_data)
    listings = parse_search_results(html)

    assert len(listings) == 1
    listing = listings[0]
    assert listing.title == "Porsche 718 Cayman"
    assert listing.price_dkk == 599000
    assert listing.year == 2018
    assert listing.km == 32000


def test_parse_no_structured_data_returns_empty():
    html = "<html><body><p>Ingen JSON her</p></body></html>"
    assert parse_search_results(html) == []
