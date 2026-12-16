# Fuel Economy Vehicle Scraper: Agent Skill (SKILL.md) for coding agents

Fuel Economy Vehicle Scraper is an Apify Actor that reads the public FuelEconomy.gov vehicle API and returns one structured row per matching vehicle configuration with the vehicle ID, model year, make, model, configuration, vehicle class, drive, transmission, fuel type, city, highway and combined MPG, annual fuel cost, tailpipe CO2 grams per mile, greenhouse gas score, fuel economy score and the official FuelEconomy.gov specification link. This repository packages it as a portable agent skill (`skills/fuel-economy-vehicle-scraper/SKILL.md`) so Claude Code, Cursor, Codex, Gemini CLI and other agents that load Agent Skills can answer MPG, fuel cost and emissions questions without writing FuelEconomy.gov client code.

The skill teaches an agent when to use the Actor, which input keys it reads, what each paid run costs and how to cap it, and which behaviors were verified against live builds and datasets. The bundled Python script uses only the standard library, validates inputs, prints JSON rows, filters results locally by fuel type, drive, minimum combined MPG, maximum annual fuel cost or minimum green score, and can write them to a file.

## Install

```bash
npx skills add benthepythondev00/fuel-economy-vehicle-scraper-skill --skill fuel-economy-vehicle-scraper -y
```

Requires an Apify API token in `APIFY_TOKEN` (or the Apify CLI sign-in) for live runs. A dry run needs no token.

## Quick start

```bash
export APIFY_TOKEN=...
python3 skills/fuel-economy-vehicle-scraper/scripts/query_fuel_economy.py \
  --year 2024 --make Toyota --model Camry --max-results 3
```

Preview the exact request and cost cap without spending:

```bash
python3 skills/fuel-economy-vehicle-scraper/scripts/query_fuel_economy.py \
  --year 2024 --make Toyota --model Camry --max-results 3 --dry-run
```

Filter returned rows locally without extra Actor cost:

```bash
python3 skills/fuel-economy-vehicle-scraper/scripts/query_fuel_economy.py \
  --year 2024 --make Toyota --model Camry --max-results 10 \
  --fuel-type gasoline --min-combined-mpg 25 --max-annual-fuel-cost 2500
```

The Actor is billed at `$0.002` per row saved plus a `$0.00005` Actor Start event on the Apify Free plan at the default 512 MB memory (`$2.00` per 1,000 results; paid plans go lower, to `$0.0014` per row on Diamond). The worst-case cap for a call is `maxResults * $0.002 + $0.00005`; actual billing counts rows pushed. State the estimated cost before the first paid run and keep the `maxTotalChargeUsd` cap. A request with zero rows fails the run and pushes no row, and the start event is still billed.

## What is inside

| File | Contents |
| --- | --- |
| [skills/fuel-economy-vehicle-scraper/SKILL.md](skills/fuel-economy-vehicle-scraper/SKILL.md) | Skill instructions with YAML frontmatter (`name`, `description`) and progressive disclosure to references. |
| [skills/fuel-economy-vehicle-scraper/scripts/query_fuel_economy.py](skills/fuel-economy-vehicle-scraper/scripts/query_fuel_economy.py) | Standard-library CLI: validates year, make, model and row limit, estimates cost, enforces a charge cap, calls the Apify REST API, applies local filters and prints or saves JSON rows. |
| [skills/fuel-economy-vehicle-scraper/references/actor-inputs.md](skills/fuel-economy-vehicle-scraper/references/actor-inputs.md) | Actor input keys, fallbacks, FuelEconomy request flow, retries, verified limits, errors and cost. |
| [skills/fuel-economy-vehicle-scraper/references/output-fields.md](skills/fuel-economy-vehicle-scraper/references/output-fields.md) | Every output field with its upstream key, a live sample row and the observed annual fuel cost history. |
| [skills/fuel-economy-vehicle-scraper/references/fueleconomy-api.md](skills/fuel-economy-vehicle-scraper/references/fueleconomy-api.md) | FuelEconomy.gov endpoints, upstream mapping, maintenance behavior and reuse notes. |
| [skills/fuel-economy-vehicle-scraper/examples/real-sample-output.json](skills/fuel-economy-vehicle-scraper/examples/real-sample-output.json) | The row returned by a live Actor run on 2026-11-24. |
| [scripts/generate_snapshot.py](scripts/generate_snapshot.py) | Refreshes `data/actor.json` from the public Apify Store API and fails on drift with `--check`. |
| [tests/test_skill.py](tests/test_skill.py) | Offline checks for frontmatter, prose hygiene, documented limits, script validation, cost caps, local filters, dry-run CLI, snapshot consistency, sample rows and prohibited links. |

## Data source and limits

The Actor calls the FuelEconomy.gov vehicle menu endpoint (`https://www.fueleconomy.gov/ws/rest/vehicle/menu/options?year=...&make=...&model=...`) and then the vehicle detail endpoint (`https://www.fueleconomy.gov/ws/rest/vehicle/<vehicle_id>`). Neither needs an API key. The Actor runs with limited permissions and requests only dataset write access.

Behaviors worth knowing before you rely on a result:

- `annual_fuel_cost` changes between collections. The same vehicle ID `47085` (2024 Toyota Camry) returned 2350 on 2026-09-09, 2400 on 2026-09-11, 2300 on 2026-11-16 and 2200 on 2026-11-24, while its MPG, CO2 and scores stayed the same. Keep the run or dataset ID and collection date with every export.
- One menu option can yield one row even when `maxResults` is higher. The default input `{"year":2024,"make":"Toyota","model":"Camry","maxResults":3}` returned 1 row on builds 1.0.3 and 1.0.4.
- `maxResults` is clamped by the Actor to 1 to 1000 and slices the menu options before detail lookups. Billing counts rows pushed, so the worst-case cap is `maxResults * $0.002 + $0.00005`, not a fixed fee.
- Empty `make` becomes `"Toyota"`, empty `model` becomes `"Camry"`, and missing `year` or `0` becomes `2024`. Always send all four keys explicitly.
- A run with no menu options or with every detail lookup failing fails with `FuelEconomy.gov vehicle API returned no matching rows. Check the input and source availability, then try again.`, pushes no row and still bills the start event.
- FuelEconomy.gov can go down for maintenance and answer HTTP 503 with an HTML maintenance page. This was observed live on 2026-12-16. The Actor retries transient statuses and then fails with the no-matching-rows error.
- Rows have no `scraped_at` field and `fuel_type` only maps the primary fuel type. `vehicle_id` is a string.

## Verify locally

```bash
python3 -m unittest discover -s tests -v
python3 scripts/generate_snapshot.py --check
```

The test suite is offline. `generate_snapshot.py --check` calls the public Apify Store API and confirms the committed metadata still matches the live Actor.

## Attribution and live product

Built and maintained by Ben ([benthepythondev on Apify](https://apify.com/benthepythondev)). Run the Actor, read pricing, or connect it through MCP:

- Actor page: https://apify.com/benthepythondev/fuel-economy-vehicle-scraper
- MCP endpoint: https://mcp.apify.com/?tools=benthepythondev/fuel-economy-vehicle-scraper
- Markdown twin: https://apify.com/benthepythondev/fuel-economy-vehicle-scraper.md

Related Apify Actors: [NHTSA Safety Ratings Scraper](https://apify.com/benthepythondev/nhtsa-safety-ratings-scraper), [NHTSA VIN Decoder](https://apify.com/benthepythondev/nhtsa-vin-decoder), [IAAI Vehicle Scraper](https://apify.com/benthepythondev/iaai-vehicle-scraper), [Vehicle Recalls Intelligence](https://apify.com/benthepythondev/vehicle-recalls-intelligence).

## License

MIT for the skill package and scripts. Fuel economy and emissions data comes from FuelEconomy.gov, a U.S. Department of Energy and EPA service. Preserve the `vehicle_id` and `vehicle_url` attribution and review FuelEconomy.gov terms before redistributing bulk rows.
