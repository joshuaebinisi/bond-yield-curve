"""Read-only download of the US Treasury daily par yield curve (public CSV, no key)."""
import csv
import io
import urllib.request

URL = ("https://home.treasury.gov/resource-center/data-chart-center/interest-rates/daily-treasury-rates.csv/{y}/all"
       "?type=daily_treasury_yield_curve&field_tdr_date_value={y}&page&_format=csv")


def fetch(year, text=None):
    """Rows of the year's curve as {'Date': 'MM/DD/YYYY', '3 Mo': 4.34, ...}, newest first. Pass `text` to parse a saved file."""
    if text is None:
        req = urllib.request.Request(URL.format(y=year), headers={"User-Agent": "bond-yield-curve"})
        with urllib.request.urlopen(req, timeout=30) as r:
            text = r.read().decode("utf-8-sig")
    rows = []
    for r in csv.DictReader(io.StringIO(text)):
        row = {"Date": r["Date"]}
        row.update({k: float(v) for k, v in r.items() if k != "Date" and v not in ("", None)})
        rows.append(row)
    return rows
