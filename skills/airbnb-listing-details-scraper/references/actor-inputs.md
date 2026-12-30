# Actor inputs, runtime and live runs

Actor `benthepythondev/airbnb-listing-details-scraper` (id `Ep0Zx7cMLlwR1FN97`), live build `1.0.11` (`E7h2WDeoFq5GjO7vE`, finished `2026-12-20T04:24:20.105Z`). All facts checked live on 2026-12-30.

## Input schema

Seven optional keys from the live build definition:

| Key | Type | Default | Prefill | Bounds / editor | Notes |
| --- | --- | --- | --- | --- | --- |
| `startUrls` | array | `[{"url": "https://www.airbnb.com/rooms/22715002"}]` | same sample room | editor `requestListSources` | Room links or bare room ids. Duplicates are read once. |
| `includeCalendar` | boolean | `true` | none | none | Set `false` to skip the calendar call. |
| `calendarMonths` | integer | `12` | none | minimum `1`, maximum `12` | Months ahead from the current month. |
| `includeBusinessDetails` | boolean | `false` | none | none | Opt-in EU residential proxy read for business host trader details. |
| `currency` | string | `"USD"` | none | editor `textfield` | Three-letter code passed to Airbnb. |
| `locale` | string | `"en"` | none | editor `textfield` | English only in practice; non-English codes land in `notRead`. |
| `proxyConfiguration` | object | `{"useApifyProxy": false}` | none | editor `proxy` | Proxy off by default. |

No key is required by the schema, and `startUrls` carries a default sample room. Always send all seven keys explicitly from code so the schema defaults cannot add a hidden room or proxy route. The live build allows 256 to 1024 MB (`minMemoryMbytes` 256, `maxMemoryMbytes` 1024); default run options are memory 256 MB and timeout 3600 seconds.

## Room id parsing and validation

`room_id(value)` accepts:

- a bare numeric id such as `22715002`;
- a URL matching `airbnb.<letters or dots>/rooms/<digits>`, including country domains such as `airbnb.de` or `airbnb.co.uk`;
- a plus listing URL matching `airbnb.<letters or dots>/rooms/plus/<digits>`;
- a request-list object `{"url": "..."}` as stored in `startUrls`.

Query parameters are ignored. Search page links such as `https://www.airbnb.com/s/Lisbon/homes` do not match and are appended to the invalid list. If no valid room id remains, the Actor raises `ValueError("Add at least one Airbnb room URL (https://www.airbnb.com/rooms/<id>) or room id to startUrls.")` and the run fails. A direct live run with only the search URL (`dcYDxeRNytoCesEOl`) ended `FAILED`; the sync endpoint answered HTTP 400 `run-failed`, `chargedEventCounts` was `{"apify-actor-start": 1, "listing": 0}`, and no OUTPUT record was written.

Input normalization in `read_input`:

- `includeCalendar` is `true` unless the raw value is exactly `false`;
- `includeBusinessDetails` is `true` only when the raw value is exactly `true`;
- `calendarMonths` is clamped to 1 through 12 (`0` and non-numeric fall back to 12);
- `currency` is upper-cased and defaults to `USD`;
- `locale` defaults to `en`.

## Fetch, dedupe, concurrency and progress

- Room pages are requested from `https://www.airbnb.com/rooms/<rid>` with `locale` and `currency` query parameters and a desktop Chrome user agent.
- Each GET is retried up to 4 times on HTTP 429, 500, 502, 503 or 504 and on `httpx` transport errors, sleeping 2, 4, 6 and 8 seconds between attempts. Per-request timeout is 45 seconds.
- Rooms are read 3 at a time (`asyncio.gather` over slices of 3). A room takes roughly 1 to 3 seconds; live runs of 1 to 2 rooms finished in 2.2 to 3.8 seconds.
- Progress is persisted in the default key-value store under `PROGRESS` (`done`, `failed`, `listings`). Rerunning with the same input skips already finished rooms and continues the rest. An aborted or migrating run stops before the next group of 3.
- The Actor reserves 75 seconds before the platform timeout (`STOP_RESERVE = 75`) to save progress and write OUTPUT. A run timeout below 76 seconds can stop before the first room with `stoppedBy: "time limit"`. The bundled CLI allows `--timeout` 90 to 300 seconds.
- Each saved row is checked with the charging manager before `push_data(row, charged_event_name="listing")`. If the `maxTotalChargeUsd` cap would be exceeded, the loop stops with `stoppedBy: "spending limit"`.
- If zero rows were saved and every failure starts with `room page could not`, the Actor raises `RuntimeError("Airbnb did not answer for any room. Nothing was charged; try again in a few minutes.")` and the run fails. A 404 or 410 room page is recorded as `not found (removed, private or never existed)` and does not fail the run.

## Calendar call

When `includeCalendar` is on, the Actor calls the GraphQL operation `PdpAvailabilityCalendar` at `https://www.airbnb.com/api/v3/PdpAvailabilityCalendar/8f08e03c7bd16fcad3c92a3592c19a8b559a0d0855a84028d1163d4733ed9ade` with:

- header `x-airbnb-api-key` taken from the room page's `api_config` key (fallback public key `d306zoyjsyarp7ifhu67rjxn52tv0t20`);
- query parameters `operationName=PdpAvailabilityCalendar`, `locale`, `currency`, `variables={"request":{"count": calendarMonths,"listingId": "<rid>","month": <current month number>,"year": <current year>}}` and an `extensions` persistedQuery sha256Hash.

The parsed day list is filtered to dates on or after today. `calendarStatus` is `ok` when days exist, `empty` when the day list is empty and `unavailable` when the call fails (the row is still saved with `calendar: {}`). The loaded digest is fixed in the build; when Airbnb rotates it, runs report `calendarStatus: "unavailable"` instead of dropping the row.

## Business host details (EU proxy)

Airbnb shows the trader disclosure only to EU visitors. When `includeBusinessDetails` is true and the caller's own `proxyConfiguration` does not already exit in an EU country:

1. The Actor creates `ProxyConfiguration(groups=["RESIDENTIAL"], country_code="DE")`.
2. It tries up to 3 residential exits (`session_id` derived from the room id and attempt number), each with a 45 second timeout.
3. If all 3 fail, `eu_failed` increments and the room page is read directly without the disclosure.
4. If residential proxy cannot be created on the plan, the Actor logs a warning and reads rooms directly.

`hostType` is `business` when the disclosure HTML contains `as a business`, `individual` when it contains `as an individual`, otherwise null. `hostBusiness` keeps trader list fields except any key containing `address` (left out on purpose). `businessDetailsStatus`:

- `ok`: `hostType` was filled;
- `notShown`: the EU page answered without a trader disclosure;
- `unavailable`: the option was on but the EU route failed;
- `notRequested`: the option was off.

The OUTPUT record adds `businessDetailsRoute` when the option is on: `readViaEu`, `euRouteFailed` and `proxy` (`own input`, `residential DE` or `refused`). Live run `BvO2OUmY4BeIU5lgV` returned `{"readViaEu": 1, "euRouteFailed": 0, "proxy": "residential DE"}`.

## Live pricing and cost math

Effective pricing record checked live on 2026-12-30 (`PAY_PER_EVENT`, `startedAt` `2026-11-21T16:45:38.000Z`, `createdAt` `2026-11-07T15:45:38.578Z`):

| Plan | `listing` per saved row | `apify-actor-start` per GB, min 1 event |
| --- | ---: | ---: |
| FREE | `$0.0035` | `$0.00005` |
| BRONZE | `$0.003` | `$0.00005` |
| SILVER | `$0.0025` | `$0.00005` |
| GOLD | `$0.0018` | `$0.00005` |
| PLATINUM | `$0.0018` | `$0.00005` |
| DIAMOND | `$0.0018` | `$0.00005` |

The unauthenticated public Store API record lists FREE through GOLD only; the authenticated owner record also lists PLATINUM and DIAMOND at the Gold rate. The live markdown twin shows `from $1.80 / 1,000 listings`.

Two earlier PAY_PER_EVENT records remain in `pricingInfos`:

- started `2026-07-15T11:01:11.615Z`: `apify-actor-start` `$0.00005`, `apify-default-dataset-item` `$0.0015`;
- started `2026-08-02T09:42:00.000Z`: tiered `apify-actor-start` `$0.00005` to `$0.000035` and `apify-default-dataset-item` `$0.0015` to `$0.00105`.

Both old records carry a stale event description naming "Elm Packages" records; they are superseded by the 2026-11-21 record. No future pricing record was scheduled as of 2026-12-30.

Cost math:

- `actor_start_events = max(1, ceil(memory_mbytes / 1024))`; at 256, 512 or 1024 MB this is always 1 start event.
- `estimate = start_events * $0.00005 + rooms * $0.0035` on Free (worst case: every room saved).
- The bundled CLI sends `maxTotalChargeUsd = round(estimate + $0.001, 5)` unless `--max-charge-usd` is given.
- Examples: 1 room `$0.00355` (cap `$0.00455`), 2 rooms `$0.00705` (cap `$0.00805`), 3 rooms `$0.01055` (cap `$0.01155`), 10 rooms `$0.03505` (cap `$0.03605`) at Free rates.
- Rooms that are not saved (404, 410, invalid URL, read error) bill no `listing` event; the start event still applies.

## Live verification runs on 2026-12-30 (build `1.0.11`, memory 256 MB)

| Run id | Dataset id | Input summary | Status | Rows | Keys | Charged events | OUTPUT |
| --- | --- | --- | --- | ---: | ---: | --- | --- |
| `H0UnqmFyfIfy1XUV8` | `YfbXS6sWBwMjKBGEm` | Rooms `22715002`, `https://www.airbnb.de/rooms/1792731572773594589`; calendar on 12 months; cap `$0.00805` | `SUCCEEDED`, 3.8 s | 2 | 40 | start 1, listing 2 | `{"listings": 2, "notRead": {}, "stoppedBy": null}` |
| `UaTTKO605dh4H5jJj` | `NdVlYfOWG1lP52LYz` | Room `1792731572773594589` via `airbnb.co.uk` URL with query string; `--no-calendar --currency EUR --calendar-months 6`; cap `$0.00455` | `SUCCEEDED`, 2.7 s | 1 | 37 | start 1, listing 1 | `{"listings": 1, "notRead": {}, "stoppedBy": null}` |
| `BvO2OUmY4BeIU5lgV` | `ihyNGXC1VN9Dc92Kf` | Room `22715002`; `includeBusinessDetails: true`, `calendarMonths: 3`; cap `$0.00455` | `SUCCEEDED`, 3.5 s | 1 | 40 | start 1, listing 1 | `{"listings": 1, "notRead": {}, "stoppedBy": null, "businessDetailsRoute": {"readViaEu": 1, "euRouteFailed": 0, "proxy": "residential DE"}}` |
| `pDapyJnjmaywE79Kd` | `p2qoU8udZigAOm0Ul` | Room `999999999999999`; cap `$0.00455` | `SUCCEEDED`, 2.2 s | 0 | 0 | start 1, listing 0 | `{"listings": 0, "notRead": {"999999999999999": "not found (removed, private or never existed)"}, "stoppedBy": null}` |
| `dcYDxeRNytoCesEOl` | `fld3SXiIzv9nNiVja` | Direct API, `startUrls` set to `https://www.airbnb.com/s/Lisbon/homes` | `FAILED`, 2.5 s | 0 | 0 | start 1, listing 0 | none; sync endpoint HTTP 400 `run-failed` |

Run detail `pricingInfo` on the successful runs listed `listing` at `eventPriceUsd: 0.003` and `apify-actor-start` at `0.00005` (the account is on the BRONZE tier). Total verification cost: 4 listing events plus 5 start events = `$0.01225` on Bronze, `$0.01425` at Free rates.

Earlier recorded example run from the Actor README (build `1.0.10`): `Ny9Q4Zn6rJYa2sWAx`, dataset `0fy32405elbt9D79Z`, completed in 4.2 seconds with 1 listing row from room `22715002`.

## Store stats around the runs

- Before this job: 191 total runs, 2 total users, 1 user in the last 30 days, 0 ratings, 0 bookmarks, public 30-day run stats 29 `SUCCEEDED`, 0 `FAILED`.
- After the five live runs: 196 total runs, 2 total users, 1 user in the last 30 days, 0 ratings, 0 bookmarks, `lastRunStartedAt` `2026-12-30T04:14:47.612Z`; the public 30-day stats endpoint still returned the cached 29 `SUCCEEDED` / 0 `FAILED`.
- The brief's telemetry before the job: users30d=1, runs30d=29, mrr30d=$0.00, move_grades=9 flat (n=9).
