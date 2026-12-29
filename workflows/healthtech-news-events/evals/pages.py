"""The evaluation dataset: 12 saved news listing pages and the events on each.

The pages are in ``cases/``, one file per ``Page``. They come from the workflow's three sites,
fetched with its own scraper settings and ``clean_markdown``: some on 2026-11-25, the rest on
2026-12-29. Three are MedCity News tag pages, which the workflow doesn't read, because IPOs and
layoffs are rare on the pages it does read.

The pages are copyrighted, so these are cut-down versions, not copies:
- Headlines, dates, links, names and page structure are as published.
- The short paragraph under each headline is rewritten in our own words, with the same facts.
- Some articles, and Healthcare Dive's sign-up forms and menus, are left out. That includes every
  article where it was unclear whether it counts, such as an interview that mentions a past funding
  round, or a deal that was called off.

The events were written down by reading each page on 2026-12-29 against the workflow's own rules
(``EventRow`` in ``models.py`` and ``NewsSource.instructions``), not by running the workflow:
- The company is the one raising money, cutting jobs, being bought or going public.
- An article about several companies has one event per company. A merger has one per party.
- The date is the one shown by the headline. MedCity News shows none, so it is the fetch date.
- Amounts are only those the page states.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from typing import Any


@dataclass(frozen=True)
class Names:
    """The right answer for ``counterparty``: all of ``required``, and nobody who is in neither."""

    required: tuple[str, ...] = ()
    optional: tuple[str, ...] = ()


@dataclass(frozen=True)
class KnownEvent:
    companies: tuple[str, ...]  # the company's name; any of these is right
    event_type: str
    article_url: str
    # Field of ``Event`` -> its right value; None means it must be left empty. Fields the page
    # leaves unclear are not listed, so they aren't scored.
    details: dict[str, Any]


@dataclass(frozen=True)
class Page:
    name: str  # cases/<name>.md
    source: str  # the site: a name in sources.py
    url: str
    fetched: date  # used as "today" in the run
    events: list[KnownEvent] = field(default_factory=list)


def _funding(
    company: str, url: str, day: date, amount: int | None, investors: Names | None = None
) -> KnownEvent:
    details = {"event_date": day, "amount_usd": amount}
    if investors:
        details["counterparty"] = investors
    return KnownEvent((company,), "funding", url, details)


def _acquisition(
    companies: tuple[str, ...], url: str, day: date, amount: int | None, buyer: Names | None
) -> KnownEvent:
    details = {"event_date": day, "amount_usd": amount}
    if buyer:
        details["counterparty"] = buyer
    return KnownEvent(companies, "acquisition", url, details)


def _layoff(companies: tuple[str, ...], url: str, day: date, jobs: int | None) -> KnownEvent:
    return KnownEvent(companies, "layoff", url, {"event_date": day, "employees_affected": jobs})


def _ipo(companies: tuple[str, ...], url: str, **details: Any) -> KnownEvent:
    return KnownEvent(companies, "ipo", url, {"event_date": DEC, **details})


NOV, DEC = date(2026, 11, 25), date(2026, 12, 29)
DIVE = "https://www.healthcaredive.com"
FIERCE = "https://www.fiercehealthcare.com"
MEDCITY = "https://medcitynews.com"

_RUSH = f"{DIVE}/news/rush-endeavor-to-merge-illinois-hospital-powerhouse/833089/"
_TRACKER = f"{FIERCE}/health-tech/fierce-healthcare-fundraising-tracker-26"
_AUGUST = f"{MEDCITY}/2026/08/healthcare-moves-exec-layoffs/"
_JULY = f"{MEDCITY}/2026/07/healthcare-moves-layoffs-2/"
_JUNE = f"{MEDCITY}/2026/06/healthcare-moves-layoffs-retirement/"

PAGES = [
    Page(
        name="healthcaredive_finance_nov",
        source="healthcaredive",
        url=f"{DIVE}/topic/finance/",
        fetched=NOV,
        events=[
            _acquisition(
                ("Surgery Partners",),
                f"{DIVE}/news/healthspan-partners-ups-surgery-partners-offer-to-6b-after-rival-bid/874313/",
                date(2026, 11, 10),
                6_000_000_000,
                Names(("HealthSpan Partners",), ("Bon Secours",)),
            ),
            _layoff(
                ("Centene",),
                f"{DIVE}/news/centene-progresses-profit-recovery-cuts-workforce-by-6k/872816/",
                date(2026, 10, 27),
                6_000,
            ),
            # A merger, so either party could be called the acquirer: not scored.
            _acquisition(
                ("Rush", "Rush University System for Health"),
                _RUSH,
                date(2026, 10, 15),
                None,
                None,
            ),
            _acquisition(("Endeavor", "Endeavor Health"), _RUSH, date(2026, 10, 15), None, None),
        ],
    ),
    # No events. Large sums that are not funding rounds: AI spending, AWS credits.
    Page(
        name="healthcaredive_health_it_nov",
        source="healthcaredive",
        url=f"{DIVE}/topic/health-it/",
        fetched=NOV,
    ),
    Page(
        name="healthcaredive_health_it_dec",
        source="healthcaredive",
        url=f"{DIVE}/topic/health-it/",
        fetched=DEC,
        events=[
            _acquisition(
                ("Counsel Health", "Counsel"),
                f"{DIVE}/news/oura-closes-acquisition-of-counsel-health/877244/",
                date(2026, 12, 14),
                625_000_000,
                Names(("Oura",)),
            ),
            _acquisition(
                ("Elektra", "Elektra Health"),
                f"{DIVE}/news/period-pregnancy-tracker-flo-health-pushes-into-telehealth-with-elektra-ac/876295/",
                date(2026, 12, 3),
                None,
                Names(("Flo Health",)),
            ),
        ],
    ),
    Page(
        name="healthcaredive_telehealth_dec",
        source="healthcaredive",
        url=f"{DIVE}/topic/telehealth/",
        fetched=DEC,
        events=[
            _funding(
                "Cadence",
                f"{DIVE}/news/Cadence-captures-100M-to-expand-RPM-platform-AI-agents/885862/",
                date(2026, 6, 24),
                100_000_000,
            ),
        ],
    ),
    Page(
        name="fierce_finance_nov",
        source="fierce",
        url=f"{FIERCE}/finance",
        fetched=NOV,
        events=[
            _layoff(
                ("RWJBarnabas Health", "RWJBarnabas"),
                f"{FIERCE}/finance/fierce-healthcare-layoff-tracker-2026-job-cuts-eliminations-health-systems-hospitals",
                date(2026, 11, 23),
                106,
            ),
        ],
    ),
    Page(
        name="fierce_health_tech_dec",
        source="fierce",
        url=f"{FIERCE}/health-tech",
        fetched=DEC,
        events=[
            _funding("Ellipsis Health", _TRACKER, date(2026, 12, 28), None),
            _funding("Alloy Health", _TRACKER, date(2026, 12, 28), None),
            _funding("Opmed", _TRACKER, date(2026, 12, 28), None),
        ],
    ),
    # No events: policy news, a partnership, a sponsored post and outlook pieces.
    Page(name="fierce_payers_dec", source="fierce", url=f"{FIERCE}/payers", fetched=DEC),
    Page(
        name="medcity_health_tech_nov",
        source="medcity",
        url=f"{MEDCITY}/category/health-tech/",
        fetched=NOV,
        events=[
            _funding(
                "Hone Health",
                f"{MEDCITY}/2026/11/hone-health-secures-228m-for-longevity-platform/",
                NOV,
                228_000_000,
                Names(("General Catalyst",)),
            ),
        ],
    ),
    Page(
        name="medcity_health_tech_dec",
        source="medcity",
        url=f"{MEDCITY}/category/health-tech/",
        fetched=DEC,
        events=[
            _funding(
                "Arul Health",
                f"{MEDCITY}/2026/12/startup-raises-2m-to-help-patients-navigate-healthcare-with-ai/",
                DEC,
                2_000_000,
                Names(
                    ("Redesign Health",),
                    (
                        "Techstars",
                        "Northwestern Medicine",
                        "American Cancer Society",
                        "angel investors",
                    ),
                ),
            ),
            _funding(
                "Bean",
                f"{MEDCITY}/2026/12/bean-secures-15m-to-scale-childhood-obesity-care/",
                DEC,
                15_000_000,
                Names(("Headline",), ("SpringTide Ventures", "Mother Ventures")),
            ),
            _funding(
                "Smirk Health",
                f"{MEDCITY}/2026/12/smirk-health-raises-12m-to-put-individuals-at-the-center-of-health-benefits/",
                DEC,
                12_000_000,
                Names(  # the page names no lead, so any of them will do
                    (),
                    (
                        "Stand Together Ventures Lab",
                        "City Light Capital",
                        "Stellar Fund",
                        "Plug and Play",
                        "Brainstorm Ventures",
                    ),
                ),
            ),
        ],
    ),
    Page(
        name="medcity_ipo",
        source="medcity",
        url=f"{MEDCITY}/tag/ipo/",
        fetched=DEC,
        events=[
            _ipo(("Oura",), f"{MEDCITY}/2026/05/oura-ipo-healthcare-ring-device/", amount_usd=None),
            _ipo(
                ("Omada Health", "Omada"), f"{MEDCITY}/2025/05/omada-ipo-public/", amount_usd=None
            ),
            # The page calls its $100 million a likely placeholder, so the amount isn't scored.
            _ipo(
                ("Ensemble Health Partners", "Ensemble"),
                f"{MEDCITY}/2021/09/with-5-patents-under-its-belt-rcm-tech-company-ensemble-health-partners-files-for-ipo/",
            ),
            _ipo(
                ("Cue", "Cue Health"),
                f"{MEDCITY}/2021/09/portable-diagnostics-company-cue-raises-200m-in-ipo/",
                amount_usd=200_000_000,
            ),
            _ipo(
                ("Everside Health Group", "Everside Health"),
                f"{MEDCITY}/2021/07/denver-based-direct-primary-care-startup-files-to-go-public/",
                amount_usd=None,
            ),
        ],
    ),
    Page(
        name="medcity_acquisition",
        source="medcity",
        url=f"{MEDCITY}/tag/acquisition/",
        fetched=DEC,
        events=[
            _acquisition(
                ("TruBridge",),
                f"{MEDCITY}/2026/07/iks-health-acquisition-trubridge-technology/",
                DEC,
                557_000_000,
                Names(("IKS Health",)),
            ),
            _acquisition(  # "nearly $1 billion"
                ("Williamson Health",),
                f"{MEDCITY}/2026/07/ascension-tennessee-health-system-merger/",
                DEC,
                1_000_000_000,
                Names(("Ascension",)),
            ),
            _acquisition(
                ("ARAI",),
                f"{MEDCITY}/2026/05/iks-healthcare-ai-acquisition/",
                DEC,
                None,
                Names(("IKS Health",)),
            ),
            _acquisition(
                ("Masimo",),
                f"{MEDCITY}/2026/02/danaher-masimo-medical-diagnostics/",
                DEC,
                10_000_000_000,
                Names(("Danaher",)),
            ),
            _acquisition(
                ("Emcara Health", "Emcara"),
                f"{MEDCITY}/2025/06/lucet-to-acquire-home-care-company-emcara-health/",
                DEC,
                None,
                Names(("Lucet",)),
            ),
            _acquisition(
                ("Accolade",),
                f"{MEDCITY}/2025/01/accolade-transcarent-acquisition/",
                DEC,
                621_000_000,
                Names(("Transcarent",)),
            ),
            _acquisition(
                ("Dreem Health",),
                f"{MEDCITY}/2024/12/sleep-telehealth-belgium/",
                DEC,
                None,
                Names(("Sunrise",)),
            ),
            _acquisition(
                ("LOOM",),
                f"{MEDCITY}/2024/10/acquisition-sexual-reproductive-health-education/",
                DEC,
                None,
                Names(("Perelel",)),
            ),
            _acquisition(
                ("Alfie Health",),
                f"{MEDCITY}/2024/06/obesity-knownwell-acquisition-healthcare/",
                DEC,
                None,
                Names(("Knownwell",)),
            ),
            _acquisition(
                ("Eden Health",),
                f"{MEDCITY}/2024/05/centivo-acquisition-primary-care/",
                DEC,
                None,
                Names(("Centivo",)),
            ),
        ],
    ),
    # Monthly roundups that name three organizations with layoffs each, next to new executives.
    Page(
        name="medcity_layoffs",
        source="medcity",
        url=f"{MEDCITY}/tag/layoffs/",
        fetched=DEC,
        events=[
            _layoff((company,), url, DEC, None)
            for url, companies in (
                (_AUGUST, ("MaineHealth", "Cellares", "Sharp HealthCare")),
                (_JULY, ("Novartis", "Adventist Health", "Wellstar Health System")),
                (_JUNE, ("ADC Therapeutics", "Equip", "UPMC")),
            )
            for company in companies
        ],
    ),
]
