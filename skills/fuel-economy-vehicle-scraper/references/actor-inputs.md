# Actor inputs and request mapping

The Actor reads four optional keys and maps them to the public FuelEconomy.gov vehicle API.

| Key | Type | Default | Schema bounds | Actual behavior |
| --- | --- | --- | --- | --- |
| `year` | integer | `2024` | 1984 to 2030 | Sent as the `year` query parameter. A missing value, `null` or `0` falls back to `2024` because the Actor uses `inp.get("year") or 2024`. |
| `make` | string | `"Toyota"` | none | Sent as the `make` query parameter after falling back to `"Toyota"` when empty, `null` or missing. |
| `model` | string | `"Camry"` | none | Sent as the `model` query parameter after falling back to `"Camry"` when empty, `null` or missing. |
| `maxResults` | integer | `3` | 1 to 1000 | Clamped to 1 to 1000 by the Actor (`max(1, min(1000, int(value)))`), then used as a slice on the returned menu option list. |

All four keys are optional in the input schema. There is no `required` list and no API key or login is needed for FuelEconomy.gov.

## Request flow

1. `GET https://www.fueleconomy.gov/ws/rest/vehicle/menu/options` with query parameters `year`, `make`, `model` and `Accept: application/json`.
2. The Actor reads the `menuItem` field from the JSON response. A single object is wrapped into a one-item list. Each item has a `text` label (configuration description) and a `value` (FuelEconomy.gov vehicle ID).
3. It slices the menu to the first `maxResults` items.
4. For each item it calls `GET https://www.fueleconomy.gov/ws/rest/vehicle/<vehicle_id>` with `Accept: application/json` and maps the detail record into the row fields listed in `output-fields.md`.

The request identity is `Mozilla/5.0 (compatible; benthepythondev Apify Actor; +https://apify.com/benthepythondev)`.

## Retries, failures and skips

- Each request is tried up to 4 times. Retryable HTTP statuses are 408, 425, 429, 500, 502, 503 and 504, plus network errors and timeouts. The wait between attempts is 2, 4, 6 and 8 seconds.
- A non-retryable HTTP status stops retrying that request immediately.
- A failed, undecodable or empty vehicle detail response is logged and skipped. If at least one other detail succeeds, the run still succeeds with the rows it found.
- If the menu is empty or every detail lookup fails, the run fails with:

```text
FuelEconomy.gov vehicle API returned no matching rows. Check the input and source availability, then try again.
```

No row is pushed in that case and the `apify-actor-start` event is still billed.

## Verified limits and quirks (checked 2026-12-16)

1. **`annual_fuel_cost` moves over time.** Vehicle ID `47085` (2024 Toyota Camry, Auto (S8), 6 cyl, 3.5 L) returned `annual_fuel_cost` values of 2350 on 2026-09-09, 2400 on 2026-09-11, 2300 on 2026-11-16 (dataset `3xI2uEWK86912hFZm`) and 2200 on 2026-11-24 (dataset `blqoj9gR0k0PwjPg7`). All other fields stayed the same. Always store the run or dataset ID and collection date beside an export.
2. **One menu option can produce one row even when `maxResults` is higher.** The default input `{"year":2024,"make":"Toyota","model":"Camry","maxResults":3}` returned 1 row on build 1.0.3 (run `Dq68VEK0ZHQ41Kgtq`) and build 1.0.4 (run `AgvKxg1g9Z5TGcrIY`). A high `maxResults` does not guarantee that many rows. Rows returned are capped by the number of menu options FuelEconomy.gov returns for that year, make and model.
3. **Empty values silently become defaults.** Because the Actor uses `or` fallbacks, an empty `make` string becomes `"Toyota"`, an empty `model` string becomes `"Camry"` and `year: 0` becomes `2024`. Send every key explicitly so a typo does not turn into a different vehicle query.
4. **Names are not fuzzy matched by the Actor.** `make` and `model` are passed through to FuelEconomy.gov as given. A spelling that does not match a FuelEconomy.gov menu entry yields no options, and the run fails with the no-matching-rows error after the retry loop. Use the make and model spelling that FuelEconomy.gov itself lists.
5. **FuelEconomy.gov maintenance is a real failure mode.** On 2026-12-16 the official endpoint `https://www.fueleconomy.gov/ws/rest/vehicle/menu/options?year=2024&make=Toyota&model=Camry` answered HTTP 503 with an HTML page titled `Site Down for Maintenance`. The Actor retries and then fails with the no-matching-rows error. Do not treat that failure as proof that a vehicle does not exist.
6. **`maxResults` is clamped, not rejected.** Values below 1 become 1 and values above 1000 become 1000 in the Actor code. The bundled CLI rejects values outside 1 to 1000 and years outside 1984 to 2030 before calling Apify, so mistakes cost nothing.
7. **Only the primary fuel type and no timestamp are returned.** `fuel_type` maps `fuelType1` (fallback `fuelType`), and the row has no `scraped_at` field. Record the run start or finish time yourself when freshness matters.

## Cost

The Actor uses pay-per-event pricing:

| Event | Free plan | Bronze | Silver | Gold | Platinum | Diamond |
| --- | --- | --- | --- | --- | --- | --- |
| `apify-actor-start` (once per run at default 512 MB) | `$0.00005` | `$0.000045` | `$0.0000425` | `$0.00004` | `$0.0000375` | `$0.000035` |
| `apify-default-dataset-item` (per row saved) | `$0.0020` | `$0.0018` | `$0.0017` | `$0.0016` | `$0.0015` | `$0.0014` |

Worst-case Free plan charge for a request is `maxResults * $0.002 + $0.00005`. The actual charge depends on how many rows are pushed. One row costs `$0.00205`, 10 rows cost about `$0.02005`, and 100 rows cost about `$0.20005` on the Free plan.

Pass the cap in the URL query string of the synchronous API call, never in the JSON body:

```bash
curl -sS -X POST \
  "https://api.apify.com/v2/acts/benthepythondev~fuel-economy-vehicle-scraper/run-sync-get-dataset-items?timeout=300&maxTotalChargeUsd=0.00605" \
  -H "Authorization: Bearer $APIFY_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"year":2024,"make":"Toyota","model":"Camry","maxResults":3}'
```
