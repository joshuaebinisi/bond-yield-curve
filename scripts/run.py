"""Fetch the latest Treasury par curve, bootstrap it, price example bonds, and save a chart and tables.

    python scripts/run.py                       latest curve from Treasury, saved to data/
    python scripts/run.py --file data/par_2026-12-03.json       a saved curve
"""
import argparse
import json
import sys
from pathlib import Path

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from bonds import curve as cv, pricing as pr, smooth as sm, treasury  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--file")
    a = ap.parse_args()
    if a.file:
        row = json.loads(Path(a.file).read_text())
    else:
        row = treasury.fetch(__import__("datetime").date.today().year)[0]
        (ROOT / "data").mkdir(exist_ok=True)
        d = row["Date"]
        (ROOT / "data" / f"par_{d[6:]}-{d[:2]}-{d[3:5]}.json").write_text(json.dumps(row, indent=1))
    par = {k: v for k, v in row.items() if k != "Date"}
    c = cv.bootstrap(par)
    out = [f"# Treasury curve and bond prices ({row['Date']})", "", "Par yields from the US Treasury daily curve, bootstrapped to a discount curve. "
           "Face 100, semiannual coupons, priced on settlement day with accrued interest shown separately.", "",
           "## Curve", "", "| Tenor | Par yield % | Zero rate % (continuous) | Discount factor |", "| --- | --- | --- | --- |"]
    for label, t in {**cv.BILLS, **cv.BONDS}.items():
        if label in par:
            out.append(f"| {label.replace('Month', 'Mo')} | {par[label]:.2f} | {100 * float(c.zero(t)):.3f} | {float(c.discount(t)):.5f} |")
    out += ["", "Forward rates implied by the curve: " + ", ".join(
        f"{a_:g}y to {b_:g}y {100 * c.forward(a_, b_):.2f}%" for a_, b_ in [(1, 2), (2, 5), (5, 10), (10, 30)]) + ".", ""]

    sc, sp, srmse = sm.smooth(c)
    out += ["## Smoothing the forward curve (Nelson-Siegel-Svensson)", "",
            f"A smooth curve fitted to the bootstrapped zero rates misses them by {srmse:.1f} bp on average. It reprices the par pillars to within "
            f"{max(abs(e[3]) for e in sm.par_errors(sc, par)):.1f} bp of yield, which is the price of smoothness. Forwards, bootstrap against smooth:", "",
            "| Period | Bootstrap % | Smooth % |", "| --- | --- | --- |"]
    for a_, b_ in [(1, 2), (2, 5), (5, 10), (10, 20), (20, 30)]:
        out.append(f"| {a_} to {b_} years | {100 * c.forward(a_, b_):.2f} | {100 * sc.forward(a_, b_):.2f} |")
    out.append("")

    wk = 10
    p10 = pr.bill_price(c, wk)
    out += [f"## A {wk}-week bill", "",
            f"Discount factor {float(c.discount(wk / 52)):.5f}, so a 100 face bill is worth {p10:.4f}. A dealer would quote it at a bank discount rate of "
            f"{100 * pr.bill_discount_rate(p10, wk):.3f}% and a bond-equivalent yield of {100 * pr.bill_yield(p10, wk):.3f}%. The two differ because the "
            "discount rate is taken on face value over a 360 day year, while the yield is taken on price over 365.", ""]

    out += ["## Coupon bonds", "", "| Bond | Dirty price | Accrued | Clean price | YTM % | Modified duration | Convexity | DV01 (per 100) |",
            "| --- | --- | --- | --- | --- | --- | --- | --- |"]
    for cpn, T in [(0.045, 2.0), (0.05, 5.0), (0.05, 10.0), (0.0, 10.0), (0.055, 30.0), (0.05, 10.25)]:
        dirty = pr.price(c, cpn, T)
        y = pr.ytm(dirty, cpn, T)
        r = pr.risk(cpn, T, y)
        name = f"{T:g}y {100 * cpn:g}%" if cpn else f"{T:g}y zero"
        out.append(f"| {name} | {dirty:.3f} | {pr.accrued(cpn, T):.3f} | {pr.clean_price(c, cpn, T):.3f} | {100 * y:.3f} | {r['modified']:.2f} | "
                   f"{r['convexity']:.1f} | {r['dv01']:.4f} |")
    r10 = pr.risk(0.05, 10.0, pr.ytm(pr.price(c, 0.05, 10.0), 0.05, 10.0))
    up = pr.price(c.shifted(100), 0.05, 10.0)
    dn = pr.price(c.shifted(-100), 0.05, 10.0)
    base = pr.price(c, 0.05, 10.0)
    out += ["", "## Why a wide bid-ask makes pricing bad", "",
            f"Price moves about DV01 per basis point of yield. For the 10-year 5% bond that is {r10['dv01']:.4f} per 100 face, so a quote that is 2 bp wide "
            f"has a price range of about {2 * r10['dv01']:.3f} per 100, and 10 bp wide is about {10 * r10['dv01']:.2f}. A wider quote means less is known about "
            "the true price, and the bond's duration scales that uncertainty, so long bonds suffer most. A curve bootstrapped from mid yields inherits the same "
            "blur at every maturity that has a wide quote.", "",
            "## Duration against the real move", "",
            f"A 100 bp parallel rise in the zero curve takes the 10-year 5% bond from {base:.2f} to {up:.2f} ({100 * (up / base - 1):+.1f}%) and a 100 bp fall takes it "
            f"to {dn:.2f} ({100 * (dn / base - 1):+.1f}%). Duration alone would give {-100 * r10['modified'] / 100:+.1f}% each way, so the gap between the two moves is convexity: "
            "bonds gain more when rates fall than they lose when rates rise by the same amount.", ""]
    (ROOT / "docs").mkdir(exist_ok=True)
    (ROOT / "docs" / "results.md").write_text("\n".join(out), encoding="utf-8")

    t = np.linspace(0.1, 30, 300)
    fig, ax = plt.subplots(1, 2, figsize=(10, 3.8))
    pt = [(tt, par[l]) for l, tt in {**cv.BILLS, **cv.BONDS}.items() if l in par]
    ax[0].plot([p[0] for p in pt], [p[1] for p in pt], "o", color="#444", label="Treasury par yield")
    ax[0].plot(t, 100 * c.zero(t), "-", color="#27a", label="zero rate (bootstrapped)")
    tf = t[t <= 10]  # past 10 years the linear par-yield interpolation makes the forward jump, so the bootstrap line stops here (see the README)
    ax[0].plot(tf, [100 * c.forward(max(x - 0.5, 0.01), x) for x in tf], "--", color="#d55", label="6-month forward (to 10y)")
    ax[0].plot(t, [100 * sc.forward(max(x - 0.5, 0.01), x) for x in t], "-", color="#2a7", label="6-month forward, smoothed")
    ax[0].set_xlabel("years"); ax[0].set_ylabel("%"); ax[0].legend(fontsize=8); ax[0].set_title(f"Curve, {row['Date']}", fontsize=10)
    y = np.linspace(0.01, 0.09, 80)
    ax[1].plot(100 * y, [pr.price_from_yield(v, 0.05, 10.0) for v in y], color="#27a", label="price")
    ax[1].plot(100 * y, [pr.price_from_yield(0.05, 0.05, 10.0) * (1 - r10["modified"] * (v - 0.05)) for v in y], "--", color="#d55", label="duration only")
    ax[1].set_xlabel("yield %"); ax[1].set_ylabel("price"); ax[1].legend(fontsize=8); ax[1].set_title("10y 5% bond: the curve bends (convexity)", fontsize=10)
    fig.tight_layout()
    fig.savefig(ROOT / "docs" / "curve_and_price.png", dpi=130)
    print("\n".join(out))


if __name__ == "__main__":
    main()
