"""Download WTI crude oil daily price data from multiple sources."""
import requests
import json
import csv
import os
import time

DATA_DIR = os.path.join(os.path.dirname(__file__), "data")
os.makedirs(DATA_DIR, exist_ok=True)

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.5",
}

def try_fred():
    """FRED DCOILWTICO series - WTI Crude Oil Prices."""
    url = "https://fred.stlouisfed.org/graph/fredgraph.csv?id=DCOILWTICO"
    print(f"Trying FRED: {url}")
    try:
        r = requests.get(url, headers=HEADERS, timeout=30, verify=False)
        r.raise_for_status()
        out = os.path.join(DATA_DIR, "wti_raw_fred.csv")
        with open(out, "w", encoding="utf-8") as f:
            f.write(r.text)
        print(f"  FRED SUCCESS -> {out}  ({len(r.text)} bytes)")
        return out
    except Exception as e:
        print(f"  FRED FAILED: {e}")
        return None

def try_yahoo():
    """Yahoo Finance CL=F (WTI futures) via v8 chart API."""
    # 6000 days ~ 16 years; covers 2008-2024
    url = (
        "https://query1.finance.yahoo.com/v8/finance/chart/CL=F"
        "?interval=1d&range=18y"
    )
    print(f"Trying Yahoo Finance: {url}")
    try:
        r = requests.get(url, headers=HEADERS, timeout=30, verify=False)
        r.raise_for_status()
        data = r.json()
        result = data["chart"]["result"][0]
        timestamps = result["timestamp"]
        closes = result["indicators"]["quote"][0]["close"]
        import datetime
        rows = []
        for ts, price in zip(timestamps, closes):
            if price is not None:
                date = datetime.datetime.utcfromtimestamp(ts).strftime("%Y-%m-%d")
                rows.append((date, round(price, 4)))
        out = os.path.join(DATA_DIR, "wti_raw_yahoo.csv")
        with open(out, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["DATE", "WTI"])
            writer.writerows(rows)
        print(f"  Yahoo SUCCESS -> {out}  ({len(rows)} rows)")
        return out
    except Exception as e:
        print(f"  Yahoo FAILED: {e}")
        return None

def try_stooq():
    """Stooq.com CLc1 continuous WTI futures."""
    url = "https://stooq.com/q/d/l/?s=cla.f&i=d"
    print(f"Trying Stooq: {url}")
    try:
        r = requests.get(url, headers=HEADERS, timeout=30, verify=False)
        r.raise_for_status()
        out = os.path.join(DATA_DIR, "wti_raw_stooq.csv")
        with open(out, "w", encoding="utf-8") as f:
            f.write(r.text)
        lines = r.text.strip().split("\n")
        print(f"  Stooq SUCCESS -> {out}  ({len(lines)-1} rows)")
        return out
    except Exception as e:
        print(f"  Stooq FAILED: {e}")
        return None

def try_eia():
    """EIA open data API - WTI spot price (no key needed for some endpoints)."""
    url = (
        "https://api.eia.gov/v2/petroleum/pri/spt/data/"
        "?api_key=DEMO_KEY&frequency=daily&data[0]=value"
        "&facets[series][]=RWTC&start=2008-01-01&sort[0][column]=period"
        "&sort[0][direction]=asc&length=5000"
    )
    print(f"Trying EIA: {url}")
    try:
        r = requests.get(url, headers=HEADERS, timeout=30, verify=False)
        r.raise_for_status()
        data = r.json()
        rows_raw = data["response"]["data"]
        out = os.path.join(DATA_DIR, "wti_raw_eia.csv")
        with open(out, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["DATE", "WTI"])
            for row in rows_raw:
                writer.writerow([row["period"], row["value"]])
        print(f"  EIA SUCCESS -> {out}  ({len(rows_raw)} rows)")
        return out
    except Exception as e:
        print(f"  EIA FAILED: {e}")
        return None

if __name__ == "__main__":
    import urllib3
    urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

    result = try_fred()
    if not result:
        result = try_yahoo()
    if not result:
        result = try_stooq()
    if not result:
        result = try_eia()

    if result:
        print(f"\n=== Data saved to: {result} ===")
    else:
        print("\n=== ALL SOURCES FAILED ===")
        print("Please manually download WTI daily data from:")
        print("  https://fred.stlouisfed.org/series/DCOILWTICO")
        print("  and save as data/wti_raw_fred.csv")
