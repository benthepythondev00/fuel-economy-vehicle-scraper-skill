---
name: fuel-economy-vehicle-scraper
description: Look up FuelEconomy.gov vehicle configurations through the Fuel Economy Vehicle Scraper Apify Actor and return structured rows with vehicle ID, model year, make, model, configuration, vehicle class, drive, transmission, fuel type, city, highway and combined MPG, annual fuel cost, tailpipe CO2 grams per mile, greenhouse gas and fuel economy scores, and the official FuelEconomy.gov specification link. Use for MPG comparisons, emissions and fleet analysis, fuel cost lookups, vehicle catalogue enrichment, hybrid and electric vehicle research, and EPA fuel economy datasets.
---

# Fuel Economy Vehicle Scraper

## What this skill does

Fuel Economy Vehicle Scraper reads the public [FuelEconomy.gov vehicle API](https://www.fueleconomy.gov/ws/rest/vehicle/menu/options) through the [Fuel Economy Vehicle Scraper Apify Actor](https://apify.com/benthepythondev/fuel-economy-vehicle-scraper) and returns one structured JSON row per matching vehicle configuration. Each row carries `vehicle_id`, year, make, model, configuration, vehicle class, drive, transmission, fuel type, city, highway and combined MPG, annual fuel cost, CO2 grams per mile, greenhouse gas and fuel economy scores, a FuelEconomy.gov page URL, source and no timestamp field.

Use it when a task asks for EPA fuel economy, MPG by year/make/model, annual fuel cost estimates, CO2 or green scores, fleet comparisons or a clean vehicle catalogue in JSON, CSV or Excel. The data covers US market vehicles listed by FuelEconomy.gov. It does not return trims, prices, VIN decodes, safety ratings or recalls. One input describes one year, make and model combination and returns the configurations FuelEconomy.gov lists for it, up to `maxResults`.

Read the verified limits below before relying on a bulk export or comparing rows collected on different dates.

## Output fields

| Field | Type | Meaning | Example |
| --- | --- | --- | --- |
| `vehicle_id` | string | FuelEconomy.gov vehicle ID | `"47085"` |
| `year` | integer or null | Model year | `2024` |
| `make` | string or null | Manufacturer | `"Toyota"` |
| `model` | string or null | Model name | `"Camry"` |
| `configuration` | string or null | Engine, cylinders, displacement and transmission label | `"Auto (S8), 6 cyl, 3.5 L"` |
| `vehicle_class` | string or null | EPA vehicle class | `"Midsize Cars"` |
| `drive` | string or null | Drive type | `"Front-Wheel Drive"` |
| `transmission` | string or null | Transmission description | `"Automatic (S8)"` |
| `fuel_type` | string or null | Primary fuel type | `"Regular Gasoline"` |
| `city_mpg` | integer or null | EPA city MPG | `22` |
| `highway_mpg` | integer or null | EPA highway MPG | `33` |
| `combined_mpg` | integer or null | EPA combined MPG | `26` |
| `annual_fuel_cost` | integer or null | EPA estimated annual fuel cost in USD | `2200` |
| `co2_grams_per_mile` | number or null | Tailpipe CO2 grams per mile | `338` |
| `greenhouse_gas_score` | integer or null | EPA greenhouse gas score | `5` |
| `fuel_economy_score` | integer or null | EPA fuel economy score | `5` |
| `vehicle_url` | string or null | FuelEconomy.gov comparison page | `"https://www.fueleconomy.gov/feg/Find.do?action=sbs&id=47085"` |
| `source` | string | Always `fuel_economy_gov` | `"fuel_economy_gov"` |

Missing source values come back as `null`. Full upstream field mapping and the observed cost history are in [references/output-fields.md](references/output-fields.md).

## Setup

1. Get an Apify API token from [Apify Console](https://console.apify.com/account/integrations) and export it as `APIFY_TOKEN`, or sign in with the Apify CLI (`apify login`).
2. Install this skill:

```bash
npx skills add benthepythondev00/fuel-economy-vehicle-scraper-skill --skill fuel-economy-vehicle-scraper -y
```

3. Or connect to the Actor directly through the Apify MCP server:

`https://mcp.apify.com/?tools=benthepythondev/fuel-economy-vehicle-scraper`

## Cost rule

The Actor charges `$0.002` per row pushed to the dataset on the Apify Free plan (`$2.00` per 1,000 results) plus a `$0.00005` one-time Actor Start event at the default 512 MB memory. Paid plans pay less per row: `$0.0018` on Bronze, `$0.0017` on Silver, `$0.0016` on Gold, `$0.0015` on Platinum and `$0.0014` on Diamond, with start events from `$0.000045` down to `$0.000035`. The Store page shows the lowest plan price, from `$1.60` per 1,000 results.

Only rows actually pushed are billed, not rows requested. The worst-case Free plan cost for one call is `maxResults * $0.002 + $0.00005`: `$0.00605` for `maxResults: 3`, `$0.02005` for 10, `$0.20005` for 100. The default 2024 Toyota Camry call returned 1 row and cost about `$0.00205`. State the worst-case estimate before the first paid run and cap the call with `maxTotalChargeUsd`. The bundled script computes the cap automatically and accepts `--max-charge-usd`.

## Verified input limits and traps

These behaviors were checked against the live Actor builds, live datasets and the FuelEconomy.gov endpoint on 2026-12-16:

1. `annual_fuel_cost` moves between collections. The same vehicle ID `47085` (2024 Toyota Camry) returned `2350` on 2026-09-09, `2400` on 2026-09-11, `2300` on 2026-11-16 and `2200` on 2026-11-24. MPG, CO2 and scores stayed identical across the November runs. Store the run or dataset ID and collection date with every export.
2. One menu option can yield one row even when `maxResults` is higher. The default input `{"year":2024,"make":"Toyota","model":"Camry","maxResults":3}` returned 1 row on builds 1.0.3 and 1.0.4. Rows are bounded by the menu options FuelEconomy.gov returns for that year, make and model, not by `maxResults` alone.
3. `maxResults` is clamped to 1 to 1000 by the Actor and applied to the FuelEconomy.gov menu list before detail lookups. The schema allows 1 to 1000 with default 3. A larger value returns every configuration when fewer exist and does not multiply charges past the rows pushed.
4. Empty values silently fall back. Empty `make` becomes `"Toyota"`, empty `model` becomes `"Camry"`, and missing `year` or `0` becomes `2024`. Always send all four keys explicitly.
5. A run with no menu options or with every detail lookup failing ends with `FuelEconomy.gov vehicle API returned no matching rows. Check the input and source availability, then try again.` No row is pushed, and the start event is still billed.
6. FuelEconomy.gov can go down for maintenance and answer HTTP 503 with an HTML maintenance page. This was observed live on 2026-12-16. The Actor retries transient statuses up to 4 attempts with backoff and then fails with the no-matching-rows error. Do not read a maintenance failure as zero matching vehicles.
7. There is no `scraped_at` field in the row. Record the Apify run start or finish time, or your own collection timestamp, when freshness matters.
8. `fuel_type` maps only the primary fuel type (`fuelType1`, fallback `fuelType`). Secondary fuel types, trim names and other upstream fields are dropped. `vehicle_id` is a string, so join on it as text.

## Quick start with the bundled script

The script uses only the Python standard library.

```bash
export APIFY_TOKEN=...
python3 skills/fuel-economy-vehicle-scraper/scripts/query_fuel_economy.py \
  --year 2024 --make Toyota --model Camry --max-results 3
```

Preview the request and cost cap without spending:

```bash
python3 skills/fuel-economy-vehicle-scraper/scripts/query_fuel_economy.py \
  --year 2024 --make Toyota --model Camry --max-results 3 --dry-run
```

Filter returned rows locally without another paid call:

```bash
python3 skills/fuel-economy-vehicle-scraper/scripts/query_fuel_economy.py \
  --year 2024 --make Toyota --model Camry --max-results 10 \
  --fuel-type gasoline --min-combined-mpg 25 --max-annual-fuel-cost 2500
```

Useful flags: `--year` (1984 to 2030, default 2024), `--make` (default `Toyota`), `--model` (default `Camry`), `--max-results` (1 to 1000, default 3), `--fuel-type`, `--drive`, `--min-combined-mpg`, `--max-annual-fuel-cost`, `--min-green-score`, `--max-charge-usd`, `--timeout 300`, `--output rows.json`, `--token ...`. Run `--help` for the full list. Local filters only inspect the rows returned by the paid call and do not fetch more configurations.

## Actor inputs

The Actor reads four optional keys (see [references/actor-inputs.md](references/actor-inputs.md)):

| Key | Type | Default | Notes |
| --- | --- | --- | --- |
| `year` | integer | `2024` | Schema bounds 1984 to 2030; missing or `0` falls back to `2024` |
| `make` | string | `"Toyota"` | Passed to FuelEconomy.gov as given; empty falls back to `"Toyota"` |
| `model` | string | `"Camry"` | Passed to FuelEconomy.gov as given; empty falls back to `"Camry"` |
| `maxResults` | integer | `3` | Clamped to 1 to 1000; slices the FuelEconomy.gov menu options |

Direct synchronous API example:

```bash
curl -sS -X POST \
  "https://api.apify.com/v2/acts/benthepythondev~fuel-economy-vehicle-scraper/run-sync-get-dataset-items?timeout=300&maxTotalChargeUsd=0.00605" \
  -H "Authorization: Bearer $APIFY_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"year":2024,"make":"Toyota","model":"Camry","maxResults":3}'
```

The `maxTotalChargeUsd` cap goes in the URL query string, never in the JSON body. See [references/fueleconomy-api.md](references/fueleconomy-api.md) for the source endpoints, upstream field mapping and maintenance behavior.

## Workflow

1. Pick one exact year, make and model as FuelEconomy.gov spells it. Check the spelling against FuelEconomy.gov when unsure; the Actor does not fuzzy match names.
2. Run with `--dry-run`, state the worst-case cost (`maxResults * $0.002 + $0.00005` on Free), then run with the cap set.
3. Read the rows and apply local filters for fuel type, drive, minimum combined MPG, maximum annual fuel cost or minimum green score.
4. Keep `vehicle_id` for joins and deduplication, `vehicle_url` for traceability, and the run or dataset ID next to any saved export.
5. For monitoring, save an Apify Task with the same input and compare rows by `vehicle_id` across runs. Expect `annual_fuel_cost` to change when EPA updates fuel price assumptions.
6. If a run fails with the no-matching-rows error, check the run log for HTTP 503 maintenance before changing the input. For more configurations than one call returns, run again for other models or years.

## References

- [references/actor-inputs.md](references/actor-inputs.md): input keys, fallbacks, FuelEconomy request flow, retries, verified limits, errors and cost.
- [references/output-fields.md](references/output-fields.md): all 18 output fields with upstream keys, types, live sample row and observed cost history.
- [references/fueleconomy-api.md](references/fueleconomy-api.md): FuelEconomy.gov endpoints, upstream mapping, maintenance behavior and reuse notes.
- [examples/input-camry.json](examples/input-camry.json): runnable Actor input.
- [examples/real-sample-output.json](examples/real-sample-output.json): the row returned by a live Actor run on 2026-11-24.

## Attribution

Built by Ben ([benthepythondev on Apify](https://apify.com/benthepythondev)). Live Actor, pricing and input schema: [Fuel Economy Vehicle Scraper - MPG and Emissions on Apify](https://apify.com/benthepythondev/fuel-economy-vehicle-scraper). Related Apify Actors: [NHTSA Safety Ratings Scraper](https://apify.com/benthepythondev/nhtsa-safety-ratings-scraper), [NHTSA VIN Decoder](https://apify.com/benthepythondev/nhtsa-vin-decoder), [IAAI Vehicle Scraper](https://apify.com/benthepythondev/iaai-vehicle-scraper), [Vehicle Recalls Intelligence](https://apify.com/benthepythondev/vehicle-recalls-intelligence).
