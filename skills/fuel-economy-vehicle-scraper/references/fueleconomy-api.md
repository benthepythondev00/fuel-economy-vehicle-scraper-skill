# FuelEconomy.gov vehicle API notes

The Actor reads the public FuelEconomy.gov vehicle web service. No API key, login, cookie or proxy is needed.

## Endpoints used by the Actor

### 1. Menu options

```text
GET https://www.fueleconomy.gov/ws/rest/vehicle/menu/options?year=2024&make=Toyota&model=Camry
Accept: application/json
```

Purpose: return one menu item per vehicle configuration for an exact year, make and model. Each item carries:

- `text`: configuration label such as `Auto (S8), 6 cyl, 3.5 L`, mapped to `configuration`.
- `value`: FuelEconomy.gov vehicle ID such as `47085`, mapped to `vehicle_id`.

The JSON body wraps the items under `menuItem`. A single option may arrive as one object instead of an array; the Actor wraps it into a list.

### 2. Vehicle detail

```text
GET https://www.fueleconomy.gov/ws/rest/vehicle/47085
Accept: application/json
```

Purpose: return the full EPA record for one vehicle ID. The Actor maps these keys:

| Upstream key | Row field |
| --- | --- |
| `year` | `year` |
| `make` | `make` |
| `model` | `model` |
| `VClass` | `vehicle_class` |
| `drive` | `drive` |
| `trany` | `transmission` |
| `fuelType1` (fallback `fuelType`) | `fuel_type` |
| `city08` | `city_mpg` |
| `highway08` | `highway_mpg` |
| `comb08` | `combined_mpg` |
| `fuelCost08` | `annual_fuel_cost` |
| `co2TailpipeGpm` | `co2_grams_per_mile` |
| `ghgScore` | `greenhouse_gas_score` |
| `feScore` | `fuel_economy_score` |

### 3. Vehicle page URL

The Actor computes a human-readable page URL instead of returning it from the API:

```text
https://www.fueleconomy.gov/feg/Find.do?action=sbs&id=<vehicle_id>
```

## Availability and maintenance

- FuelEconomy.gov is a U.S. Department of Energy and EPA service for standardized US vehicle fuel economy and emissions data.
- On 2026-12-16 the menu endpoint answered HTTP 503 with an HTML maintenance page (`Site Down for Maintenance`). The Actor retries transient statuses including 503 and then fails with its no-matching-rows error.
- The maintenance page is HTML, not JSON, so do not parse it as an API response. Check the run status and retry later.
- The Actor's four retry attempts with backoff are short. A longer outage fails the run; schedule checks or rerun later rather than assuming a vehicle does not exist.

## Reuse notes

- Fuel economy and emissions values describe one configuration (year, make, model, engine, transmission), not every trim or option package of a model.
- MPG values are EPA test-cycle estimates. Real-world values vary with driving, weather, load and maintenance.
- Keep `vehicle_id` as the stable key. Compare rows for the same `vehicle_id` across dates, and keep the collection date or run ID because `annual_fuel_cost` changes when EPA updates its fuel price assumptions.
- Join `vehicle_id` with other vehicle datasets (for example salvage auction rows or VIN decodes) only after matching the exact year, make and model, since IDs are assigned per configuration.
- Respect the source's terms and attribution when redistributing rows. Link back to the `vehicle_url` for each vehicle.

## Related Apify Actors

- [NHTSA Safety Ratings Scraper](https://apify.com/benthepythondev/nhtsa-safety-ratings-scraper)
- [NHTSA VIN Decoder](https://apify.com/benthepythondev/nhtsa-vin-decoder)
- [IAAI Vehicle Scraper](https://apify.com/benthepythondev/iaai-vehicle-scraper)
- [Vehicle Recalls Intelligence](https://apify.com/benthepythondev/vehicle-recalls-intelligence)
