# Output fields

Each row has 18 fields. Missing values from the detail record are returned as `null` through the Actor's `as_number` and `clean` helpers. The row does not include a `scraped_at` timestamp.

| Field | Type | Meaning | Example |
| --- | --- | --- | --- |
| `vehicle_id` | string | FuelEconomy.gov vehicle ID from the menu option `value` | `"47085"` |
| `year` | integer or null | Model year from the detail record (`year`) | `2024` |
| `make` | string or null | Manufacturer from the detail record (`make`) | `"Toyota"` |
| `model` | string or null | Model name from the detail record (`model`) | `"Camry"` |
| `configuration` | string or null | Configuration label from the menu option `text` (engine, cylinders, displacement and transmission code) | `"Auto (S8), 6 cyl, 3.5 L"` |
| `vehicle_class` | string or null | EPA vehicle class (`VClass`) | `"Midsize Cars"` |
| `drive` | string or null | Drive type (`drive`) | `"Front-Wheel Drive"` |
| `transmission` | string or null | Transmission description (`trany`) | `"Automatic (S8)"` |
| `fuel_type` | string or null | Primary fuel type (`fuelType1`, fallback `fuelType`) | `"Regular Gasoline"` |
| `city_mpg` | integer or null | EPA city MPG (`city08`) | `22` |
| `highway_mpg` | integer or null | EPA highway MPG (`highway08`) | `33` |
| `combined_mpg` | integer or null | EPA combined MPG (`comb08`) | `26` |
| `annual_fuel_cost` | integer or null | EPA estimated annual fuel cost in USD (`fuelCost08`) | `2200` |
| `co2_grams_per_mile` | number or null | Tailpipe CO2 grams per mile (`co2TailpipeGpm`) | `338` |
| `greenhouse_gas_score` | integer or null | EPA greenhouse gas score (`ghgScore`) | `5` |
| `fuel_economy_score` | integer or null | EPA fuel economy score (`feScore`) | `5` |
| `vehicle_url` | string or null | FuelEconomy.gov comparison page for the vehicle ID | `"https://www.fueleconomy.gov/feg/Find.do?action=sbs&id=47085"` |
| `source` | string | Constant source label | `"fuel_economy_gov"` |

## Types and quirks

- `vehicle_id` is a string, even though the ID looks numeric. Use it as a string key when joining rows across runs.
- `greenhouse_gas_score` and `fuel_economy_score` are numeric values from the source record. The Actor README table labels them as text, but the live row returns integers such as `5`. Treat them as numbers or null.
- `co2_grams_per_mile` can be a decimal number for some vehicles. `as_number` returns an integer when the source value is a whole number and a float otherwise.
- `annual_fuel_cost` is an EPA estimate and changes when the source updates fuel price assumptions. It is not a fixed property of the vehicle.
- `fuel_type` only uses the first fuel type (`fuelType1`). Secondary fuel types and other upstream fields are dropped.
- `configuration` comes from the menu option, not from the detail record. Two rows for one model differ in `configuration` and `vehicle_id` when they are different engine or transmission combinations.

## Live sample row (2026-11-24)

Fetched from dataset `blqoj9gR0k0PwjPg7` of run `AgvKxg1g9Z5TGcrIY` (build 1.0.4) for input `{"year":2024,"make":"Toyota","model":"Camry","maxResults":3}`:

```json
{
  "vehicle_id": "47085",
  "year": 2024,
  "make": "Toyota",
  "model": "Camry",
  "configuration": "Auto (S8), 6 cyl, 3.5 L",
  "vehicle_class": "Midsize Cars",
  "drive": "Front-Wheel Drive",
  "transmission": "Automatic (S8)",
  "fuel_type": "Regular Gasoline",
  "city_mpg": 22,
  "highway_mpg": 33,
  "combined_mpg": 26,
  "annual_fuel_cost": 2200,
  "co2_grams_per_mile": 338,
  "greenhouse_gas_score": 5,
  "fuel_economy_score": 5,
  "vehicle_url": "https://www.fueleconomy.gov/feg/Find.do?action=sbs&id=47085",
  "source": "fuel_economy_gov"
}
```

## Observed annual fuel cost history for vehicle `47085`

| Collection date | `annual_fuel_cost` | Evidence |
| --- | --- | --- |
| 2026-09-09 | 2350 | Prior observation recorded in `_marketing/coverage-guides/2026-09-11/vehicle-data-evidence.md` |
| 2026-09-11 | 2400 | Run `xadCKRKrfChnOdgAx`, dataset `918VLglca83A4Rmgb`, recorded in the same coverage guide |
| 2026-11-16 | 2300 | Run `Dq68VEK0ZHQ41Kgtq`, dataset `3xI2uEWK86912hFZm`, build 1.0.3 |
| 2026-11-24 | 2200 | Run `AgvKxg1g9Z5TGcrIY`, dataset `blqoj9gR0k0PwjPg7`, build 1.0.4 |

Every other field for vehicle `47085` matched across the November runs: 22 city MPG, 33 highway MPG, 26 combined MPG, 338 grams CO2 per mile, greenhouse gas score 5 and fuel economy score 5.

## Empty-run behavior

When no row is produced, the run fails with the message in `actor-inputs.md` and the dataset stays empty. A successful run with an empty dataset is not expected from this Actor.
