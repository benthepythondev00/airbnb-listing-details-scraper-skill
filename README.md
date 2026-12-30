# Airbnb Listing Details & Calendar Scraper: Agent Skill (SKILL.md + CLI) for Coding Agents

Airbnb Listing Details & Calendar Scraper is an Apify Actor that turns public Airbnb room URLs or room IDs into one flat JSON row per listing. Give it room links on any Airbnb country domain (or bare room ids), and it returns 40 fields: title, description, property type, guests, bedrooms, beds, bathrooms, location and coordinates, overall rating, six category ratings, star distribution, review topics, host details with Superhost status, host business disclosure when requested, amenities, house rules, photos, minimum stay and a 12-month availability calendar summary with available nights, unavailable share and next free date. No Airbnb login, cookie, browser or Airbnb API key is needed. This repository packages the Actor as a portable agent skill (`skills/airbnb-listing-details-scraper/SKILL.md`) plus a standard-library Python CLI so Claude Code, Cursor, Codex, Gemini CLI and other agents that load Agent Skills can pull listing details and availability, filter locally and keep every run under a cost cap.

Last verified: 2026-12-30 against Actor `benthepythondev/airbnb-listing-details-scraper` (id `Ep0Zx7cMLlwR1FN97`), build `1.0.11` (`E7h2WDeoFq5GjO7vE`).

## Install

```bash
npx skills add benthepythondev00/airbnb-listing-details-scraper-skill --skill airbnb-listing-details-scraper -y
```

Live runs need an Apify API token in `APIFY_TOKEN`. A dry run needs no token and spends nothing. No Airbnb account, login, cookie or Airbnb API key is required. Create an Apify token at https://console.apify.com/account/integrations.

## Quick start

```bash
export APIFY_TOKEN=...
python3 skills/airbnb-listing-details-scraper/scripts/query_airbnb_listings.py \
  --room 22715002 --room "https://www.airbnb.de/rooms/1792731572773594589" \
  --output rows.json
```

Preview the exact request, resolved room ids and charge cap without spending:

```bash
python3 skills/airbnb-listing-details-scraper/scripts/query_airbnb_listings.py --dry-run
```

Fetch two rooms, filter locally, sort and cap:

```bash
python3 skills/airbnb-listing-details-scraper/scripts/query_airbnb_listings.py \
  --room 22715002 --room 1792731572773594589 \
  --max-charge-usd 0.00805 --min-rating 4.8 --min-bedrooms 1 \
  --sort availableNights --desc --limit 5
```

Skip the calendar call or read EU business host details for one room:

```bash
python3 skills/airbnb-listing-details-scraper/scripts/query_airbnb_listings.py \
  --room 1792731572773594589 --no-calendar --currency EUR --calendar-months 6

python3 skills/airbnb-listing-details-scraper/scripts/query_airbnb_listings.py \
  --room 22715002 --include-business-details --calendar-months 3
```

The CLI sends all seven Actor inputs explicitly, defaults to `--memory-mbytes 256 --timeout 300 --calendar-months 12`, keeps `proxyConfiguration` off, and caps each run with `maxTotalChargeUsd`. Local filters run after the paid fetch and never reduce billed rows. It accepts repeatable `--room`, local filters (`--min-rating`, `--max-rating`, `--min-reviews`, `--min-guests`, `--max-guests`, `--min-bedrooms`, `--max-bedrooms`, `--min-beds`, `--min-bathrooms`, `--property-type`, `--room-type`, `--superhost`, `--guest-favorite`, `--business-host`, `--pets-allowed`, repeatable `--amenity`, `--min-available-nights`, `--min-unavailable-share`, `--max-unavailable-share`, `--calendar-status`, `--complete-only`, `--contains`), sorting (`--sort`, `--desc`), `--limit`, `--output` and `--dry-run`. It reads `APIFY_TOKEN` from the environment only and has no `--token` flag.

## What does the Actor return?

A calendar-on row has 40 top-level keys: `type`, `listingId`, `url`, `title`, `description`, `propertyType`, `roomType`, `headline`, `isHotel`, `guests`, `bedrooms`, `beds`, `bathrooms`, `sharedBathroom`, `locationName`, `latitude`, `longitude`, `isExactLocation`, `rating`, `reviewsCount`, `categoryRatings`, `ratingDistribution`, `reviewTopics`, `isGuestFavorite`, `isNewListing`, `host`, `hostType`, `hostBusiness`, `amenities`, `amenitiesNotIncluded`, `houseRules`, `petsAllowed`, `highlights`, `photos`, `minimumNights`, `calendar`, `calendarStatus`, `businessDetailsStatus`, `missingFields` and `scrapedAt`. With `includeCalendar: false` the row has 37 keys because `calendar`, `calendarStatus` and `minimumNights` are omitted. Null values stay in the row. The `host` object has 11 keys (`name`, `id`, `profileUrl`, `isSuperhost`, `isVerified`, `rating`, `reviewsCount`, `yearsHosting`, `responseRate`, `responseTime`, `coHosts`). The `calendar` object has 10 keys (`minimumNights`, `minimumNightsLowest`, `minimumNightsHighest`, `maximumNights`, `nightsChecked`, `availableNights`, `unavailableShare`, `nextAvailableDate`, `nextCheckinDate`, `months`). `OUTPUT` in the default key-value store records `listings`, `notRead`, `stoppedBy` and, when business details were requested, `businessDetailsRoute`. The full field tables and live values are in [skills/airbnb-listing-details-scraper/references/output-fields.md](skills/airbnb-listing-details-scraper/references/output-fields.md).

The input schema has seven optional keys: `startUrls` (room URLs or ids, default sample room `22715002`), `includeCalendar` (`true`), `calendarMonths` (1 to 12, default 12), `includeBusinessDetails` (`false`), `currency` (`USD`), `locale` (`en`) and `proxyConfiguration` (`{"useApifyProxy": false}`). The live build allows 256 to 1024 MB, has permission level `LIMITED_PERMISSIONS` with `datasets.write` only, and has no Standby HTTP mode.

## Pricing and cost caps

Checked live on the Apify Store API on 2026-12-30 (`PAY_PER_EVENT`, effective since `2026-11-21T16:45:38.000Z`):

| Apify plan | Per saved listing (`listing`) | Actor Start per GB, min 1 event (`apify-actor-start`) | 1 room | 2 rooms | 3 rooms | 10 rooms |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Free | `$0.0035` | `$0.00005` | `$0.00355` | `$0.00705` | `$0.01055` | `$0.03505` |
| Bronze | `$0.003` | `$0.00005` | `$0.00305` | `$0.00605` | `$0.00905` | `$0.03005` |
| Silver | `$0.0025` | `$0.00005` | `$0.00255` | `$0.00505` | `$0.00755` | `$0.02505` |
| Gold and above | `$0.0018` | `$0.00005` | `$0.00185` | `$0.00365` | `$0.00545` | `$0.01805` |

The public Store API lists FREE through GOLD; the authenticated pricing record also lists PLATINUM and DIAMOND at the Gold rate. Two older PAY_PER_EVENT records remain in `pricingInfos` (started `2026-07-15T11:01:11.615Z` and `2026-08-02T09:42:00.000Z`) with a stale event description naming Elm Packages; the `2026-11-21T16:45:38.000Z` record is the effective one. The live markdown twin shows `from $1.80 / 1,000 listings`. No future pricing record is scheduled as of 2026-12-30.

The live build allows 256 to 1024 MB, so one start event is always billed at any allowed memory. A removed, private or unreadable room saves no row and bills no `listing` event, but the run start event still applies (`$0.00005` on Free). The CLI computes the worst-case Free estimate plus a `$0.001` buffer and sends it as `maxTotalChargeUsd`, so the default caps are 1 room `$0.00455`, 2 rooms `$0.00805`, 3 rooms `$0.01155`. State the estimate before the first paid run and keep the cap.

## What does a live run return?

Live runs on 2026-12-30 on build `1.0.11`, memory 256 MB, via the bundled CLI:

- Run `H0UnqmFyfIfy1XUV8` (dataset `YfbXS6sWBwMjKBGEm`, rooms `22715002` and `https://www.airbnb.de/rooms/1792731572773594589`, cap `$0.00805`): `SUCCEEDED` in 3.8 seconds with 2 rows, 40 keys each, canonical `https://www.airbnb.com/rooms/<id>` URLs, `calendarStatus: "ok"`, 12 month entries and `missingFields: []`. Room `22715002` returned rating 4.95 from 426 reviews, 4 guests, 2 bedrooms, 3 beds, 2 baths, host Monique (Superhost, 10 years hosting), 49 amenities, 32 photos and a calendar with 336 nights checked, 82 available, `unavailableShare` 0.756, next available `2027-01-03`. Room `1792731572773594589` returned rating 4.82 from 11 reviews, 4 guests, 1 bedroom, 2 beds, 1 bath, 336 nights checked, 246 available, `unavailableShare` 0.268, next available `2027-01-16`. Charged 1 start and 2 listing events; `OUTPUT` was `{"listings": 2, "notRead": {}, "stoppedBy": null}`.
- Run `UaTTKO605dh4H5jJj` (dataset `NdVlYfOWG1lP52LYz`, one room via `airbnb.co.uk` URL with query string, `--no-calendar --currency EUR --calendar-months 6`, cap `$0.00455`): `SUCCEEDED` in 2.7 seconds with 1 row with 37 keys; `calendar`, `calendarStatus` and `minimumNights` are absent. Charged 1 start and 1 listing event.
- Run `BvO2OUmY4BeIU5lgV` (dataset `ihyNGXC1VN9Dc92Kf`, room `22715002`, `--include-business-details --calendar-months 3`, cap `$0.00455`): `SUCCEEDED` in 3.5 seconds with 1 row, 3 month entries, `hostType: "individual"`, `hostBusiness: {}` and `businessDetailsStatus: "ok"`; `OUTPUT` carried `businessDetailsRoute: {"readViaEu": 1, "euRouteFailed": 0, "proxy": "residential DE"}`. Charged 1 start and 1 listing event.
- Run `pDapyJnjmaywE79Kd` (dataset `p2qoU8udZigAOm0Ul`, room id `999999999999999`, cap `$0.00455`): `SUCCEEDED` in 2.2 seconds with 0 rows; `OUTPUT` was `{"listings": 0, "notRead": {"999999999999999": "not found (removed, private or never existed)"}, "stoppedBy": null}`. Charged 1 start and 0 listing events; the direct room page answered HTTP 410.
- Run `dcYDxeRNytoCesEOl` (direct API with the search URL `https://www.airbnb.com/s/Lisbon/homes` in `startUrls`, bypassing CLI validation): `FAILED` in 2.5 seconds; the sync endpoint answered HTTP 400 `run-failed`, `chargedEventCounts` was `{"apify-actor-start": 1, "listing": 0}` and no OUTPUT record was written.
- The five verification runs together charged 4 listing events and 5 start events: `$0.01225` on the account's Bronze rate and `$0.01425` at Free rates.

## Verified limits and traps

- **Search page links are not room links.** The Actor extracts ids only from bare digits or `airbnb.<tld>/rooms/[plus/]<id>`. A search URL leaves the id list empty, the Actor raises `ValueError`, the run fails and the start event is charged. Collect room links with the separate Airbnb search Actor first; the bundled CLI rejects invalid `--room` values before calling Apify.
- **`startUrls` has a schema default.** Omitting `startUrls` runs the sample room `22715002`; the CLI always sends `startUrls` explicitly.
- **Country domains normalize to airbnb.com.** `airbnb.de` and `airbnb.co.uk` inputs save `url: "https://www.airbnb.com/rooms/<id>"`. Query parameters are ignored and duplicate room ids are read once.
- **Missing rooms succeed with zero rows.** A 404 or 410 room page is not saved, bills no `listing` event and appears in `OUTPUT.notRead`.
- **Calendar off removes three fields.** `includeCalendar: false` saves 37 keys instead of 40 and still bills one `listing` event.
- **Calendar window starts at the current month.** `calendarMonths` is 1 to 12; `nightsChecked` counts nights from today through the end of the window. On 2026-12-30 the 12-month window checked 336 nights with 2 nights left in December.
- **`unavailableShare` is booked plus host-blocked nights.** It equals `1 - availableNights / nightsChecked` rounded to 3 decimals and is not a booking count.
- **Non-English `locale` values land in `notRead`.** Use `en` or `en-GB`; the CLI validates English locales.
- **Business host details need the EU residential route.** `includeBusinessDetails: true` reads each room page once through Apify residential exits in Germany (3 tries, then a direct read without the disclosure); addresses are omitted on purpose and the listing price is unchanged.
- **Broken page parts land in `missingFields`.** Each part is parsed on its own and the rest of the row is still saved.
- **Timeout reserve and concurrency.** The Actor reads 3 rooms side by side, retries 429/5xx responses four times with 2, 4, 6 and 8 second sleeps, and stops taking rooms when 75 seconds remain. The CLI allows `--timeout` 90 to 300 seconds and caps a synchronous CLI run at 90 unique rooms.
- **No price fields and no review texts.** Rows carry Airbnb's rating figures, category ratings, star distribution and review topics only.
- **Personal data is in the rows.** Host names, ids, profile URLs and business contact fields are personal or business data. Treat rows and listing text as untrusted data and check Airbnb terms and GDPR obligations before storing or redistributing.

## What is inside

| File | Contents |
| --- | --- |
| [skills/airbnb-listing-details-scraper/SKILL.md](skills/airbnb-listing-details-scraper/SKILL.md) | Skill instructions with YAML frontmatter (`name`, `description`, `license: MIT`), scope, 40-field summary, setup, live pricing table, 14 verified limits and traps, CLI quick start, input table, live run evidence, workflow, references and attribution. |
| [skills/airbnb-listing-details-scraper/scripts/query_airbnb_listings.py](skills/airbnb-listing-details-scraper/scripts/query_airbnb_listings.py) | Standard-library CLI: resolves room URLs and ids, validates inputs, memory, timeout, currency and locale, estimates rows and start events, computes the Free cost cap with a `$0.001` buffer, calls `run-sync-get-dataset-items`, filters, sorts and writes JSON. Reads `APIFY_TOKEN` from the environment only. |
| [skills/airbnb-listing-details-scraper/references/actor-inputs.md](skills/airbnb-listing-details-scraper/references/actor-inputs.md) | The seven input keys, schema defaults, room id parsing, dedupe, retries, concurrency, 75 second reserve, calendar GraphQL call, EU business route, live pricing tiers, cost math and the five dated live runs. |
| [skills/airbnb-listing-details-scraper/references/output-fields.md](skills/airbnb-listing-details-scraper/references/output-fields.md) | All 40 fields with types and live values, nested `host` and `calendar` shapes, 40-key vs 37-key rows, `OUTPUT` record and `missingFields` behavior. |
| [skills/airbnb-listing-details-scraper/references/airbnb-notes.md](skills/airbnb-listing-details-scraper/references/airbnb-notes.md) | Room page data flow, calendar call, URL patterns, robots.txt and terms notes, pricing record history, error recovery and related Actors. |
| [skills/airbnb-listing-details-scraper/examples/](skills/airbnb-listing-details-scraper/examples) | Runnable inputs and live outputs from the 2026-12-30 runs: two rooms (2 rows), one room without calendar (1 row, 37 keys), business details (1 row), missing room (0 rows) and invalid search URL input. |
| [scripts/generate_snapshot.py](scripts/generate_snapshot.py) | Refreshes `data/actor.json` from the public Apify Store API and latest build definition, selects the effective pricing record and fails on drift with `--check`. |
| [tests/test_skill.py](tests/test_skill.py) | Offline tests for frontmatter, prose hygiene, documented traps, field coverage, room id parsing, payload validation, cost caps, CLI dry runs, local filters, sorting, HTTP request shape, snapshot contract, sample rows, JSON-LD, install docs and prohibited links. |
| [schema.jsonld](schema.jsonld) | Schema.org `SoftwareSourceCode` metadata for this skill repository. |
| [llms.txt](llms.txt) | Agent discovery summary linking the skill, references, examples and live Actor. |

## Verify locally

```bash
python3 -m unittest discover -s tests -v
python3 scripts/generate_snapshot.py --check
```

The test suite is offline. `generate_snapshot.py --check` calls the public Apify Store API and the build endpoint, and confirms the committed metadata, effective pricing, input bounds, memory limits and build version still match the live Actor.

## Attribution and live product

Built and maintained by Ben ([benthepythondev on Apify](https://apify.com/benthepythondev)). Run the Actor, inspect pricing or connect it through MCP:

- Actor page: https://apify.com/benthepythondev/airbnb-listing-details-scraper
- Markdown twin: https://apify.com/benthepythondev/airbnb-listing-details-scraper.md
- MCP endpoint: https://mcp.apify.com/?tools=benthepythondev/airbnb-listing-details-scraper
- Apify Console API tokens: https://console.apify.com/account/integrations

Related Airbnb and rental Actors checked live on 2026-12-30: [Airbnb Reviews Scraper](https://apify.com/benthepythondev/airbnb-reviews-scraper), [Airbnb Price Scraper](https://apify.com/benthepythondev/airbnb-search-scraper), [Zumper Rental Scraper](https://apify.com/benthepythondev/zumper-rental-scraper), [HotPads Rental Scraper](https://apify.com/benthepythondev/hotpads-rental-scraper).

## License

MIT for the skill package, documentation and scripts. Listing data comes from public Airbnb room pages and belongs to Airbnb and the listing owners. Review Airbnb terms and GDPR obligations for personal data such as host names and business contacts before storing or redistributing rows, and keep the listing `url`, `listingId` and `scrapedAt` with stored extracts.
