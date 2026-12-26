// Premium Bonds model. Plain script: the page and the tests both load this file.
globalThis.PB = (() => {
  const UNIT = 25; // every prize is a multiple of £25
  const VALUES = [1e6, 1e5, 5e4, 25e3, 1e4, 5e3, 1e3, 500, 100, 50, 25];
  // December 2026 draw, from nsandi.com/get-to-know-us/monthly-prize-allocation
  const DEC_2026 = { prizes: 6613509, fund: 503453350, odds: 21000, rate: 0.0435 };
  // NS&I sets prizes = eligible bonds / odds, so this is within 21,000 bonds of the true figure.
  const ELIGIBLE = DEC_2026.prizes * DEC_2026.odds;

  // Split a monthly fund (£) and a total number of prizes into counts, by NS&I's published rule.
  // top and mid are the shares of the fund given to the higher and medium value bands.
  function allocate(fund, prizes, top = 0.1, mid = 0.1) {
    const jackpots = Math.min(2, Math.floor((fund * top) / 1e6));
    const counts = [jackpots];
    const share = (fund * top - jackpots * 1e6) / 5;
    let carry = 0;
    for (const v of VALUES.slice(1, 6)) {
      const pot = share + carry;
      const n = Math.max(0, Math.floor(pot / v + 0.5));
      counts.push(n);
      carry = pot - n * v; // negative when rounding up borrowed from the next value
    }
    const midPot = fund * mid + carry;
    const sets = Math.max(0, Math.floor(midPot / 2500)); // one £1,000 and three £500
    counts.push(sets, 3 * sets);
    const lowPot = fund * (1 - top - mid) + midPot - 2500 * sets;
    const lowCount = prizes - counts.reduce((a, b) => a + b, 0);
    // Equal numbers (a) of £100 and £50, the rest £25: 150a + 25(lowCount - 2a) = lowPot
    const a = Math.round((lowPot - 25 * lowCount) / 100);
    const c = lowCount - 2 * a;
    if (!(a >= 0 && c >= 0)) return null; // this fund cannot pay that many prizes of £25 to £100
    return [...counts, a, a, c];
  }

  // A draw: chance per £1 bond of each prize, for a yearly rate and odds.
  function makeDraw({ rate = DEC_2026.rate, odds = DEC_2026.odds, top = 0.1, mid = 0.1 } = {}) {
    const actual = rate === DEC_2026.rate && odds === DEC_2026.odds;
    const fund = actual ? DEC_2026.fund : (ELIGIBLE * rate) / 12;
    const counts = allocate(fund, Math.round(ELIGIBLE / odds), top, mid);
    return counts && { counts, chance: counts.map((n) => n / ELIGIBLE) };
  }

  const meanRate = (draw) => 12 * draw.chance.reduce((s, p, i) => s + p * VALUES[i], 0);
  const chanceOfAny = (perBond, bonds, draws) => -Math.expm1(-perBond * bonds * draws);

  // cdf[k] = chance that total winnings are at most £25k. Panjer recursion for a compound Poisson.
  // Stops once the chance of more is below `tail` and winnings of `atLeast` pounds are covered.
  function dist(draw, bonds, draws, { tail = 0.005, atLeast = 0 } = {}) {
    const terms = VALUES.map((v, i) => [v / UNIT, draw.chance[i] * bonds * draws]).filter((t) => t[1] > 0);
    const lambda = terms.reduce((s, t) => s + t[1], 0);
    // exp(-lambda) underflows for large totals, so hold back factors of exp(-300) until terms grow.
    let held = Math.floor(lambda / 300);
    const pmf = [Math.exp(300 * held - lambda)];
    const cdf = [pmf[0]];
    const need = Math.ceil(atLeast / UNIT);
    for (let k = 1; k <= need || held > 0 || cdf[k - 1] < 1 - tail; k++) {
      let s = 0;
      for (const [u, l] of terms) if (u <= k) s += u * l * pmf[k - u];
      pmf.push(s / k);
      cdf.push(cdf[k - 1] + pmf[k]);
      if (held > 0 && pmf[k] > 1) {
        for (let i = 0; i <= k; i++) { pmf[i] *= Math.exp(-300); cdf[i] *= Math.exp(-300); }
        held--;
      }
    }
    return { pmf, cdf };
  }

  // Smallest total (£) that at least a fraction q of holders do not exceed.
  function quantile(d, q) {
    const k = d.cdf.findIndex((c) => c >= q);
    if (k < 0) throw new RangeError("distribution stops before this quantile");
    return k * UNIT;
  }

  // Chance that winnings are at least `amount` pounds.
  function chanceAtLeast(d, amount) {
    const k = Math.ceil(amount / UNIT - 1e-9);
    if (k <= 0) return 1;
    if (k > d.cdf.length) throw new RangeError("distribution stops before this amount");
    return 1 - d.cdf[k - 1];
  }

  // Interest after tax, withdrawn each year, with `allowance` pounds a year tax free.
  function savingsNet(balance, rate, years, tax = 0, allowance = 0) {
    const interest = balance * rate;
    return years * (interest - tax * Math.max(0, interest - allowance));
  }

  return { UNIT, VALUES, DEC_2026, ELIGIBLE, allocate, makeDraw, meanRate, chanceOfAny, dist, quantile, chanceAtLeast, savingsNet };
})();
