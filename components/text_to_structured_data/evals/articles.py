"""The eval articles and their known answers.

The text of each article is in ``cases/<name>.md``: the title, the date and the paragraphs that
matter, word for word. Other paragraphs, such as quotes and contact details, are left out. The
answers were written down by reading the articles, never by running the component.

Sources and licences:
- NASA and US Department of Justice news releases are US government works, in the public domain.
- Wikinews articles are by Wikinews contributors. Those from before 25 September 2005 are in the
  public domain; later ones are under CC BY 2.5 (https://creativecommons.org/licenses/by/2.5/).
  Links, images, sources and some paragraphs were removed.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field

CASES_DIR = Path(__file__).with_name("cases")
CHECKED = date(2026, 12, 29)  # when every source was read and its answers written down

PUBLIC_DOMAIN = "Public domain"
CC_BY = "CC BY 2.5"
NASA = "https://www.nasa.gov/news-release/"
DOJ = "https://www.justice.gov/"
WIKINEWS = "https://en.wikinews.org/w/index.php?oldid="  # the exact revision used


class Award(BaseModel):
    recipient: str = Field(description="Organization that received the award, as written.")
    city: str | None = Field(
        None,
        description="City the recipient is in, without the state. Null if the text gives none.",
    )
    amount_usd: float | None = Field(
        None,
        description="This recipient's own award, at its maximum value, in US dollars "
        "(e.g. $1.5 million -> 1500000). Null if the text only gives a total shared by several "
        "recipients.",
    )
    start_date: date | None = Field(
        None,
        description="Calendar date the award period begins, as YYYY-MM-DD. Null if the text "
        "gives no calendar date.",
    )


class Settlement(BaseModel):
    payer: str = Field(description="Company that agreed to pay, as written.")
    amount_usd: float | None = Field(
        None,
        description="What this company pays on its own, in US dollars (e.g. $1.5 million -> "
        "1500000). Null if the text only gives an amount it pays together with others.",
    )


class Deal(BaseModel):
    buyer: str = Field(description="Company that is buying, as written.")
    target: str = Field(description="Company being bought, as written.")
    price_usd: float | None = Field(
        None,
        description="Price in US dollars (e.g. $1.5 billion -> 1500000000). Null if undisclosed.",
    )
    announced_on: date | None = Field(
        None,
        description="Date the deal was made or announced, as YYYY-MM-DD. Work out days such as "
        "'Monday' from the article's date.",
    )


INSTRUCTIONS: dict[type[BaseModel], str] = {
    Award: "One row per recipient of a contract or grant that has been awarded.",
    Settlement: "One row per company that has agreed to pay a settlement. Leave out people.",
    Deal: "One row per company purchase that the article reports as its news. Leave out talks, "
    "dropped bids, and older deals mentioned as background.",
}
MATCH_ON: dict[type[BaseModel], str] = {Award: "recipient", Settlement: "payer", Deal: "target"}

# One expected row: field -> known answer. A tuple lists every name the article uses for it.
Row = dict[str, Any]


@dataclass
class Article:
    name: str  # its text is cases/<name>.md
    row_model: type[BaseModel]
    url: str
    rows: list[Row]
    licence: str = PUBLIC_DOMAIN

    @property
    def text(self) -> str:
        return (CASES_DIR / f"{self.name}.md").read_text()


def award(
    recipient: str | tuple[str, ...],
    city: str | None = None,
    amount_usd: float | None = None,
    start_date: date | None = None,
) -> Row:
    return {
        "recipient": recipient,
        "city": city,
        "amount_usd": amount_usd,
        "start_date": start_date,
    }


def settlement(payer: str | tuple[str, ...], amount_usd: float | None = None) -> Row:
    return {"payer": payer, "amount_usd": amount_usd}


def deal(
    buyer: str | tuple[str, ...],
    target: str | tuple[str, ...],
    price_usd: float | None,
    announced_on: date,
) -> Row:
    return {
        "buyer": buyer,
        "target": target,
        "price_usd": price_usd,
        "announced_on": announced_on,
    }


ARTICLES = [
    Article(
        "award_wallops_range",  # one row; the year comes from the article's date
        Award,
        NASA + "nasa-awards-launch-range-contract-for-wallops-flight-facility/",
        [award("ARES Technical Services Corporation", "McLean", 339_800_000, date(2026, 2, 10))],
    ),
    Article(
        "award_reduced_gravity",  # gives a state but no city, and an end date but no start date
        Award,
        NASA + "nasa-awards-modification-contract-for-reduced-gravity-test-aircraft/",
        [award("Denmar Technical Services", None, 8_400_000)],
    ),
    Article(
        "award_tipping_point",  # many rows, and a total that isn't a row
        Award,
        NASA + "nasa-partners-with-american-companies-on-key-moon-exploration-tech/",
        [
            award("Astrobotic Technology", "Pittsburgh", 34_600_000),
            award("Big Metal Additive", "Denver", 5_400_000),
            award("Blue Origin", "Kent", 34_700_000),
            award("Freedom Photonics", "Santa Barbara", 1_600_000),
            award("Lockheed Martin", "Littleton", 9_100_000),
            award("Redwire", "Jacksonville", 12_900_000),
            award("Protoinnovations", "Pittsburgh", 6_200_000),
            award("Psionic", "Hampton", 3_200_000),
            award("United Launch Alliance", "Centennial", 25_000_000),
            award("Varda Space Industries", "El Segundo", 1_900_000),
            award("Zeno Power Systems", "Washington", 15_000_000),
        ],
    ),
    Article(
        "award_epscor",  # many rows; only some give a city, and two amounts have cents
        Award,
        NASA + "nasa-awards-grants-to-support-research-technology-development/",
        [
            award("Brown University", None, 749_662.96),
            award(("Iowa State University", "Iowa State University, Ames"), "Ames", 661_362),
            award("Nevada System of Higher Education", None, 747_791),
            award("New Mexico State University", None, 749_999.22),
            award("Oklahoma State University", None, 750_000),
            award("South Dakota School of Mines and Technology", None, 750_000),
            award(
                ("University of Alaska", "University of Alaska, Fairbanks"), "Fairbanks", 750_000
            ),
            award("University of Delaware", None, 750_000),
            award(("University of Idaho", "University of Idaho, Moscow"), "Moscow", 749_995),
            award(
                ("University of Kentucky", "University of Kentucky, Lexington"),
                "Lexington",
                750_000,
            ),
            award(
                ("University of North Dakota", "University of North Dakota, Grand Forks"),
                "Grand Forks",
                470_368,
            ),
            award(
                ("University of Vermont", "University of Vermont, Burlington"),
                "Burlington",
                750_000,
            ),
            award("University of Wyoming", None, 749_696),
            award("West Virginia University", None, 748_564),
            award("Wichita State University", None, 750_000),
        ],
    ),
    Article(
        "award_ka_band",  # one start date shared by every row; no cities
        Award,
        NASA + "nasa-announces-ka-band-satellite-relay-awards-for-space-communications/",
        [
            award("Astranis Space Technologies Corp.", None, 264_300_000, date(2026, 11, 4)),
            award("Global Enterprise Solutions Inc.", None, 340_400_000, date(2026, 11, 4)),
            award("Viasat Inc.", None, 460_900_000, date(2026, 11, 4)),
        ],
    ),
    Article(
        "award_human_capital",  # only a shared total, so no amounts
        Award,
        NASA + "nasa-awards-contracts-for-human-capital-support-services/",
        [
            award("IBEX IT Business Experts, LLC", "Norcross", None, date(2023, 3, 1)),
            award("Bryce Solutions, LLC", "Alexandria", None, date(2023, 3, 1)),
            award("Strategy Consulting Team", "Fairfax", None, date(2023, 3, 1)),
        ],
    ),
    Article(
        "award_construction",  # many rows; the amount is stated once, for each of them
        Award,
        NASA + "nasa-awards-multiple-construction-contracts-2/",
        [
            award("Baron-Rand JV LLC", "Newport News", 39_400_000),
            award("Gana-A ‘Yoo Construction Services JV LLC", "Fredericksburg", 39_400_000),
            award("Mark Turner Construction LLC", "Glen Allen", 39_400_000),
            award("MIG GOV LLC", "Virginia Beach", 39_400_000),
            award("New Dominion Construction LLC", "Dumfries", 39_400_000),
            award("QCM Inc.", "Alexandria", 39_400_000),
            award("Quality Contracting Inc.", "Chesapeake", 39_400_000),
            award("R.H. Contracting Inc.", "Atlantic", 39_400_000),
            award("SES Energy Services LLC", "Lorton", 39_400_000),
            award("Succor-Ocean JV LLC", "Chesapeake", 39_400_000),
            award("Tazewell Contracting", "Norfolk", 39_400_000),
            award("Teya Enterprises LLC", "Chesapeake", 39_400_000),
        ],
    ),
    Article(
        "award_none_proposals",  # no rows: a contract still open for proposals
        Award,
        NASA + "nasa-glenn-invites-phase-1-proposals-for-aerospace-power-systems-laboratory/",
        [],
    ),
    Article(
        "settlement_generic_drugs",  # totals and earlier payments that aren't rows
        Settlement,
        DOJ + "usao-edpa/pr/three-generic-pharmaceutical-companies-agree-pay-almost-half-billion-"
        "dollars-resolve",
        [
            settlement(("Taro Pharmaceuticals U.S.A., Inc.", "Taro"), 213_200_000),
            settlement(("Sandoz Inc.", "Sandoz"), 185_000_000),
            settlement(("Apotex Corporation", "Apotex"), 49_000_000),
        ],
    ),
    Article(
        "settlement_asphalt",
        Settlement,
        DOJ + "usao-sdoh/pr/asphalt-companies-agree-pay-30-million-settle-false-claims-act-"
        "allegations",
        [
            settlement("Kokosing Materials, Inc.", 17_500_000),
            settlement("Barrett Paving Materials, Inc.", 12_500_000),
        ],
    ),
    Article(
        "settlement_bridge",  # the amounts are far from the names, in the other order
        Settlement,
        DOJ + "usao-ma/pr/two-companies-agree-pay-124-million-resolve-allegations-fraud-whittier-"
        "bridgei-95",
        [
            settlement(("Walsh Construction Company", "Walsh"), 1_099_000),
            settlement(("Melo’s Rodbusters, Inc.", "Melo’s"), 146_102),
        ],
    ),
    Article(
        "settlement_eye_clinics",  # two payers have only a joint amount
        Settlement,
        DOJ + "usao-mdfl/pr/four-additional-medical-practices-florida-and-louisiana-agree-pay-"
        "more-5m-resolve",
        [
            settlement("Boynton Eye Institute, P.A.", 490_000),
            settlement(
                ("Alexandria Eye and Laser Center LLC", "Louisiana Eye & Laser Center"), 2_500_000
            ),
            settlement("iCare Radiology LLC"),
            settlement("Insight Radiology LLC"),
        ],
    ),
    Article(
        "settlement_fashion",  # a joint amount, and loan amounts that aren't settlements
        Settlement,
        DOJ + "usao-edva/pr/fashion-and-beauty-companies-agree-pay-67m-settle-false-claims-act-"
        "allegations",
        [settlement("Puig USA, Inc."), settlement("Carolina Herrera, Ltd.")],
    ),
    Article(
        "settlement_ppp_loan",  # one row, and a whistleblower's share that isn't one
        Settlement,
        DOJ + "usao-ma/pr/trax-retail-inc-agrees-pay-3-million-resolve-allegations-ppp-loan-fraud",
        [settlement(("Trax Retail, Inc.", "Trax"), 3_000_000)],
    ),
    Article(
        "settlement_none_complaint",  # no rows: a lawsuit was filed, nothing was settled
        Settlement,
        DOJ + "usao-wdla/pr/justice-department-files-false-claims-act-complaint-against-priority-"
        "hospital-group",
        [],
    ),
    Article(
        "deal_disney",  # an older purchase of the same company, as background
        Deal,
        WIKINEWS + "4816778",
        [deal(("The Walt Disney Company", "Disney"), "Pixar", 7_400_000_000, date(2006, 1, 24))],
        CC_BY,
    ),
    Article(
        "deal_microsoft_teleo",  # price undisclosed
        Deal,
        WIKINEWS + "4811283",
        [deal("Microsoft Corp.", "Teleo Inc.", None, date(2005, 8, 30))],
    ),
    Article(
        "deal_oracle",  # price undisclosed, "Friday", and an older deal that has a price
        Deal,
        WIKINEWS + "4823678",
        [deal("Oracle Corporation", ("Innobase OY", "Innobase"), None, date(2005, 10, 7))],
        CC_BY,
    ),
    Article(
        "deal_verizon",  # "Monday", and four older deals and bids
        Deal,
        WIKINEWS + "5024775",
        [deal("Verizon", "Yahoo!", 4_830_000_000, date(2016, 7, 25))],
        CC_BY,
    ),
    Article(
        "deal_none_talks",  # no rows: only talks
        Deal,
        WIKINEWS + "4810930",
        [],
    ),
    Article(
        "deal_none_dropped_bid",  # no rows: the bid was dropped
        Deal,
        WIKINEWS + "4821986",
        [],
        CC_BY,
    ),
]
