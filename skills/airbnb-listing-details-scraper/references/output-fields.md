# Output fields and live sample values

One dataset row per saved Airbnb room. The live build `1.0.11` dataset schema declares 40 top-level fields. With `includeCalendar: false` the row has 37 top-level fields because `calendar`, `calendarStatus` and `minimumNights` are omitted.

## Top-level fields (40)

| Field | Type | Values or source | Live sample (`22715002` / `1792731572773594589`, run `H0UnqmFyfIfy1XUV8`) |
| --- | --- | --- | --- |
| `type` | string | Always `listing` | `listing` |
| `listingId` | string | Airbnb room id from the URL or bare id | `22715002` / `1792731572773594589` |
| `url` | string | Canonical `https://www.airbnb.com/rooms/<id>`; country domains normalize to `.com` | `https://www.airbnb.com/rooms/22715002` |
| `title` | string or null | Listing title | `Big terrace apartment - Graça` / `Lisbon Center Apt. Castle View & Private Entrance` |
| `description` | string or null | Plain-text description, line breaks kept | 875 chars / 3,052 chars |
| `propertyType` | string or null | Airbnb property type | `Entire rental unit` / `Entire rental unit` |
| `roomType` | string or null | Airbnb space code | `ENTIRE_HOME` / `ENTIRE_HOME` |
| `headline` | string or null | Overview title | `Entire rental unit in Lisbon, Portugal` |
| `isHotel` | boolean | True when layouts mark HOTEL or property type names a hotel | `false` / `false` |
| `guests` | integer or null | Maximum guest capacity | `4` / `4` |
| `bedrooms` | integer or null | Bedrooms; 0 for a studio | `2` / `1` |
| `beds` | integer or null | Beds; null when Airbnb lists none | `3` / `2` |
| `bathrooms` | number or null | Bathrooms; 0.5 for half-bath | `2` / `1` |
| `sharedBathroom` | boolean | True when a shared bath is named | `false` / `false` |
| `locationName` | string or null | Location label from Airbnb | `Lisbon, Portugal` |
| `latitude` | number or null | Decimal degrees | `38.72005` / `38.718` |
| `longitude` | number or null | Decimal degrees | `-9.12754` / `-9.1367` |
| `isExactLocation` | boolean or null | Airbnb map accuracy flag | `false` / `true` |
| `rating` | number or null | Overall rating, 0 to 5 | `4.95` / `4.82` |
| `reviewsCount` | integer | Review count; 0 when none | `426` / `11` |
| `categoryRatings` | object or null | Six keys: `cleanliness`, `accuracy`, `checkin`, `communication`, `location`, `value`; each 0 to 5 | `{"cleanliness": 5, "accuracy": 5, "checkin": 4.9, "communication": 5, "location": 4.8, "value": 4.9}` |
| `ratingDistribution` | object | Keys `1` to `5`, share of reviews 0 to 1 | `{"1": 0, "2": 0, "3": 0, "4": 0.0516, "5": 0.9484}` |
| `reviewTopics` | array | Objects `{"topic": string, "mentions": integer}` | 10 entries; first `{"topic": "View", "mentions": 272}` |
| `isGuestFavorite` | boolean or null | Guest Favorite flag | `true` / `false` |
| `isNewListing` | boolean or null | New listing flag | `false` / `false` |
| `hostType` | string or null | `business` or `individual` when the trader disclosure is read | `null` (option off) / `null`; run `BvO2OUmY4BeIU5lgV`: `individual` |
| `hostBusiness` | object | Trader fields such as `businessName`, `businessRegistry`, `nipcNumber`, `email`, `phone`; address omitted | `{}` / `{}` |
| `amenities` | array | Included amenity names | 49 entries / 27 entries |
| `amenitiesNotIncluded` | array | Amenities Airbnb lists as not included | `["Dryer", "Carbon monoxide alarm"]` / 8 entries |
| `houseRules` | array | House rule text items | 8 entries / 7 entries |
| `petsAllowed` | boolean or null | Pet policy flag | `false` / `false` |
| `highlights` | array | Highlight headlines | 4 entries / 4 entries |
| `photos` | array | Photo image URLs from the media tour | 32 URLs / 35 URLs |
| `minimumNights` | integer or null | First calendar night's minimum stay; absent when calendar is off | `2` / `1` |
| `calendar` | object | Calendar summary (see below); absent when calendar is off | 10 keys, 12 months |
| `calendarStatus` | string | `ok`, `empty` or `unavailable`; absent when calendar is off | `ok` / `ok` |
| `businessDetailsStatus` | string | `ok`, `notShown`, `notRequested` or `unavailable` | `notRequested` / `notRequested` |
| `missingFields` | array | Names of parts Airbnb did not provide on this page | `[]` / `[]` |
| `scrapedAt` | string | UTC timestamp, ISO 8601 | `2026-12-30T04:12:55.689207+00:00` |

## Nested `host` object (11 keys)

| Key | Type | Live sample (`22715002`) |
| --- | --- | --- |
| `name` | string or null | `Monique` |
| `id` | string or null | `9593377` (decoded from base64 user id) |
| `profileUrl` | string or null | `https://www.airbnb.com/users/show/9593377` |
| `isSuperhost` | boolean or null | `true` |
| `isVerified` | boolean or null | `true` |
| `rating` | number or null | `4.93` |
| `reviewsCount` | integer or null | `515` |
| `yearsHosting` | integer or null | `10` |
| `responseRate` | string or null | `100%` |
| `responseTime` | string or null | `Responds within an hour` |
| `coHosts` | array of strings | `["Carlos", "Ana De Azevedo"]` |

Room `1792731572773594589` returned host `Moniece`, id `192473183`, `isSuperhost: false`, rating `4.57`, `reviewsCount: 3937`, `yearsHosting: 9`, `coHosts: []`.

## Nested `calendar` object (10 keys)

| Key | Type | Live sample (`22715002` / `1792731572773594589`) |
| --- | --- | --- |
| `minimumNights` | integer or null | `2` / `1` (first day in window) |
| `minimumNightsLowest` | integer or null | `1` / `1` |
| `minimumNightsHighest` | integer or null | `2` / `1` |
| `maximumNights` | integer or null | `1125` / `365` (first day) |
| `nightsChecked` | integer | `336` / `336` (today through end of window) |
| `availableNights` | integer | `82` / `246` |
| `unavailableShare` | number | `0.756` / `0.268` (`1 - availableNights / nightsChecked`, rounded to 3) |
| `nextAvailableDate` | string or null | `2027-01-03` / `2027-01-16` |
| `nextCheckinDate` | string or null | `2027-01-03` / `2027-01-16` |
| `months` | array | 12 objects `{"month": "YYYY-MM", "nights": int, "availableNights": int}`; first `{"month": "2026-12", "nights": 2, "availableNights": 0}` |

`months` has one entry per month touched by the window. On 2026-12-30 the 12-month window started with 2 remaining nights in December (`2026-12`, 2 nights, 0 available) and ran through `2027-12`. With `calendarMonths: 3` (run `BvO2OUmY4BeIU5lgV`) the row had 3 month entries. `calendar` is `{}` when `calendarStatus` is `unavailable` or `empty`.

## `OUTPUT` record in the default key-value store

| Key | Type | Meaning |
| --- | --- | --- |
| `listings` | integer | Rows saved to the default dataset |
| `notRead` | object | Map of invalid input value or room id to reason |
| `stoppedBy` | string or null | `time limit`, `spending limit`, `aborted`, `migrating` or null |
| `businessDetailsRoute` | object | Present when `includeBusinessDetails: true`: `readViaEu`, `euRouteFailed`, `proxy` |

Live values:

- Run `H0UnqmFyfIfy1XUV8`: `{"listings": 2, "notRead": {}, "stoppedBy": null}`
- Run `UaTTKO605dh4H5jJj`: `{"listings": 1, "notRead": {}, "stoppedBy": null}`
- Run `BvO2OUmY4BeIU5lgV`: `{"listings": 1, "notRead": {}, "stoppedBy": null, "businessDetailsRoute": {"readViaEu": 1, "euRouteFailed": 0, "proxy": "residential DE"}}`
- Run `pDapyJnjmaywE79Kd`: `{"listings": 0, "notRead": {"999999999999999": "not found (removed, private or never existed)"}, "stoppedBy": null}`

The run status message on success reads `Saved N listings.` plus a review-line suffix, and names up to 3 not-saved rooms when any failed. A run that saves zero rows because every room could not be read raises `Airbnb did not answer for any room. Nothing was charged; try again in a few minutes.` and ends `FAILED`.

## Row shape differences

- **40 keys with calendar on** (default), **37 keys with `includeCalendar: false`**: `calendar`, `calendarStatus` and `minimumNights` are absent, not null.
- **Null values stay in the row.** An unparsed part is `null` (or `[]` / `{}`) and its name appears in `missingFields`; the rest of the row is still saved.
- **`hostBusiness` is `{}`** unless `includeBusinessDetails` is on and Airbnb shows a trader disclosure. The address is never emitted.
- **`hostType` is `null`** when the disclosure is not read or Airbnb shows none.
- **`reviewTopics`** keeps Airbnb's localized topic names; entries with no topic or count may appear as `{"topic": ..., "mentions": null}`.
- **`isHotel` rows** keep `beds`, `bedrooms` and `bathrooms` null when Airbnb lists none, and `isHotel` is true when the property type names a hotel.
- **No price fields and no guest review text.** Rating figures, category ratings, star distribution and review topics only.

## What the dataset schema declares

`storages.dataset` in the live build declares these 40 fields with descriptions and an `overview` table view (`listingId`, `title`, `propertyType`, `guests`, `bedrooms`, `beds`, `bathrooms`, `locationName`, `rating`, `reviewsCount`, `minimumNights`, `calendar`, `host`, `url`). The `output` IDE schema declares one `results` property pointing at `{{links.apiDefaultDatasetUrl}}/items` with title `Listings`.
