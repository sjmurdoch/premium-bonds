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


# MoneySavingExpert: chance of beating 3.5% inflation, headed "this or more".
@pytest.mark.parametrize(
    ("holding", "target", "chance"),
    [(100, 3.5, 6), (1_000, 35, 35), (5_000, 175, 50), (50_000, 1_750, 63)],
)
def test_chance_of_matching_inflation(js, holding, target, chance):
    got = js(YEAR.format(h=holding) + f"return PB.chanceAtLeast(d, {target})")
    assert 100 * got == pytest.approx(chance, abs=0.51)


def test_inflation_row_that_differs(js):
    """The £10,000 row says 47%, which fits "more than £350" and not "£350 or more"."""
    or_more, more = js(
        YEAR.format(h=10_000) + "return [PB.chanceAtLeast(d, 350), PB.chanceAtLeast(d, 375)]"
    )
    assert 100 * or_more == pytest.approx(52.6, abs=0.1)
    assert 100 * more == pytest.approx(47, abs=0.51)


# MoneySavingExpert's calculator, £10,000 for a year: chance of winning at least each amount.
# Below 3% it prints "1 in N", so those rows are kept as N.
MSE_PERCENT = {
    25: 99.7, 50: 99.2, 75: 98.1, 100: 96.9, 150: 92.2, 200: 84.9, 250: 75.2, 300: 64.1,
    350: 52.6, 400: 41.8, 450: 32.4, 500: 24.8, 750: 7.4, 1_000: 3.2,
}  # fmt: skip
MSE_ONE_IN = {1_500: 133, 2_500: 320, 5_000: 324, 1_000_000: 578_682}
# These four rows only match if the £1 million prizes are left out, so this page differs from them.
MSE_WITHOUT_JACKPOT = {10_000: 704, 25_000: 1_713, 50_000: 3_991, 100_000: 11_930}


def at_least(js, amounts, setup=""):
    return js(
        f"const draw = PB.makeDraw(); {setup}"
        "const d = PB.dist(draw, 10000, 12, {atLeast: 1.1e6});"
        f"return {list(amounts)}.map((x) => PB.chanceAtLeast(d, x))"
    )


def test_mse_calculator_table(js):
    assert [100 * p for p in at_least(js, MSE_PERCENT)] == pytest.approx(
        list(MSE_PERCENT.values()), abs=0.051
    )
    for p, one_in in zip(at_least(js, MSE_ONE_IN), MSE_ONE_IN.values(), strict=True):
        assert 1 / p == pytest.approx(one_in, abs=1)


def test_mse_calculator_rows_that_leave_out_the_jackpot(js):
    published = MSE_WITHOUT_JACKPOT.values()
    without = at_least(js, MSE_WITHOUT_JACKPOT, "draw.chance[0] = 0;")
    for p, one_in in zip(without, published, strict=True):
        assert 1 / p == pytest.approx(one_in, abs=1.5)
    for p, one_in in zip(at_least(js, MSE_WITHOUT_JACKPOT), published, strict=True):
        assert 0.979 * one_in < 1 / p < one_in


def test_jackpot_odds_for_a_year(js):
    # Calks, £50,000: 1 in 116,000
    got = js("return PB.chanceOfAny(PB.makeDraw().chance[0], 50000, 12)")
    assert 1 / got == pytest.approx(116_000, rel=0.005)
