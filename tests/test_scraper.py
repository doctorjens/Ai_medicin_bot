from scraper.core import WebScraper

SAMPLE_HTML = """
<html>
<head>
    <title>Test-side</title>
    <meta name="description" content="En beskrivelse af siden">
</head>
<body>
    <nav><a href="/nav-link">Nav</a></nav>
    <h1>Hovedoverskrift</h1>
    <article>
        <h2>Underoverskrift</h2>
        <p>Første afsnit med noget tekst.</p>
        <p class="price">99 kr.</p>
        <a href="https://example.com/side2">Læs mere</a>
        <img src="/billeder/foto.jpg">
    </article>
</body>
</html>
"""


def test_parse_extracts_basic_info():
    scraper = WebScraper()
    info = scraper.parse(SAMPLE_HTML, url="https://example.com")

    assert info.title == "Test-side"
    assert info.meta_description == "En beskrivelse af siden"
    assert info.headings == ["Hovedoverskrift", "Underoverskrift"]
    assert "Første afsnit med noget tekst." in info.text
    assert "https://example.com/side2" in info.links
    assert "https://example.com/nav-link" in info.links
    assert "https://example.com/billeder/foto.jpg" in info.images


def test_parse_with_selector():
    scraper = WebScraper()
    info = scraper.parse(SAMPLE_HTML, url="https://example.com", selector=".price")

    assert info.selected == ["99 kr."]
