# Premium Bonds return explorer: plan

## Question

The prize fund rate is 4.35%, but what return should someone with a given balance expect, and why does it differ?

## Finding that shapes the design

The mean return is 4.35% at every balance, because every £1 bond has the same chance in every draw. What depends on the balance is the distribution, and so the median ("typical luck"). The page must keep these two ideas separate.

## Model

1. `allocate`: NS&I's published rule for turning a prize fund into counts of each prize. Checked against four published draws.
2. `dist`: exact distribution of total winnings. Prizes are all multiples of £25, so the total is compound Poisson and Panjer's recursion gives every probability with no simulation. All terms are positive, so it is numerically stable.

Assumptions: constant holding, prizes paid out rather than reinvested, rate and odds constant, wins independent.

## Steps, each verified before the next

1. Model in `site/model.js`, the same file the page runs.
2. Independent Python check using a different method (exact binomial per bond, inverted by FFT) and a Monte Carlo simulation.
3. Checks against published third-party figures (MoneySavingExpert, The Base Rate, Calks).
4. Page in `site/index.html`, with Playwright tests using the Python API.
5. Visual check, then publish on GitHub Pages behind a click-through notice that this is alpha software with no warranty.

## Addition: up to six people

Up to six people's bonds are added together, since only bonds multiplied by draws affects the odds (tested by convolving separate accounts). Any balance can be zero. Medians are not added. Entries are kept in the browser's local storage.

## Removed: savings comparison

The page no longer compares with a savings account (rate, tax and allowance inputs). MoneySavingExpert's published odds of matching savings are kept only as a test of the model.
