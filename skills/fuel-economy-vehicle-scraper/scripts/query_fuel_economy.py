#!/usr/bin/env python3
"""Run the Fuel Economy Vehicle Scraper Apify Actor from the command line.

Standard library only. Prints vehicle rows as JSON. Use --dry-run to see the
exact request and cost cap without making a paid call. The optional local
filters (--fuel-type, --drive, --min-combined-mpg, --max-annual-fuel-cost,
--min-green-score) filter the rows returned by the Actor and do not increase
the charge or fetch more configurations.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request

ACTOR = "benthepythondev~fuel-economy-vehicle-scraper"
API_BASE = "https://api.apify.com/v2"
PRICE_PER_RESULT_USD = 0.002
START_PRICE_USD = 0.00005
MIN_YEAR = 1984
MAX_YEAR = 2030
MIN_RESULTS = 1
MAX_RESULTS_LIMIT = 1000


def build_payload(args: argparse.Namespace) -> dict:
    year = args.year
    if not isinstance(year, int) or not MIN_YEAR <= year <= MAX_YEAR:
        raise ValueError(f"--year must be an integer between {MIN_YEAR} and {MAX_YEAR}")
    make = (args.make or "").strip()
    if not make:
        raise ValueError("--make must be non-empty; an empty make falls back to 'Toyota' in the Actor")
    model = (args.model or "").strip()
    if not model:
        raise ValueError("--model must be non-empty; an empty model falls back to 'Camry' in the Actor")
    if not MIN_RESULTS <= args.max_results <= MAX_RESULTS_LIMIT:
        raise ValueError(f"--max-results must be between {MIN_RESULTS} and {MAX_RESULTS_LIMIT}")
    return {"year": year, "make": make, "model": model, "maxResults": args.max_results}


def cost_cap(payload: dict, max_charge_usd: float | None) -> float:
    if max_charge_usd is not None:
        if max_charge_usd <= 0:
            raise ValueError("--max-charge-usd must be greater than 0")
        return round(max_charge_usd, 5)
    estimate = payload["maxResults"] * PRICE_PER_RESULT_USD + START_PRICE_USD
    return round(max(START_PRICE_USD, estimate), 5)


def _contains(value, wanted: str) -> bool:
    return wanted in str(value or "").lower()


def local_filters(
    rows: list,
    fuel_type: str = "",
    drive: str = "",
    min_combined_mpg: float | None = None,
    max_annual_fuel_cost: float | None = None,
    min_green_score: float | None = None,
) -> list:
    wanted_fuel = (fuel_type or "").strip().lower()
    wanted_drive = (drive or "").strip().lower()
    kept = []
    for row in rows:
        if wanted_fuel and not _contains(row.get("fuel_type"), wanted_fuel):
            continue
        if wanted_drive and not _contains(row.get("drive"), wanted_drive):
            continue
        if min_combined_mpg is not None:
            value = row.get("combined_mpg")
            if not isinstance(value, (int, float)) or value < min_combined_mpg:
                continue
        if max_annual_fuel_cost is not None:
            value = row.get("annual_fuel_cost")
            if not isinstance(value, (int, float)) or value > max_annual_fuel_cost:
                continue
        if min_green_score is not None:
            value = row.get("greenhouse_gas_score")
            if not isinstance(value, (int, float)) or value < min_green_score:
                continue
        kept.append(row)
    return kept


def run_request(payload: dict, cap: float, timeout: int, token: str,
                base: str = API_BASE) -> list:
    query = urllib.parse.urlencode({"timeout": timeout, "maxTotalChargeUsd": cap})
    url = f"{base}/acts/{ACTOR}/run-sync-get-dataset-items?{query}"
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        method="POST",
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "fuel-economy-vehicle-scraper-skill/1.0",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout + 30) as resp:
            body = resp.read().decode("utf-8")
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")[:600]
        raise RuntimeError(f"Apify API HTTP {exc.code}: {detail}") from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f"Apify API request failed: {exc.reason}") from exc
    data = json.loads(body) if body.strip() else []
    if not isinstance(data, list):
        raise RuntimeError(f"unexpected Apify response: {body[:400]}")
    return data


def parse_args(argv: list[str]) -> argparse.Namespace:
    p = argparse.ArgumentParser(
        description="Run the Fuel Economy Vehicle Scraper Apify Actor and print JSON vehicle rows.",
        epilog=(
            "Cost: $0.002 per row saved plus a $0.00005 Actor Start event on the Apify Free "
            "plan at 512 MB. The worst-case cap is maxResults * $0.002 + $0.00005. Rows are "
            "capped by the FuelEconomy.gov menu options for the year, make and model, so a "
            "higher maxResults does not always return more rows. A run with zero rows fails "
            "and still bills the start event. FuelEconomy.gov can answer HTTP 503 during "
            "maintenance and the Actor then fails after retries."
        ),
    )
    p.add_argument("--year", type=int, default=2024,
                   help="Model year, 1984 to 2030 (default 2024).")
    p.add_argument("--make", default="Toyota",
                   help="Vehicle manufacturer exactly as FuelEconomy.gov lists it (default Toyota).")
    p.add_argument("--model", default="Camry",
                   help="Vehicle model exactly as FuelEconomy.gov lists it (default Camry).")
    p.add_argument("--max-results", type=int, default=3,
                   help="Maximum menu options to resolve (1-1000, default 3).")
    p.add_argument("--fuel-type", default="",
                   help="Local filter: keep rows whose fuel_type contains this text, e.g. 'gasoline' or 'electricity'.")
    p.add_argument("--drive", default="",
                   help="Local filter: keep rows whose drive contains this text, e.g. 'front' or 'all-wheel'.")
    p.add_argument("--min-combined-mpg", type=float, default=None,
                   help="Local filter: keep rows whose combined_mpg is at least this value.")
    p.add_argument("--max-annual-fuel-cost", type=float, default=None,
                   help="Local filter: keep rows whose annual_fuel_cost is at most this value.")
    p.add_argument("--min-green-score", type=float, default=None,
                   help="Local filter: keep rows whose greenhouse_gas_score is at least this value.")
    p.add_argument("--max-charge-usd", type=float,
                   help="Explicit maxTotalChargeUsd cap. Default is maxResults * $0.002 + $0.00005.")
    p.add_argument("--timeout", type=int, default=300,
                   help="Apify run timeout in seconds (default 300).")
    p.add_argument("--token", default=None,
                   help="Apify API token. Defaults to the APIFY_TOKEN environment variable.")
    p.add_argument("--dry-run", action="store_true",
                   help="Print the request body and cost cap without calling Apify.")
    p.add_argument("--output", default=None,
                   help="Write the returned JSON rows to this file.")
    return p.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(sys.argv[1:] if argv is None else argv)
    try:
        payload = build_payload(args)
        estimate = round(payload["maxResults"] * PRICE_PER_RESULT_USD + START_PRICE_USD, 5)
        cap = cost_cap(payload, args.max_charge_usd)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    if args.dry_run:
        print(json.dumps({
            "dry_run": True,
            "actor": ACTOR,
            "body": payload,
            "max_total_charge_usd": cap,
            "estimated_cost_usd": estimate,
            "local_filters": {
                "fuel_type": (args.fuel_type or "").strip(),
                "drive": (args.drive or "").strip(),
                "min_combined_mpg": args.min_combined_mpg,
                "max_annual_fuel_cost": args.max_annual_fuel_cost,
                "min_green_score": args.min_green_score,
            },
            "note": (
                "Local filters run after the paid Actor call and do not add cost. "
                "Billing counts rows pushed, not maxResults: the cap shown is the worst case. "
                "Rows are bounded by the FuelEconomy.gov menu options for the year, make and "
                "model, so maxResults does not guarantee that many rows. A run with zero rows "
                "fails without pushing a row and still bills the start event. FuelEconomy.gov "
                "may answer HTTP 503 during maintenance and the Actor fails after retries."
            ),
        }, indent=2))
        return 0

    token = args.token or os.environ.get("APIFY_TOKEN")
    if not token:
        print("error: set APIFY_TOKEN or pass --token", file=sys.stderr)
        return 2
    try:
        rows = run_request(payload, cap, args.timeout, token)
    except RuntimeError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    rows = local_filters(
        rows,
        args.fuel_type,
        args.drive,
        args.min_combined_mpg,
        args.max_annual_fuel_cost,
        args.min_green_score,
    )
    text = json.dumps(rows, indent=2, ensure_ascii=False)
    if args.output:
        with open(args.output, "w", encoding="utf-8") as fh:
            fh.write(text + "\n")
        print(f"wrote {len(rows)} rows to {args.output}", file=sys.stderr)
    else:
        print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
