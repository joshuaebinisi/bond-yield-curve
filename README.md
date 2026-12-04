# Bond pricer off the Treasury yield curve

Bootstraps a discount curve from the US Treasury daily par yield curve, then prices and risk-measures bonds off it, including a 10-week bill.

![Bootstrapped curve and a 10-year bond's price against yield](docs/curve_and_price.png)

## What it does

1. **Bootstrap.** Bills up to 6 months are simple-interest zeros. From 1 year out the pillars are semiannual par bonds, so each prices at 100. Par yields between pillars are interpolated linearly, then each semiannual discount factor is solved in turn.
2. **Curve.** Log-linear in discount factors (flat forwards), with zero rates, forwards and parallel shifts.
3. **Pricing.** Dirty and clean price (with accrued interest), yield to maturity, Macaulay and modified duration, convexity and DV01, for coupon bonds and zeros. A bill priced in weeks, with the bank discount rate against the bond-equivalent yield.
4. **Why a wide bid-ask hurts.** Price uncertainty is about DV01 times the yield spread, so a 2 bp wide quote on a 10-year 5% bond is about 0.155 per 100 face, and long bonds suffer most.

## Result (Dec 3 2026 curve)

| Bond | Dirty price | YTM % | Modified duration | DV01 (per 100) |
| --- | --- | --- | --- | --- |
| 10-week bill | 99.171 | 4.357 (bond-equivalent) | | |
| 2y 4.5% | 99.321 | 4.860 | 1.89 | 0.0188 |
| 10y 5% | 99.376 | 5.080 | 7.78 | 0.0774 |
| 10y zero | 60.380 | 5.109 | 9.75 | 0.0589 |
| 30y 5.5% | 101.186 | 5.420 | 14.70 | 0.1487 |

A 100 bp rise takes the 10y 5% bond down 7.6% and a 100 bp fall takes it up 8.3%, against 7.8% either way from duration alone. That gap is convexity. Full tables in [docs/results.md](docs/results.md).

## Limits

- Linear interpolation of par yields makes the forward curve jumpy near the 20-year point, where the curve turns down. The zero curve is fine, but a 6-month forward drawn out to 30 years spikes and then drops, so the chart stops the forward line at 10 years and the table quotes a 10 to 30 year forward instead of 10 to 20. A smooth fit such as Nelson-Siegel or a spline would fix it.
- Treasury publishes par yields at constant maturities, not each bond's own quote, so this prices stylised bonds, not specific CUSIPs.
- Settlement is treated as a coupon date plus a stub, with actual-day accrual and day counts simplified to equal periods.
- A pricing exercise, not investment advice.

## Run it

```
pip install -r requirements.txt
python scripts/run.py                      # latest curve from Treasury
python scripts/run.py --file data/par_2026-12-03.json
python -m pytest
```

Data comes from the Treasury's public CSV. No account or key.

## Tests

Par bonds on every pillar price at 100, bills reprice their quoted yield, discount factors fall, yield round trips, duration and convexity match repricing, a parallel shift matches DV01, accrued interest and clean price, the 10-week bill and the CSV parser.

## Layout

```
bonds/curve.py      bootstrap and discount curve
bonds/pricing.py    price, yield, duration, convexity, DV01, bills
bonds/treasury.py   public Treasury CSV
scripts/run.py      curve, tables, chart
```
