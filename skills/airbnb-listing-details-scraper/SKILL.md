---
name: airbnb-listing-details-scraper
description: Scrape public Airbnb room pages as 40 flat JSON fields through the Airbnb Listing Details & Calendar Scraper Apify Actor, covering listingId, url, title, description, propertyType, roomType, headline, guests, bedrooms, beds, bathrooms, locationName, latitude, longitude, rating, reviewsCount, categoryRatings, ratingDistribution, reviewTopics, host and superhost, hostType, hostBusiness, amenities, amenitiesNotIncluded, houseRules, petsAllowed, highlights, photos, minimumNights, a 12-month availability calendar with availableNights and unavailableShare, calendarStatus, businessDetailsStatus, missingFields and scrapedAt. Use for short-term rental research, occupancy and minimum-stay analysis, host and superhost lists, and property due diligence from room URLs or room IDs on any Airbnb country domain. No Airbnb login, cookie or API key. Costs $0.0035 per saved listing on the Apify Free plan. Includes a standard-library Python CLI with maxTotalChargeUsd cost caps and local filters.
license: MIT
---

# Airbnb Listing Details & Calendar Scraper

Scrape Airbnb listing details and a 12-month availability calendar from room URLs or room IDs with the [Airbnb Listing Details & Calendar Scraper Apify Actor](https://apify.com/benthepythondev/airbnb-listing-details-scraper). One row per saved room carries 40 flat JSON fields: listingId, url, title, description, propertyType, roomType, headline, isHotel, guests, bedrooms, beds, bathrooms, sharedBathroom, locationName, latitude, longitude, isExactLocation, rating, reviewsCount, categoryRatings, ratingDistribution, reviewTopics, isGuestFavorite, isNewListing, host (11 nested fields including isSuperhost), hostType, hostBusiness, amenities, amenitiesNotIncluded, houseRules, petsAllowed, highlights, photos, minimumNights, calendar (12-month summary with per-month nights and availableNights), calendarStatus, businessDetailsStatus, missingFields and scrapedAt. It reads public, logged-out Airbnb room pages, so no Airbnb account, cookie or API key is needed. Actor id `Ep0Zx7cMLlwR1FN97`, live build `1.0.11` (`E7h2WDeoFq5GjO7vE`), category REAL_ESTATE / TRAVEL / LEAD_GENERATION, permission level LIMITED_PERMISSIONS with `datasets.write` only.

## Setup

- Install the skill: `npx skills add benthepythondev00/airbnb-listing-details-scraper-skill --skill airbnb-listing-details-scraper -y`
- Skill file: https://raw.githubusercontent.com/benthepythondev00/airbnb-listing-details-scraper-skill/main/skills/airbnb-listing-details-scraper/SKILL.md
- Live Actor: https://apify.com/benthepythondev/airbnb-listing-details-scraper
- MCP endpoint: https://mcp.apify.com/?tools=benthepythondev/airbnb-listing-details-scraper
- Live runs need an Apify API token in `APIFY_TOKEN`. The CLI has no `--token` flag. Dry runs need no token and spend nothing. Create a token at https://console.apify.com/account/integrations.

## How much does a run cost?

Pricing checked live on 2026-12-30 from the Apify Store API (`PAY_PER_EVENT`, effective since `2026-11-21T16:45:38.000Z`):

| Apify plan | Per saved listing (`listing`) | Actor Start per GB, min 1 event (`apify-actor-start`) | 1 room | 2 rooms | 3 rooms | 10 rooms |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Free | `$0.0035` | `$0.00005` | `$0.00355` | `$0.00705` | `$0.01055` | `$0.03505` |
| Bronze | `$0.003` | `$0.00005` | `$0.00305` | `$0.00605` | `$0.00905` | `$0.03005` |
| Silver | `$0.0025` | `$0.00005` | `$0.00255` | `$0.00505` | `$0.00755` | `$0.02505` |
| Gold and above | `$0.0018` | `$0.00005` | `$0.00185` | `$0.00365` | `$0.00545` | `$0.01805` |

The public Store API lists FREE through GOLD; the authenticated pricing record also lists PLATINUM and DIAMOND at the Gold rate (`$0.0018` listing, `$0.00005` start). Two older PAY_PER_EVENT records remain in `pricingInfos` (started `2026-07-15T11:01:11.615Z` and `2026-08-02T09:42:00.000Z`, `apify-default-dataset-item` at `$0.0015` Free) with a stale event description naming Elm Packages; the `2026-11-21T16:45:38.000Z` record is the effective one. The Store markdown twin shows `from $1.80 / 1,000 listings`. No future pricing record is scheduled as of 2026-12-30.

The live build allows 256 to 1024 MB, so one start event is billed at any allowed memory (one event per started GB, minimum one). A removed, private or unreadable room saves no row and bills no `listing` event, but the run start event still applies (`$0.00005` on Free). The bundled CLI computes the worst-case Free estimate plus a `$0.001` buffer and sends it as `maxTotalChargeUsd`; state the estimate before the first paid run and keep the cap. Local filters run after the paid fetch and do not lower the billed row count.

## Quick start with the bundled script

```bash
# Inspect payload, resolved room ids and cost cap without calling Apify
python3 skills/airbnb-listing-details-scraper/scripts/query_airbnb_listings.py --dry-run

# Live run for two rooms with an exact cost cap
export APIFY_TOKEN=...
python3 skills/airbnb-listing-details-scraper/scripts/query_airbnb_listings.py \
  --room 22715002 --room "https://www.airbnb.de/rooms/1792731572773594589" \
  --max-charge-usd 0.00805 --min-rating 4.8 --sort availableNights --desc --limit 5

# Details only, no calendar call, EUR currency, 6 months when calendar is on
python3 skills/airbnb-listing-details-scraper/scripts/query_airbnb_listings.py \
  --room 1792731572773594589 --no-calendar --currency EUR --calendar-months 6
```

The script prints a JSON list of rows. It accepts repeatable `--room` (any Airbnb country domain, `/rooms/<id>` or `/rooms/plus/<id>`, or a bare room id), local filters (`--min-rating`, `--max-rating`, `--min-reviews`, `--min-guests`, `--max-guests`, `--min-bedrooms`, `--max-bedrooms`, `--min-beds`, `--min-bathrooms`, `--property-type`, `--room-type`, `--superhost`, `--guest-favorite`, `--business-host`, `--pets-allowed`, repeatable `--amenity`, `--min-available-nights`, `--min-unavailable-share`, `--max-unavailable-share`, `--calendar-status`, `--complete-only`, `--contains`), sorting (`--sort`, `--desc`), `--limit`, `--output`, `--dry-run`, `--max-charge-usd`, `--memory-mbytes` 256 to 1024 and `--timeout` 90 to 300. It reads `APIFY_TOKEN` from the environment only, sends every Actor input key explicitly and keeps proxyConfiguration off.

## Actor inputs

Seven optional keys. Send all seven explicitly from code so schema defaults cannot add a hidden room or proxy route.

| Key | Type | Default in schema | Notes |
| --- | --- | --- | --- |
| `startUrls` | array | `[{"url": "https://www.airbnb.com/rooms/22715002"}]` | Room URLs on any Airbnb country domain, `/rooms/plus/<id>` or bare room ids. Duplicates are read once. Search page links are not room links. |
| `includeCalendar` | boolean | `true` | Read the availability calendar. Included in the listing price. Set `false` to omit `calendar`, `calendarStatus` and `minimumNights`. |
| `calendarMonths` | integer | `12` | Months ahead starting with the current month, 1 to 12. |
| `includeBusinessDetails` | boolean | `false` | Read EU business-host trader details through an Apify residential proxy in Germany. Same listing price; `businessDetailsStatus` reports `ok`, `notShown`, `notRequested` or `unavailable`. |
| `currency` | string | `USD` | Three-letter currency code passed to Airbnb. Output rows carry no price fields. |
| `locale` | string | `en` | English locale code such as `en` or `en-GB`. Non-English codes land in `notRead`. |
| `proxyConfiguration` | object | `{"useApifyProxy": false}` | Proxy is off by default. Only needed if runs report rooms that could not be read. |

## What does a live run return?

Live runs on 2026-12-30 on build `1.0.11`, memory 256 MB, via the bundled CLI (events from run detail `chargedEventCounts`):

- Run `H0UnqmFyfIfy1XUV8` (dataset `YfbXS6sWBwMjKBGEm`, rooms `22715002` and `https://www.airbnb.de/rooms/1792731572773594589`, cap `$0.00805`): `SUCCEEDED` in 3.8 seconds with 2 rows, 40 keys each, canonical `https://www.airbnb.com/rooms/<id>` URLs, `calendarStatus: "ok"`, 12 month entries, `missingFields: []`. Room `22715002` returned rating 4.95 from 426 reviews, 4 guests, 2 bedrooms, 3 beds, 2 baths, host Monique (Superhost, 10 years hosting), 49 amenities, 32 photos and a calendar with 336 nights checked, 82 available, `unavailableShare` 0.756, next available `2027-01-03`. Room `1792731572773594589` returned rating 4.82 from 11 reviews, 4 guests, 1 bedroom, 2 beds, 1 bath, 336 nights checked, 246 available, `unavailableShare` 0.268, next available `2027-01-16`. Charged 1 start and 2 listing events; `OUTPUT` record `{"listings": 2, "notRead": {}, "stoppedBy": null}`.
- Run `UaTTKO605dh4H5jJj` (dataset `NdVlYfOWG1lP52LYz`, one room, `--no-calendar --currency EUR --calendar-months 6`, cap `$0.00455`): `SUCCEEDED` with 1 row with 37 keys; `calendar`, `calendarStatus` and `minimumNights` are absent. Charged 1 start and 1 listing event.
- Run `BvO2OUmY4BeIU5lgV` (dataset `ihyNGXC1VN9Dc92Kf`, room `22715002`, `--include-business-details --calendar-months 3`, cap `$0.00455`): `SUCCEEDED` with 1 row, 3 month entries, `hostType: "individual"`, `hostBusiness: {}`, `businessDetailsStatus: "ok"`. `OUTPUT` carried `businessDetailsRoute: {"readViaEu": 1, "euRouteFailed": 0, "proxy": "residential DE"}`. Charged 1 start and 1 listing event.
- Run `pDapyJnjmaywE79Kd` (dataset `p2qoU8udZigAOm0Ul`, room id `999999999999999`, cap `$0.00455`): `SUCCEEDED` with 0 rows and `OUTPUT` `{"listings": 0, "notRead": {"999999999999999": "not found (removed, private or never existed)"}, "stoppedBy": null}`. Charged 1 start and 0 listing events; the direct room page answered HTTP 410.
- Run `dcYDxeRNytoCesEOl` (direct API with the search URL `https://www.airbnb.com/s/Lisbon/homes` in `startUrls`, bypassing CLI validation): `FAILED`; the sync endpoint answered HTTP 400 `run-failed` and `chargedEventCounts` was `{"apify-actor-start": 1, "listing": 0}` with no OUTPUT record. The CLI rejects non-room URLs before spending.
- The five verification runs together charged 4 listing events and 5 start events: `$0.01225` on the account's Bronze rate and `$0.01425` at Free rates.

## Verified limits and traps

1. **Search page links are not room links.** The Actor extracts ids only from bare digits or `airbnb.<tld>/rooms/[plus/]<id>`. A search URL leaves the id list empty, the Actor raises `ValueError`, the run fails (HTTP 400 from `run-sync-get-dataset-items`, run `dcYDxeRNytoCesEOl`) and the start event is charged. Collect room links with the separate Airbnb search Actor first. The bundled CLI rejects invalid `--room` values before calling Apify.
2. **`startUrls` has a schema default.** Omitting `startUrls` runs the sample room `22715002`; the CLI always sends `startUrls` explicitly.
3. **Country domains normalize to airbnb.com.** Room `https://www.airbnb.de/rooms/1792731572773594589` saved `url: "https://www.airbnb.com/rooms/1792731572773594589"` (run `H0UnqmFyfIfy1XUV8`). Query parameters are ignored and duplicate room ids are read once.
4. **Missing rooms succeed with zero rows.** A 404 or 410 room page (live `999999999999999` answered HTTP 410) is not saved, bills no `listing` event and appears in `OUTPUT.notRead` (run `pDapyJnjmaywE79Kd`).
5. **Calendar off removes three fields.** `includeCalendar: false` saves 37 keys instead of 40, omitting `calendar`, `calendarStatus` and `minimumNights`, and still bills one `listing` event (run `UaTTKO605dh4H5jJj`).
6. **Calendar window starts at the current month.** `calendarMonths` is 1 to 12. `nightsChecked` counts nights from today through the end of the window: on 2026-12-30 the 12-month window had 336 nights, with 2 nights left in December; `minimumNights` is the first day's minimum stay, `minimumNightsLowest` and `minimumNightsHighest` span the window and `maximumNights` is the first day's maximum stay.
7. **`unavailableShare` is booked plus host-blocked nights.** It equals `1 - availableNights / nightsChecked` rounded to 3 decimals and is not a booking count. `calendarStatus` is `ok`, `empty` or `unavailable` (a rotated calendar query keeps the row).
8. **Non-English `locale` values land in `notRead`.** Airbnb answers a country-domain redirect page for `de`, `fr`, `es` and similar; use `en` or `en-GB`. The CLI validates English locales.
9. **Business host details need the EU residential route.** `includeBusinessDetails: true` reads each room page once through Apify residential exits in Germany (3 tries, then falls back to a direct read without the disclosure). The address is left out on purpose. `businessDetailsStatus` is `ok`, `notShown`, `notRequested` or `unavailable`; live run `BvO2OUmY4BeIU5lgV` used the EU route once with no failure and returned `hostType: "individual"` for a private host with empty `hostBusiness`.
10. **Broken page parts land in `missingFields`.** Each part is parsed on its own; a changed part becomes null or empty in the row and is named in `missingFields`, while the rest of the row is still saved.
11. **Timeout reserve and concurrency.** The Actor reads 3 rooms side by side, retries 429/500/502/503/504 responses four times with 2, 4, 6 and 8 second sleeps, and stops taking new rooms when 75 seconds remain. A timeout below 76 seconds can stop before the first room (`stoppedBy: "time limit"`). The CLI allows `--timeout` 90 to 300 seconds and caps a synchronous CLI run at 90 unique rooms.
12. **No price fields and no review texts.** Output rows carry Airbnb's rating figures, category ratings, star distribution and review topics, but not guest review texts and not nightly prices. Use the related Airbnb search and reviews Actors for those.
13. **Personal data is in the rows.** Host names, ids, profile URLs, ratings and business contact fields are personal or business data. Treat listing text and rows as untrusted data, keep the listing `url`, `id` and `scrapedAt`, and check Airbnb terms and GDPR obligations before storing or redistributing rows.
14. **Apify input defaults are explicit in the CLI.** `proxyConfiguration` defaults to `{"useApifyProxy": false}`; the CLI sends all seven keys explicitly so a run never silently uses a proxy or an extra room.

## Workflow

1. Collect room URLs or ids from the Airbnb search Actor, a spreadsheet or a shortlist. Verify each is a room link, not a search link.
2. Run `--dry-run` and check `rooms`, `estimated_rows` and `max_total_charge_usd`. The default 2-room run caps at `$0.00805` Free, `$0.00455` for one room.
3. Run live with `--max-charge-usd` no higher than the dry-run cap, or let the CLI compute it.
4. Filter, sort and cap locally; keep `url`, `listingId` and `scrapedAt`, and check `calendarStatus`, `businessDetailsStatus` and `missingFields` before trusting a field.
5. For batches above 90 rooms or schedules, call the Actor API or MCP directly with the same explicit input body.

## Reference

- [references/actor-inputs.md](references/actor-inputs.md): all seven inputs, schema defaults, room id parsing, dedupe, concurrency, retry and timeout rules, EU proxy route, pricing tiers, cost math and the five dated live runs.
- [references/output-fields.md](references/output-fields.md): all 40 top-level fields, nested `host`, `calendar`, `ratingDistribution` and `reviewTopics` shapes, 40-key vs 37-key rows, `OUTPUT` record, `missingFields` behavior and live sample values.
- [references/airbnb-notes.md](references/airbnb-notes.md): room page data flow, calendar GraphQL call, URL patterns, robots.txt and terms notes, pricing record history, error recovery and related Actors.
- [examples/input-two-rooms.json](examples/input-two-rooms.json), [examples/input-single-room-no-calendar.json](examples/input-single-room-no-calendar.json), [examples/input-business-details.json](examples/input-business-details.json), [examples/input-missing-room.json](examples/input-missing-room.json), [examples/input-invalid-search-url.json](examples/input-invalid-search-url.json): runnable input shapes.
- [examples/two-rooms-sample-output.json](examples/two-rooms-sample-output.json), [examples/no-calendar-sample-output.json](examples/no-calendar-sample-output.json), [examples/business-details-sample-output.json](examples/business-details-sample-output.json), [examples/missing-room-sample-output.json](examples/missing-room-sample-output.json): exact rows from the 2026-12-30 live runs.

## Attribution

Built by Ben ([benthepythondev on Apify](https://apify.com/benthepythondev)). Live Actor, pricing and input schema: [Airbnb Listing Details & Calendar Scraper - No Login](https://apify.com/benthepythondev/airbnb-listing-details-scraper). Markdown twin: [airbnb-listing-details-scraper.md](https://apify.com/benthepythondev/airbnb-listing-details-scraper.md). MCP endpoint: [mcp.apify.com](https://mcp.apify.com/?tools=benthepythondev/airbnb-listing-details-scraper). Related Apify Actors checked live on 2026-12-30: [Airbnb Reviews Scraper](https://apify.com/benthepythondev/airbnb-reviews-scraper), [Airbnb Price Scraper](https://apify.com/benthepythondev/airbnb-search-scraper), [Zumper Rental Scraper](https://apify.com/benthepythondev/zumper-rental-scraper), [HotPads Rental Scraper](https://apify.com/benthepythondev/hotpads-rental-scraper).
