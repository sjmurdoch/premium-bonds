"""Check model.js against NS&I's tables and an independent method."""

import numpy as np
import pytest

VALUES = [1_000_000, 100_000, 50_000, 25_000, 10_000, 5_000, 1_000, 500, 100, 50, 25]

# Typed in from NS&I: the monthly prize allocation page and press release PR260818.
DRAWS = {
    "Aug 2026 (3.80%, 22,000 to 1)": (
        433_663_575, 6_224_837,
        [2, 83, 165, 331, 827, 1654, 17347, 52041, 1931214, 1931214, 2289959],
    ),
    "Sep 2026 estimate": (
        497_326_725, 6_533_031,
        [2, 95, 192, 382, 954, 1909, 19892, 59676, 2366135, 2366135, 1717659],
    ),
    "Dec 2026": (
        503_453_350, 6_613_509,
        [2, 97, 193, 386, 968, 1933, 20138, 60414, 2395289, 2395289, 1738800],
    ),
    "Jan 2027 estimate": (
        502_254_675, 6_597_766,
        [2, 96, 194, 385, 966, 1928, 20090, 60270, 2389588, 2389588, 1734659],
    ),
}  # fmt: skip
DEC = DRAWS["Dec 2026"]
ELIGIBLE = DEC[1] * 21_000


@pytest.mark.parametrize("name", DRAWS)
def test_published_table_adds_up(name):
    fund, prizes, counts = DRAWS[name]
    assert sum(counts) == prizes
    assert sum(n * v for n, v in zip(counts, VALUES, strict=True)) == fund


@pytest.mark.parametrize("name", DRAWS)
def test_allocation_rule_reproduces_nsandi_counts(js, name):
    fund, prizes, counts = DRAWS[name]
    assert js(f"return PB.allocate({fund}, {prizes})") == counts


def test_default_draw_is_december(js):
    assert js("return PB.makeDraw().counts") == DEC[2]


def test_mean_is_the_prize_fund_rate(js):
    assert js("return PB.meanRate(PB.makeDraw())") == pytest.approx(0.0435, abs=1e-6)


def test_mean_rate_does_not_depend_on_balance(js):
    """Sum the whole distribution, jackpots included, at very different balances."""
    for bonds in (100, 5_000, 50_000):
        mean = js(
            f"const d = PB.dist(PB.makeDraw(), {bonds}, 12, {{atLeast: 3.5e6}});"
            "return d.pmf.reduce((s, p, k) => s + p * k * 25, 0)"
        )
        assert mean / bonds == pytest.approx(0.0435, abs=2e-6)


def exact_cdf(bonds, draws, size=2**18):
    """Another method: each bond wins at most one prize a draw (binomial), inverted by FFT."""
    one = np.zeros(size)
    for n, v in zip(DEC[2], VALUES, strict=True):
        one[v // 25] = n / ELIGIBLE
    one[0] = 1 - DEC[1] / ELIGIBLE
    return np.cumsum(np.fft.irfft(np.fft.rfft(one) ** (bonds * draws), size))


@pytest.mark.parametrize(
    ("bonds", "draws"),
    [(25, 12), (100, 12), (1_000, 1), (1_000, 12), (10_000, 60), (50_000, 12), (50_000, 240),
     (100_000, 12), (300_000, 240)],
)
def test_distribution_matches_exact_binomial(js, bonds, draws):
    got = np.array(js(f"return PB.dist(PB.makeDraw(), {bonds}, {draws}).cdf"))
    want = exact_cdf(bonds, draws)[: len(got)]
    assert np.abs(got - want).max() < 5e-5  # 0.005 percentage points


@pytest.mark.parametrize("bonds", [1_000, 10_000, 50_000])
def test_distribution_matches_simulation(js, bonds):
    rng = np.random.default_rng(2026)
    people = 200_000
    wins = np.zeros(people)
    chances = [*(n / ELIGIBLE for n in DEC[2]), 1 - DEC[1] / ELIGIBLE]
    for _ in range(12):
        prizes = rng.multinomial(bonds, chances, size=people)
        wins += prizes[:, :-1] @ np.array(VALUES)
    cdf = js(f"return PB.dist(PB.makeDraw(), {bonds}, 12).cdf")
    for k in range(0, len(cdf), max(1, len(cdf) // 60)):
        error = (cdf[k] * (1 - cdf[k]) / people) ** 0.5
        assert abs((wins <= k * 25).mean() - cdf[k]) < 4.5 * error + 1e-5


def test_only_bonds_times_draws_matters(js):
    a = js("return PB.dist(PB.makeDraw(), 10000, 60).cdf")
    b = js("return PB.dist(PB.makeDraw(), 50000, 12).cdf")
    assert a == pytest.approx(b, abs=1e-12)


def test_median_never_beats_the_fund_rate(js):
    rates = js(
        "const d = PB.makeDraw(); const out = [];"
        "for (let h = 250; h <= 50000; h += 250) out.push(PB.quantile(PB.dist(d, h, 12), 0.5) / h);"
        "return out"
    )
    assert max(rates) < 0.0435


def test_impossible_fund_is_refused(js):
    assert js("return PB.makeDraw({top: 0, mid: 0})") is None
    assert js("return PB.makeDraw({top: 0.5, mid: 0.4})") is None


@pytest.mark.parametrize("top,mid,rate,odds", [(0, 0.1, 0.0435, 21000), (0.3, 0.2, 0.05, 20000)])
def test_what_if_funds_still_pay_out_their_rate(js, top, mid, rate, odds):
    got = js(f"return PB.meanRate(PB.makeDraw({{top:{top}, mid:{mid}, rate:{rate}, odds:{odds}}}))")
    assert got == pytest.approx(rate, abs=1e-5)


def test_refuses_rather_than_guessing(js):
    code = "try {{ {} ; return 'no error' }} catch (e) {{ return e.name }}"
    assert js(code.format("PB.chanceAtLeast(PB.dist(PB.makeDraw(), 1000, 12), 1e6)")) == "RangeError"


def test_two_accounts_equal_one_with_the_total(js):
    """Convolve two separate accounts and compare with a single account holding the sum."""
    a, b, both = js(
        "const d = PB.makeDraw(), o = {atLeast: 5000};"
        "return [[8000, 12], [30000, 12], [38000, 12]].map(([h, m]) => PB.dist(d, h, m, o).pmf)"
    )
    n = 200
    assert np.convolve(a, b)[:n] == pytest.approx(both[:n], abs=1e-12)


def test_large_totals_at_short_odds(js):
    """100,000 bonds for 20 years at 12,000 to 1 is 2,000 expected wins: exp(-2000) underflows."""
    cdf, mean = js(
        "const d = PB.makeDraw({odds: 12000}); const r = PB.dist(d, 100000, 240, {atLeast: 4e6});"
        "return [r.cdf.at(-1), r.pmf.reduce((s, p, k) => s + 25 * k * p, 0)]"
    )
    assert cdf == pytest.approx(1, abs=1e-5)
    assert mean == pytest.approx(100_000 * 20 * 0.0435, rel=1e-3)
