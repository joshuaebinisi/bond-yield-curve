"""Smooth the bootstrapped curve with a Nelson-Siegel-Svensson zero curve.

Linear interpolation of par yields makes the bootstrapped forward curve jumpy (worst near 20 years, where the par curve turns). This fits
the continuous zero rate

    z(t) = b0 + b1 * f1(t/l1) + b2 * (f1(t/l1) - exp(-t/l1)) + b3 * (f1(t/l2) - exp(-t/l2)),   f1(x) = (1 - exp(-x)) / x

to the bootstrapped zero rates by least squares, then rebuilds a Curve on the same semiannual dates. The price of smoothness is that the
fitted curve no longer reprices every par bond exactly, so `par_errors` reports how far off each pillar is, in basis points of yield.
"""
import numpy as np
from scipy.optimize import least_squares

from .curve import Curve, BILLS, BONDS


def _f1(x):
    x = np.asarray(x, float)
    return (1 - np.exp(-x)) / x


def nss_zero(t, p):
    """Continuously compounded zero rate at t years for parameters p = (b0, b1, b2, b3, l1, l2)."""
    b0, b1, b2, b3, l1, l2 = p
    t = np.asarray(t, float)
    return b0 + b1 * _f1(t / l1) + b2 * (_f1(t / l1) - np.exp(-t / l1)) + b3 * (_f1(t / l2) - np.exp(-t / l2))


def fit(curve, weight_short=1.0):
    """Fit NSS parameters to the zero rates of `curve` at its own nodes; returns (params, rmse in basis points)."""
    t = curve.t
    z = curve.zero(t)
    w = np.where(t < 1.0, weight_short, 1.0)

    def resid(p):
        return w * (nss_zero(t, p) - z) * 1e4

    best = None
    for l1 in (0.8, 2.0, 4.0):
        for l2 in (6.0, 12.0):
            x0 = [z[-1], z[0] - z[-1], 0.0, 0.0, l1, l2]
            lo = [-0.05, -0.2, -0.3, -0.3, 0.1, 1.0]
            hi = [0.25, 0.2, 0.3, 0.3, 10.0, 40.0]
            r = least_squares(resid, x0, bounds=(lo, hi))
            if best is None or r.cost < best.cost:
                best = r
    rmse = float(np.sqrt(np.mean((nss_zero(t, best.x) - z) ** 2)) * 1e4)
    return best.x, rmse


def smooth(curve, **kw):
    """A new Curve with the same node dates whose zero rates come from the fitted NSS. Returns (curve, params, rmse in bp)."""
    p, rmse = fit(curve, **kw)
    t = curve.t.copy()
    return Curve(t, np.exp(-nss_zero(t, p) * t)), p, rmse


def par_errors(curve, par):
    """For each par pillar present, (label, input par yield %, par yield implied by `curve` %, difference in bp)."""
    rows = []
    for label, T in sorted(BONDS.items(), key=lambda x: x[1]):
        if label not in par:
            continue
        n = int(round(T * 2))
        dfs = [float(curve.discount(0.5 * k)) for k in range(1, n + 1)]
        implied = 2 * (1 - dfs[-1]) / sum(dfs)
        rows.append((label, par[label], 100 * implied, 100 * (100 * implied - par[label])))
    return rows
