"""
explore_sarb.py - Step 1 discovery script for SARB Market Monitor.

Run this on YOUR machine (not in Fabric yet). It calls a few SARB web API
endpoints, saves each raw response as a timestamped JSON file (this is your
"bronze" layer pattern), and prints the structure so you can see which
fields and timeseries codes exist.

Usage:
    pip install requests
    python explore_sarb.py

Note: written against the endpoint list on
https://custom.resbank.co.za/SarbWebApi/Help - the exact JSON shape is not
confirmed, so the script prints what it finds rather than assuming it.
"""

import json
from datetime import datetime, timezone
from pathlib import Path

import requests

BASE = "https://custom.resbank.co.za/SarbWebApi"
OUT = Path("data/bronze/sarb")
OUT.mkdir(parents=True, exist_ok=True)

ENDPOINTS = {
    "home_page_rates": "WebIndicators/HomePageRates",
    "current_market_rates": "WebIndicators/CurrentMarketRates",
    "fx_daily_history": "WebIndicators/HistoricalExchangeRatesDaily",
    "fx_monthly_history": "WebIndicators/HistoricalExchangeRatesMonthly",
    # Candidate sources for commodity prices (gold, platinum, ...): inspect the output.
    "international_graph_1": "WebIndicators/ReleaseOfSelectedData/InternationalEconomicsGraphs/1",
    "international_graph_2": "WebIndicators/ReleaseOfSelectedData/InternationalEconomicsGraphs/2",
    "international_graph_3": "WebIndicators/ReleaseOfSelectedData/InternationalEconomicsGraphs/3",
    "other_indicators": "WebIndicators/OtherIndicators",
}


def describe(obj, indent=0, max_items=3):
    """Print a compact view of a JSON structure."""
    pad = "  " * indent
    if isinstance(obj, dict):
        for k, v in list(obj.items())[:15]:
            kind = type(v).__name__
            print(f"{pad}{k}: <{kind}>")
            if isinstance(v, (dict, list)):
                describe(v, indent + 1, max_items)
    elif isinstance(obj, list):
        print(f"{pad}list of {len(obj)} items; first {min(max_items, len(obj))}:")
        for item in obj[:max_items]:
            if isinstance(item, (dict, list)):
                describe(item, indent + 1, max_items)
            else:
                print(f"{pad}  {item!r}")


def fetch(name, path):
    url = f"{BASE}/{path}"
    print(f"\n=== {name} ===\nGET {url}")
    resp = requests.get(url, timeout=60, headers={"Accept": "application/json"})
    print("status:", resp.status_code)
    resp.raise_for_status()
    data = resp.json()

    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    file_path = OUT / f"{name}_{stamp}.json"
    file_path.write_text(json.dumps(data, indent=2), encoding="utf-8")
    print("saved:", file_path)
    describe(data)
    return data


if __name__ == "__main__":
    for name, path in ENDPOINTS.items():
        try:
            fetch(name, path)
        except Exception as exc:  # keep going so one failure doesn't hide the rest
            print(f"FAILED {name}: {exc}")

    print(
        "\nNext: look in home_page_rates for the CPI timeseries code and in "
        "fx_daily_history for the USD/ZAR code, then test:\n"
        f"  {BASE}/WebIndicators/Shared/GetTimeseriesObservations/"
        "{timeseriesCode}/{startDate}/{endDate}"
    )
