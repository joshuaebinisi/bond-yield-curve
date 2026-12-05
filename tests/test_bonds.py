import numpy as np

from bonds import curve as cv, pricing as pr, treasury as tr

PAR = {"1 Mo": 4.29, "1.5 Month": 4.30, "2 Mo": 4.35, "3 Mo": 4.34, "4 Mo": 4.45, "6 Mo": 4.52, "1 Yr": 4.71, "2 Yr": 4.86,
       "3 Yr": 4.89, "5 Yr": 4.92, "7 Yr": 4.99, "10 Yr": 5.08, "20 Yr": 5.47, "30 Yr": 5.42}


def test_par_bonds_on_the_pillars_price_at_par():
    c = cv.bootstrap(PAR)
    for label, T in cv.BONDS.items():
        assert abs(pr.price(c, PAR[label] / 100, T) - 100.0) < 1e-9, label


def test_bills_reprice_their_quoted_yield():
    c = cv.bootstrap(PAR)
    for label, t in cv.BILLS.items():
        assert abs(100 / float(c.discount(t)) - 100 * (1 + PAR[label] / 100 * t)) < 1e-9


def test_discount_factors_fall_and_forwards_are_defined():
    c = cv.bootstrap(PAR)
    assert np.all(np.diff(c.df) < 0)
    assert 0.03 < c.forward(5, 10) < 0.08
    assert abs(float(c.discount(0.0)) - 1.0) < 1e-12


def test_yield_round_trip_and_zero_coupon_limit():
    p = pr.price_from_yield(0.05, 0.04, 7.0)
    assert abs(pr.ytm(p, 0.04, 7.0) - 0.05) < 1e-9
    assert abs(pr.price_from_yield(0.05, 0.0, 3.0) - 100 / 1.025**6) < 1e-9
    assert pr.price_from_yield(0.03, 0.05, 5.0) > 100 > pr.price_from_yield(0.07, 0.05, 5.0)  # coupon above yield trades over par


def test_duration_and_convexity_match_repricing():
    y, c, T = 0.05, 0.045, 8.0
    r = pr.risk(c, T, y)
    up, dn = pr.price_from_yield(y + 1e-5, c, T), pr.price_from_yield(y - 1e-5, c, T)
    assert abs(r["modified"] - (dn - up) / (2e-5 * r["price"])) < 1e-4
    assert abs(r["convexity"] - (up + dn - 2 * r["price"]) / (1e-5**2 * r["price"])) < 0.05
    assert abs(r["dv01"] - (dn - up) / 2e-5 / 1e4) < 1e-6
    assert abs(pr.risk(0.0, 5.0, y)["macaulay"] - 5.0) < 1e-9  # a zero's duration is its maturity


def test_ten_week_bill_and_quote_conventions():
    c = cv.bootstrap(PAR)
    p = pr.bill_price(c, 10)
    assert 98.5 < p < 99.5
    assert pr.bill_yield(p, 10) > pr.bill_discount_rate(p, 10)  # the dealer discount rate always understates the yield


def test_accrued_and_clean_price_between_coupons():
    assert pr.accrued(0.05, 5.0) == 0.0
    assert abs(pr.accrued(0.05, 5.25) - 1.25) < 1e-9  # a quarter of the way into a six-month period is half elapsed: 2.5 * 0.5
    c = cv.bootstrap(PAR)
    assert abs(pr.price(c, 0.05, 5.25) - pr.clean_price(c, 0.05, 5.25) - 1.25) < 1e-9


def test_parallel_shift_matches_dv01():
    c = cv.bootstrap(PAR)
    base = pr.price(c, 0.05, 10.0)
    shifted = pr.price(c.shifted(1.0), 0.05, 10.0)
    y = pr.ytm(base, 0.05, 10.0)
    assert abs((base - shifted) - pr.risk(0.05, 10.0, y)["dv01"]) < 0.002


def test_treasury_csv_parser():
    rows = tr.fetch(2026, text='Date,"1 Mo","6 Mo","10 Yr"\n12/03/2026,4.29,4.52,5.08\n12/02/2026,4.29,,5.07\n')
    assert rows[0] == {"Date": "12/03/2026", "1 Mo": 4.29, "6 Mo": 4.52, "10 Yr": 5.08}
    assert "6 Mo" not in rows[1]


def test_smooth_curve_is_close_and_forwards_are_calmer():
    from bonds import smooth as sm
    c = cv.bootstrap(PAR)
    s, p, rmse = sm.smooth(c)
    assert rmse < 5.0  # basis points of zero rate across all nodes
    assert np.all(np.diff(s.df) < 0)
    grid = np.arange(1.0, 29.0, 0.5)
    jump = lambda k: np.abs(np.diff([k.forward(x, x + 0.5) for x in grid])).max()
    assert jump(s) < jump(c)  # smoother forwards than the linear-par bootstrap
    assert max(abs(e[3]) for e in sm.par_errors(s, PAR)) < 10.0  # par pillars repriced within 10 bp
