# Treasury curve and bond prices (12/03/2026)

Par yields from the US Treasury daily curve, bootstrapped to a discount curve. Face 100, semiannual coupons, priced on settlement day with accrued interest shown separately.

## Curve

| Tenor | Par yield % | Zero rate % (continuous) | Discount factor |
| --- | --- | --- | --- |
| 1 Mo | 4.29 | 4.282 | 0.99644 |
| 1.5 Mo | 4.30 | 4.288 | 0.99465 |
| 2 Mo | 4.35 | 4.334 | 0.99280 |
| 3 Mo | 4.34 | 4.317 | 0.98927 |
| 4 Mo | 4.45 | 4.417 | 0.98538 |
| 6 Mo | 4.52 | 4.470 | 0.97790 |
| 1 Yr | 4.71 | 4.658 | 0.95449 |
| 2 Yr | 4.86 | 4.807 | 0.90834 |
| 3 Yr | 4.89 | 4.836 | 0.86495 |
| 5 Yr | 4.92 | 4.866 | 0.78404 |
| 7 Yr | 4.99 | 4.942 | 0.70753 |
| 10 Yr | 5.08 | 5.045 | 0.60380 |
| 20 Yr | 5.47 | 5.582 | 0.32743 |
| 30 Yr | 5.42 | 5.422 | 0.19660 |

Forward rates implied by the curve: 1y to 2y 4.96%, 2y to 5y 4.91%, 5y to 10y 5.22%, 10y to 30y 5.61%.

## Smoothing the forward curve (Nelson-Siegel-Svensson)

A smooth curve fitted to the bootstrapped zero rates misses them by 2.5 bp on average. It reprices the par pillars to within 4.4 bp of yield, which is the price of smoothness. Forwards, bootstrap against smooth:

| Period | Bootstrap % | Smooth % |
| --- | --- | --- |
| 1 to 2 years | 4.96 | 4.96 |
| 2 to 5 years | 4.91 | 4.95 |
| 5 to 10 years | 5.22 | 5.19 |
| 10 to 20 years | 6.12 | 5.98 |
| 20 to 30 years | 5.10 | 5.14 |

## A 10-week bill

Discount factor 0.99171, so a 100 face bill is worth 99.1713. A dealer would quote it at a bank discount rate of 4.262% and a bond-equivalent yield of 4.357%. The two differ because the discount rate is taken on face value over a 360 day year, while the yield is taken on price over 365.

## Coupon bonds

| Bond | Dirty price | Accrued | Clean price | YTM % | Modified duration | Convexity | DV01 (per 100) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 2y 4.5% | 99.321 | 0.000 | 99.321 | 4.860 | 1.89 | 4.6 | 0.0188 |
| 5y 5% | 100.351 | 0.000 | 100.351 | 4.920 | 4.38 | 22.6 | 0.0439 |
| 10y 5% | 99.376 | 0.000 | 99.376 | 5.080 | 7.78 | 73.5 | 0.0774 |
| 10y zero | 60.380 | 0.000 | 60.380 | 5.109 | 9.75 | 99.8 | 0.0589 |
| 30y 5.5% | 101.186 | 0.000 | 101.186 | 5.420 | 14.70 | 325.7 | 0.1487 |
| 10.25y 5% | 100.527 | 1.250 | 99.277 | 5.090 | 7.84 | 75.5 | 0.0788 |

## Why a wide bid-ask makes pricing bad

Price moves about DV01 per basis point of yield. For the 10-year 5% bond that is 0.0774 per 100 face, so a quote that is 2 bp wide has a price range of about 0.155 per 100, and 10 bp wide is about 0.77. A wider quote means less is known about the true price, and the bond's duration scales that uncertainty, so long bonds suffer most. A curve bootstrapped from mid yields inherits the same blur at every maturity that has a wide quote.

## Duration against the real move

A 100 bp parallel rise in the zero curve takes the 10-year 5% bond from 99.38 to 91.81 (-7.6%) and a 100 bp fall takes it to 107.67 (+8.3%). Duration alone would give -7.8% each way, so the gap between the two moves is convexity: bonds gain more when rates fall than they lose when rates rise by the same amount.
