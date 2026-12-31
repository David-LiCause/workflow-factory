"""Real websites at 3 levels of bot protection. Run: pytest -m integration

Each page is fetched once with the default backends, so Bright Data is paid for only when the
local browser fails: normally the 5 hard pages, about $0.0075 a run. AGENTS.md says why each
site is at its level and how its text was checked.
"""

from typing import Any

import pytest

from components.web_scraper import WebScraperInput, web_scraper

pytestmark = pytest.mark.integration

# (level, url, text from the page's main content, extra input settings). Checked 2026-12-29,
# except the Harvard Book Store and MIT Museum pages, checked 2026-12-30.
PAGES: list[tuple[str, str, str, dict[str, Any]]] = [
    (
        "easy",
        "https://www.rfc-editor.org/rfc/rfc2606.html",
        "domain names are reserved for use in private testing",
        {},
    ),
    (
        "easy",
        "https://peps.python.org/pep-0020/",
        "Beautiful is better than ugly",
        {},
    ),
    (
        "easy",
        "https://www.nist.gov/about-nist",
        "founded in 1901 and is now part of the U.S. Department of Commerce",
        {},
    ),
    (
        "medium",
        "https://quotes.toscrape.com/js/",
        "It cannot be changed without changing our thinking",
        {"required_selector": ".quote"},
    ),
    (
        "medium",
        "https://www.medrxiv.org/content/10.1101/2020.02.06.20020974v1",
        "1,099 patients with laboratory-confirmed 2019-nCoV ARD",
        {},
    ),
    (
        "medium",
        "https://eur-lex.europa.eu/eli/reg/2016/679/oj/eng",
        "This Regulation lays down rules relating to the protection of natural persons",
        {"required_selector": "#document1"},  # wait for the browser check to finish
    ),
    (
        "hard",
        "https://www.scrapingcourse.com/cloudflare-challenge",
        "You bypassed the Cloudflare challenge",
        {"min_chars": 0},  # the page is very short
    ),
    (
        "hard",
        "https://www.consilium.europa.eu/en/european-council/",
        "political direction and priorities",
        {},
    ),
    (
        "hard",
        "https://www.legifrance.gouv.fr/contenu/menu/droit-national-en-vigueur/constitution/"
        "declaration-des-droits-de-l-homme-et-du-citoyen-de-1789",
        "naissent et demeurent libres et égaux en droits",
        {},
    ),
    (
        "hard",
        "https://www.harvard.com/events/2026/12",  # Harvard Book Store
        "Kevin Hartnett at the Harvard Science Center",
        {},
    ),
    (
        "hard",
        "https://mitmuseum.mit.edu/programs/mit-museum-after-dark",
        "monthly adults-only, after-hours event",
        {},
    ),
]

# Pages whose text is matched whatever its case.
IGNORE_CASE = {"www.harvard.com", "mitmuseum.mit.edu"}


@pytest.mark.parametrize(
    ("level", "url", "text", "settings"),
    PAGES,
    ids=[f"{p[0]}-{p[1].split(chr(47))[2]}" for p in PAGES],
)
def test_returns_main_text(level, url, text, settings, require_env, record_property):
    require_env("BRIGHTDATA_API_KEY", "BRIGHTDATA_ZONE")
    # Markdown only: asking for HTML too would double the Bright Data cost.
    result = web_scraper(WebScraperInput(url=url, formats=["markdown"], **settings))
    record_property(f"cost_usd, {level}", result.metrics.cost_usd)
    out = result.output
    assert out.ok, out.failures
    page = " ".join(out.markdown.split())  # ignore line breaks
    if url.split("/")[2] in IGNORE_CASE:
        text, page = text.casefold(), page.casefold()
    assert text in page
