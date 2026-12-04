"""Price and risk of fixed coupon bonds and zero coupon bills off a discount curve. Face value 100 unless stated."""
import math

import numpy as np
from scipy.optimize import brentq


def cashflows(coupon, maturity, freq=2, face=100.0):
    """Coupon dates counted back from maturity (years from now) and the amounts. `coupon` is the annual rate as a decimal.
    A bond bought between coupon dates gets a short first period, and the accrued interest is returned by `accrued`."""
    n = math.ceil(maturity * freq - 1e-9)
    times = [maturity - k / freq for k in range(n)][::-1]
    times = [t for t in times if t > 1e-12]
    amts = [face * coupon / freq] * len(times)
    amts[-1] += face
    return np.array(times), np.array(amts)


def accrued(coupon, maturity, freq=2, face=100.0):
    """Accrued interest: the part of the current coupon period that has already passed."""
    first = (maturity * freq) % 1.0
    elapsed = 0.0 if first < 1e-9 else 1.0 - first
    return face * coupon / freq * elapsed


def price(curve, coupon, maturity, freq=2, face=100.0):
    """Dirty price: the present value of every cash flow on the curve. Zero coupon: pass coupon = 0."""
    t, c = cashflows(coupon, maturity, freq, face)
    return float(np.sum(c * curve.discount(t)))


def clean_price(curve, coupon, maturity, freq=2, face=100.0):
    return price(curve, coupon, maturity, freq, face) - accrued(coupon, maturity, freq, face)


def price_from_yield(y, coupon, maturity, freq=2, face=100.0):
    t, c = cashflows(coupon, maturity, freq, face)
    return float(np.sum(c / (1 + y / freq) ** (t * freq)))


def ytm(dirty, coupon, maturity, freq=2, face=100.0):
    """Yield to maturity, compounded `freq` times a year, that reproduces a dirty price."""
    return brentq(lambda y: price_from_yield(y, coupon, maturity, freq, face) - dirty, -0.5, 2.0, xtol=1e-12)


def risk(coupon, maturity, y, freq=2, face=100.0):
    """Macaulay and modified duration (years), convexity, and DV01 (price change for 1 bp) at yield y."""
    t, c = cashflows(coupon, maturity, freq, face)
    d = 1 / (1 + y / freq) ** (t * freq)
    pv = c * d
    p = pv.sum()
    mac = float(np.sum(t * pv) / p)
    mod = mac / (1 + y / freq)
    conv = float(np.sum(c * d * t * (t + 1 / freq) / (1 + y / freq) ** 2) / p)
    return {"price": float(p), "macaulay": mac, "modified": mod, "convexity": conv, "dv01": mod * p / 1e4}


def bill_price(curve, weeks, face=100.0):
    """A zero coupon bill that matures in `weeks` weeks, priced at the curve's discount factor."""
    return face * float(curve.discount(weeks / 52.0))


def bill_discount_rate(price, weeks, face=100.0):
    """The bank discount rate a dealer quotes for a bill (360 day year), from its price."""
    return (face - price) / face * 360 / (weeks * 7)


def bill_yield(price, weeks, face=100.0):
    """Bond-equivalent yield of a bill (365 day year, simple interest)."""
    return (face - price) / price * 365 / (weeks * 7)
