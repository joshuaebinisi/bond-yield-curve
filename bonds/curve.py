"""Bootstrap a discount curve from US Treasury par yields.

Inputs are the daily Treasury par yield curve points (percent, bond-equivalent). Bills up to 6 months are treated as simple-interest
zeros, DF = 1 / (1 + y t). From 1 year out the pillars are par bonds paying semiannual coupons y / 2, so each is a par bond: its
price is 100. Par yields between pillars are interpolated linearly, then every semiannual discount factor is solved in turn:

    DF(T) = (1 - c * sum of earlier DFs) / (1 + c),   c = par yield / 2

Between solved dates the curve is log-linear in discount factors, which means flat forward rates.
"""
import math
from dataclasses import dataclass

import numpy as np

BILLS = {"1 Mo": 1 / 12, "1.5 Month": 1.5 / 12, "2 Mo": 2 / 12, "3 Mo": 3 / 12, "4 Mo": 4 / 12, "6 Mo": 0.5}
BONDS = {"1 Yr": 1.0, "2 Yr": 2.0, "3 Yr": 3.0, "5 Yr": 5.0, "7 Yr": 7.0, "10 Yr": 10.0, "20 Yr": 20.0, "30 Yr": 30.0}


@dataclass
class Curve:
    t: np.ndarray  # years, increasing, starting after 0
    df: np.ndarray  # discount factors

    def discount(self, t):
        """Discount factor at t years, log-linear between nodes (flat forwards); t = 0 gives 1."""
        t = np.asarray(t, float)
        tt = np.concatenate([[0.0], self.t])
        ld = np.concatenate([[0.0], np.log(self.df)])
        out = np.interp(t, tt, ld)
        beyond = t > tt[-1]  # past the last node, hold the last forward rate
        if np.any(beyond):
            slope = (ld[-1] - ld[-2]) / (tt[-1] - tt[-2])
            out = np.where(beyond, ld[-1] + slope * (t - tt[-1]), out)
        return np.exp(out)

    def zero(self, t):
        """Continuously compounded zero rate to t years."""
        t = np.asarray(t, float)
        return -np.log(self.discount(t)) / t

    def forward(self, t1, t2):
        """Continuously compounded forward rate between t1 and t2."""
        return math.log(float(self.discount(t1) / self.discount(t2))) / (t2 - t1)

    def shifted(self, bp):
        """The same curve with every zero rate moved by `bp` basis points (a parallel shift)."""
        z = self.zero(self.t) + bp / 1e4
        return Curve(self.t.copy(), np.exp(-z * self.t))


def bootstrap(par):
    """`par` maps tenor labels ('3 Mo', '2 Yr', ...) to par yields in percent. Returns a Curve."""
    bills = [(t, 1.0 / (1.0 + par[l] / 100 * t)) for l, t in sorted(BILLS.items(), key=lambda x: x[1]) if l in par]
    pil = sorted((t, par[l] / 100) for l, t in BONDS.items() if l in par)
    if not pil:
        raise ValueError("no par bond pillars (1 Yr and longer) in the input")
    half = next((d for t, d in bills if abs(t - 0.5) < 1e-9), None)
    if half is None:
        raise ValueError("the 6 Mo point is needed to start the semiannual bootstrap")
    pt, py = [p[0] for p in pil], [p[1] for p in pil]
    dfs = {0.5: half}
    for T in [0.5 * i for i in range(2, int(pt[-1] * 2) + 1)]:  # 1.0, 1.5, ... last pillar
        c = float(np.interp(T, pt, py)) / 2
        dfs[T] = (1.0 - c * sum(dfs[0.5 * k] for k in range(1, int(T * 2)))) / (1.0 + c)
    nodes = [(t, d) for t, d in bills if t < 0.5 - 1e-9] + sorted(dfs.items())
    return Curve(np.array([t for t, _ in nodes]), np.array([d for _, d in nodes]))
