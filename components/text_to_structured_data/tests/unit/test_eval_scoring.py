"""Unit tests for the evals: the scoring rules, on made-up output, and the articles' answers."""

from datetime import date

import pytest

from components.text_to_structured_data.evals.articles import ARTICLES, CASES_DIR, MATCH_ON, Deal
from components.text_to_structured_data.evals.scoring import (
    details_correct,
    name_key,
    no_extra_rows,
    rows_found,
    same,
)

DAY = date(2026, 1, 5)
EXPECTED = [
    {"buyer": "Acme", "target": "Beta Inc.", "price_usd": 5_000_000, "announced_on": DAY},
    {"buyer": "Acme", "target": ("Gamma Labs", "Gamma"), "price_usd": None, "announced_on": DAY},
]


def deal(target: str, buyer="Acme", price_usd=None, announced_on=DAY) -> Deal:
    return Deal(buyer=buyer, target=target, price_usd=price_usd, announced_on=announced_on)


BETA = deal("Beta", price_usd=5_000_000)
GAMMA = deal("Gamma")


def scores(expected, returned) -> tuple:
    return tuple(
        f(expected, returned, "target") for f in (rows_found, no_extra_rows, details_correct)
    )


def test_perfect_output_scores_1_in_any_order():
    assert scores(EXPECTED, [GAMMA, BETA]) == (1, 1, 1)


def test_missing_row_lowers_only_rows_found():
    assert scores(EXPECTED, [BETA]) == (0.5, 1, 1)


def test_extra_row_lowers_only_no_extra_rows():
    assert scores(EXPECTED, [BETA, GAMMA, deal("Delta"), deal("Epsilon")]) == (1, 0.5, 1)


def test_duplicate_row_is_extra():
    assert scores(EXPECTED[:1], [BETA, BETA]) == (1, 0.5, 1)


@pytest.mark.parametrize(
    "wrong",
    [
        {"price_usd": 5_000},
        {"price_usd": None},
        {"price_usd": 5_000_000, "announced_on": date(2026, 1, 6)},
        {"price_usd": 5_000_000, "buyer": "Delta"},
    ],
)
def test_wrong_detail_lowers_only_details_correct(wrong):
    assert scores(EXPECTED[:1], [deal("Beta", **wrong)]) == (1, 1, pytest.approx(2 / 3))


def test_invented_detail_is_wrong():
    assert scores(EXPECTED[1:], [deal("Gamma", price_usd=1)]) == (1, 1, pytest.approx(2 / 3))


def test_wrong_name_is_both_missing_and_extra():
    assert scores(EXPECTED[:1], [deal("Delta", price_usd=5_000_000)]) == (0, 0, None)


def test_nothing_returned():
    assert scores(EXPECTED, []) == (0, 1, None)


def test_article_with_no_rows():
    assert scores([], []) == (None, 1, None)
    assert scores([], [BETA]) == (None, 0, None)


@pytest.mark.parametrize(
    ("a", "b"),
    [
        ("Acme, Inc.", "ACME"),
        ("The Acme Company", "Acme"),
        ("Taro Pharmaceuticals U.S.A., Inc.", "Taro Pharmaceuticals USA"),
        ("Melo’s Rodbusters", "Melo's Rodbusters"),
        ("Eye & Laser", "Eye and Laser"),
        ("Acme LLC doing business as Beta", "Acme"),
        ("Acme (“AC”)", "Acme"),
    ],
)
def test_same_name_written_differently(a, b):
    assert name_key(a) == name_key(b)


def test_different_names_stay_different():
    assert name_key("Riverside Hospital") != name_key("Riverside Hospital of Louisiana")
    assert name_key("Acme Health") != name_key("Acme")


def test_amounts_match_to_the_nearest_dollar():
    assert same(749_662.96, 749_663)
    assert not same(749_662.96, 749_662)


def test_every_article_has_text_and_every_text_an_article():
    names = [article.name for article in ARTICLES]
    assert len(set(names)) == len(names)
    assert {path.stem for path in CASES_DIR.glob("*.md")} == set(names)


@pytest.mark.parametrize("article", ARTICLES, ids=lambda article: article.name)
def test_answers_fit_the_row_model_and_score_1(article):
    first = [
        {field: value[0] if isinstance(value, tuple) else value for field, value in row.items()}
        for row in article.rows
    ]
    returned = [article.row_model(**row) for row in first]
    on = MATCH_ON[article.row_model]
    assert no_extra_rows(article.rows, returned, on) == 1
    if article.rows:
        assert rows_found(article.rows, returned, on) == 1
        assert details_correct(article.rows, returned, on) == 1
    for row in article.rows:  # every accepted name is in the text
        for value in row.values():
            for name in value if isinstance(value, tuple) else (value,):
                assert not isinstance(name, str) or name in article.text
