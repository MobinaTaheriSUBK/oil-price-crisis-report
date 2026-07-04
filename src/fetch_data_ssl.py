"""Fetch WTI data using urllib with custom SSL context to bypass TLS issues."""
import urllib.request
import ssl
import os
import json
import csv

DATA_DIR = os.path.join(os.path.dirname(__file__), "data")
os.makedirs(DATA_DIR, exist_ok=True)

ctx = ssl.create_default_context()
ctx.check_hostname = False
ctx.verify_mode = ssl.CERT_NONE

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:120.0) Gecko/20100101 Firefox/120.0",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.5",
}

def fetch_url(url, timeout=60):
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, context=ctx, timeout=timeout) as resp:
        return resp.read().decode("utf-8", errors="replace")

def try_github_datasets():
    """datasets/oil-prices repo - maintained daily."""
    url = "https://raw.githubusercontent.com/datasets/oil-prices/main/data/wti-daily.csv"
    print(f"Trying GitHub datasets/oil-prices WTI daily: {url}")
    try:
        content = fetch_url(url)
        lines = content.strip().split("\n")
        print(f"  Got {len(lines)} lines. First: {lines[0]}  Last: {lines[-1]}")
        out = os.path.join(DATA_DIR, "wti_github_datasets.csv")
        with open(out, "w", encoding="utf-8", newline="") as f:
            f.write(content)
        return out, len(lines)
    except Exception as e:
        print(f"  FAILED: {e}")
        return None, 0

def try_fred_urllib():
    """FRED CSV download."""
    url = "https://fred.stlouisfed.org/graph/fredgraph.csv?id=DCOILWTICO"
    print(f"Trying FRED urllib: {url}")
    try:
        content = fetch_url(url, timeout=45)
        lines = content.strip().split("\n")
        print(f"  Got {len(lines)} lines. First: {lines[0]}  Last: {lines[-1]}")
        out = os.path.join(DATA_DIR, "wti_fred.csv")
        with open(out, "w", encoding="utf-8", newline="") as f:
            f.write(content)
        return out, len(lines)
    except Exception as e:
        print(f"  FAILED: {e}")
        return None, 0

def try_yahoo_urllib():
    """Yahoo Finance CL=F chart API."""
    url = "https://query2.finance.yahoo.com/v8/finance/chart/CL=F?interval=1d&range=18y"
    print(f"Trying Yahoo Finance urllib: {url}")
    try:
        content = fetch_url(url, timeout=45)
        data = json.loads(content)
        result = data["chart"]["result"][0]
        timestamps = result["timestamp"]
        closes = result["indicators"]["quote"][0]["close"]
        import datetime
        rows = []
        for ts, price in zip(timestamps, closes):
            if price is not None:
                date = datetime.datetime.utcfromtimestamp(ts).strftime("%Y-%m-%d")
                rows.append((date, round(price, 4)))
        out = os.path.join(DATA_DIR, "wti_yahoo.csv")
        with open(out, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["Date", "Price"])
            writer.writerows(rows)
        print(f"  Got {len(rows)} rows. First: {rows[0]}  Last: {rows[-1]}")
        return out, len(rows)
    except Exception as e:
        print(f"  FAILED: {e}")
        return None, 0

def try_eia_urllib():
    """EIA API v2 with DEMO_KEY."""
    url = (
        "https://api.eia.gov/v2/petroleum/pri/spt/data/"
        "?api_key=DEMO_KEY&frequency=daily&data[0]=value"
        "&facets[series][]=RWTC&start=2007-01-01"
        "&sort[0][column]=period&sort[0][direction]=asc&length=5000"
    )
    print(f"Trying EIA API: {url}")
    try:
        content = fetch_url(url, timeout=45)
        data = json.loads(content)
        rows_raw = data["response"]["data"]
        rows = [(r["period"], r["value"]) for r in rows_raw]
        out = os.path.join(DATA_DIR, "wti_eia.csv")
        with open(out, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["Date", "Price"])
            writer.writerows(rows)
        print(f"  Got {len(rows)} rows. First: {rows[0]}  Last: {rows[-1]}")
        return out, len(rows)
    except Exception as e:
        print(f"  FAILED: {e}")
        return None, 0

if __name__ == "__main__":
    best_file, best_count = None, 0
    for fn in [try_github_datasets, try_fred_urllib, try_yahoo_urllib, try_eia_urllib]:
        f, n = fn()
        if f and n > best_count:
            best_file, best_count = f, n
        if best_count > 3000:
            break
    if best_file:
        print(f"\n=== Best data source: {best_file} ({best_count} rows) ===")
    else:
        print("\n=== ALL SOURCES FAILED - manual download required ===")
