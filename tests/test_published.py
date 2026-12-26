"""Compare with figures other people have published for the 4.35% fund (read 26 Dec 2026)."""

import pytest

YEAR = "const d = PB.dist(PB.makeDraw(), {h}, 12, {{atLeast: 3000}});"


# MoneySavingExpert (100, 1k, 10k, 25k, 50k), The Base Rate (500, 5k, 20k, 40k), Calks (the rest).
@pytest.mark.parametrize(
    ("holding", "median"),
    [(100, 0), (500, 0), (1_000, 0), (5_000, 150), (10_000, 350), (15_000, 525), (20_000, 725),
     (25_000, 925), (30_000, 1_100), (35_000, 1_300), (40_000, 1_500), (45_000, 1_700), (50_000, 1_900)],
)  # fmt: skip
def test_median_year(js, holding, median):
    assert js(YEAR.format(h=holding) + "return PB.quantile(d, 0.5)") == median


# The Base Rate: chance of winning nothing all year, to 0.1 points.
@pytest.mark.parametrize(
    ("holding", "nothing"), [(500, 75.1), (1_000, 56.5), (5_000, 5.7), (10_000, 0.3)]
)
def test_nothing_all_year(js, holding, nothing):
    assert 100 * js(YEAR.format(h=holding) + "return d.cdf[0]") == pytest.approx(nothing, abs=0.051)


# MoneySavingExpert publishes the chance of winning at least what 4.57% savings would pay after tax.
# The page has no savings comparison, but these check the spread of winnings away from the median.
@pytest.mark.parametrize(
    ("holding", "tax", "allowance", "chance"),
    [(100, 0, 0, 6), (1_000, 0, 0, 35), (5_000, 0, 0, 30), (30_000, 0, 0, 27), (50_000, 0, 0, 24),
     (30_000, 0.2, 1_000, 33), (50_000, 0.2, 1_000, 39), (30_000, 0.4, 500, 61), (50_000, 0.4, 500, 77)],
)  # fmt: skip
def test_chance_of_winning_at_least(js, holding, tax, allowance, chance):
    interest = holding * 0.0457
    amount = interest - tax * max(0, interest - allowance)
    got = js(YEAR.format(h=holding) + f"return PB.chanceAtLeast(d, {amount})")
    assert 100 * got == pytest.approx(chance, abs=1.01)


def test_jackpot_odds_for_a_year(js):
    # Calks, £50,000: 1 in 116,000
    got = js("return PB.chanceOfAny(PB.makeDraw().chance[0], 50000, 12)")
    assert 1 / got == pytest.approx(116_000, rel=0.005)
