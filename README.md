# Premium Bonds return explorer

A calculator for UK Premium Bonds: <https://sjmurdoch.github.io/premium-bonds/>

The average return is the prize fund rate at every balance, but the typical (median) return is lower, and lowest for small balances. The page shows both for up to six people, with the spread of likely winnings, a comparison with savings after tax, and what-if controls for how the fund is shared out.

**This is alpha software and comes with no warranty of any kind. It is not financial advice and is not connected with NS&I.**

## Development

Open `site/index.html` in a browser; there is no build step. The model is in `site/model.js`, and the plan and assumptions are in `PLAN.md`.

Run the tests (needs `uv`, Node and Google Chrome):

```bash
uv run pytest
```

Every push to `main` runs the tests and, if they pass, deploys `site/` to GitHub Pages.

To update for a new draw, change `DEC_2026` in `site/model.js` and the published tables in `tests/`, plus the "December 2026" wording in `site/index.html`.
