"""Offline tests for the Airbnb Listing Details & Calendar Scraper agent skill package."""
from __future__ import annotations

import http.server
import json
import os
import re
import subprocess
import sys
import threading
import unittest
import urllib.parse
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILL_DIR = ROOT / "skills" / "airbnb-listing-details-scraper"
SKILL_MD = SKILL_DIR / "SKILL.md"
SCRIPT = SKILL_DIR / "scripts" / "query_airbnb_listings.py"
EXAMPLES = SKILL_DIR / "examples"
ACTOR_URL = "https://apify.com/benthepythondev/airbnb-listing-details-scraper"
MCP_URL = "https://mcp.apify.com/?tools=benthepythondev/airbnb-listing-details-scraper"

ROW_FIELDS = {
    "type", "listingId", "url", "title", "description", "propertyType",
    "roomType", "headline", "isHotel", "guests", "bedrooms", "beds",
    "bathrooms", "sharedBathroom", "locationName", "latitude", "longitude",
    "isExactLocation", "rating", "reviewsCount", "categoryRatings",
    "ratingDistribution", "reviewTopics", "isGuestFavorite", "isNewListing",
    "host", "hostType", "hostBusiness", "amenities", "amenitiesNotIncluded",
    "houseRules", "petsAllowed", "highlights", "photos", "minimumNights",
    "calendar", "calendarStatus", "businessDetailsStatus", "missingFields",
    "scrapedAt",
}
NO_CALENDAR_OMITTED = {"calendar", "calendarStatus", "minimumNights"}
HOST_FIELDS = {
    "name", "id", "profileUrl", "isSuperhost", "isVerified", "rating",
    "reviewsCount", "yearsHosting", "responseRate", "responseTime", "coHosts",
}
CALENDAR_FIELDS = {
    "minimumNights", "minimumNightsLowest", "minimumNightsHighest",
    "maximumNights", "nightsChecked", "availableNights", "unavailableShare",
    "nextAvailableDate", "nextCheckinDate", "months",
}
INPUT_KEYS = {
    "startUrls", "includeCalendar", "calendarMonths", "includeBusinessDetails",
    "currency", "locale", "proxyConfiguration",
}
PROHIBITED = (
    "benthepythondev.github.io", "checkout.stripe.com", "buy.stripe.com",
    "gumroad", "rapidapi", "paypal", "api.market", "whop.com",
    "lemonsqueezy", "paddle.com", "mcpize", "zyla", "apilayer",
    "apihub", "listingrail", "apify.actor",
)

sys.path.insert(0, str(SKILL_DIR / "scripts"))
sys.path.insert(0, str(ROOT / "scripts"))
import query_airbnb_listings as q  # noqa: E402
import generate_snapshot as gs  # noqa: E402


class FrontmatterTests(unittest.TestCase):
    def setUp(self):
        self.text = SKILL_MD.read_text(encoding="utf-8")
        match = re.match(r"^---\n(.*?)\n---\n(.*)$", self.text, re.S)
        self.assertIsNotNone(match, "SKILL.md must start with YAML frontmatter")
        self.front = match.group(1)
        self.meta = {}
        for line in self.front.splitlines():
            key, _, value = line.partition(":")
            self.meta[key.strip()] = value.strip()
        self.body = match.group(2)

    def test_name_format(self):
        self.assertEqual(self.meta.get("name"), "airbnb-listing-details-scraper")
        self.assertRegex(self.meta["name"], r"^[a-z0-9]+(-[a-z0-9]+)*$")
        self.assertLessEqual(len(self.meta["name"]), 64)
        self.assertEqual(SKILL_DIR.name, self.meta["name"])

    def test_description(self):
        desc = self.meta.get("description", "")
        self.assertTrue(20 <= len(desc) <= 1024, len(desc))
        self.assertNotIn(": ", desc, "unquoted YAML plain scalar cannot contain ': '")
        self.assertNotIn("\u2014", desc)
        self.assertNotIn("\u2013", desc)
        for word in (
            "Airbnb", "Apify Actor", "40 flat JSON fields", "calendar", "host",
            "minimumNights", "CLI", "0.0035", "maxTotalChargeUsd", "room IDs",
            "No Airbnb login",
        ):
            self.assertIn(word.lower(), desc.lower())

    def test_frontmatter_is_yaml_safe(self):
        try:
            import yaml
        except ImportError:
            return
        meta = yaml.safe_load(self.front)
        self.assertEqual(meta["name"], "airbnb-listing-details-scraper")
        self.assertEqual(meta["license"], "MIT")
        self.assertTrue(meta["description"])

    def test_license(self):
        self.assertEqual(self.meta.get("license"), "MIT")
        self.assertIn("MIT License", (ROOT / "LICENSE").read_text(encoding="utf-8"))

    def test_progressive_disclosure(self):
        self.assertLess(len(self.text.splitlines()), 220)
        for ref in (
            "references/actor-inputs.md",
            "references/output-fields.md",
            "references/airbnb-notes.md",
            "examples/input-two-rooms.json",
            "examples/input-single-room-no-calendar.json",
            "examples/input-business-details.json",
            "examples/input-missing-room.json",
            "examples/input-invalid-search-url.json",
            "examples/two-rooms-sample-output.json",
            "examples/no-calendar-sample-output.json",
            "examples/business-details-sample-output.json",
            "examples/missing-room-sample-output.json",
        ):
            self.assertIn(ref, self.body)
            self.assertTrue((SKILL_DIR / ref).is_file(), f"missing {ref}")

    def test_public_prose_hygiene(self):
        for path in [
            SKILL_MD,
            ROOT / "README.md",
            ROOT / "llms.txt",
            ROOT / "schema.jsonld",
            SKILL_DIR / "references" / "actor-inputs.md",
            SKILL_DIR / "references" / "output-fields.md",
            SKILL_DIR / "references" / "airbnb-notes.md",
            *sorted(EXAMPLES.glob("*.json")),
        ]:
            text = path.read_text(encoding="utf-8")
            self.assertNotIn("\u2014", text, f"em dash in {path.name}")
            self.assertNotIn("\u2013", text, f"en dash in {path.name}")
            lower = text.lower()
            for bad in PROHIBITED:
                self.assertNotIn(bad, lower, f"{bad} in {path.name}")
            for invisible in ("\u200b", "\u200c", "\u200d", "\ufeff"):
                self.assertNotIn(invisible, text, f"invisible char in {path.name}")

    def test_attribution_and_cost(self):
        self.assertIn("from $1.80 / 1,000 listings", self.text)
        combined = "\n".join((
            self.text,
            (ROOT / "README.md").read_text(encoding="utf-8"),
            (SKILL_DIR / "references" / "actor-inputs.md").read_text(encoding="utf-8"),
        ))
        for needle in (
            ACTOR_URL, MCP_URL, "Ep0Zx7cMLlwR1FN97", "1.0.11",
            "E7h2WDeoFq5GjO7vE", "0.0035", "0.003", "0.0025", "0.0018",
            "0.00005", "0.00355", "0.00705", "0.01055", "0.03505",
            "from $1.80 / 1,000 listings", "2026-11-21T16:45:38.000Z",
            "maxTotalChargeUsd", "calendarMonths", "includeCalendar",
            "includeBusinessDetails", "proxyConfiguration", "LIMITED_PERMISSIONS",
            "datasets.write", "2026-12-30",
        ):
            self.assertIn(needle, combined, needle)

    def test_documented_traps(self):
        inputs = (SKILL_DIR / "references" / "actor-inputs.md").read_text(encoding="utf-8")
        notes = (SKILL_DIR / "references" / "airbnb-notes.md").read_text(encoding="utf-8")
        out = (SKILL_DIR / "references" / "output-fields.md").read_text(encoding="utf-8")
        for needle in (
            "H0UnqmFyfIfy1XUV8", "UaTTKO605dh4H5jJj", "BvO2OUmY4BeIU5lgV",
            "pDapyJnjmaywE79Kd", "dcYDxeRNytoCesEOl", "YfbXS6sWBwMjKBGEm",
            "NdVlYfOWG1lP52LYz", "ihyNGXC1VN9Dc92Kf", "p2qoU8udZigAOm0Ul",
            "not found (removed, private or never existed)", "Elm Packages",
            "75 seconds", "3 at a time", "residential DE", "readViaEu",
        ):
            self.assertIn(needle, inputs + notes + out, needle)
        for needle in ("410", "robots.txt", "LandingPageStaysQuery", "data-deferred-state-0"):
            self.assertIn(needle, notes, needle)
        for field in ROW_FIELDS:
            self.assertIn(f"`{field}`", out, field)


class BundleTests(unittest.TestCase):
    def test_jsonld_schema_valid(self):
        schema = json.loads((ROOT / "schema.jsonld").read_text(encoding="utf-8"))
        self.assertEqual(schema.get("@context"), "https://schema.org")
        self.assertEqual(schema.get("@type"), "SoftwareSourceCode")
        self.assertEqual(schema["isBasedOn"]["url"], ACTOR_URL)
        self.assertEqual(schema["codeRepository"],
                         "https://github.com/benthepythondev00/airbnb-listing-details-scraper-skill")
        self.assertEqual(schema["datePublished"], "2026-12-30")
        self.assertEqual(schema["license"], "https://opensource.org/licenses/MIT")
        self.assertNotIn("HowTo", json.dumps(schema))
        self.assertNotIn("FAQPage", json.dumps(schema))

    def test_snapshot_contract(self):
        snap = json.loads((ROOT / "data" / "actor.json").read_text(encoding="utf-8"))
        self.assertEqual(snap["actor"], "benthepythondev/airbnb-listing-details-scraper")
        self.assertEqual(snap["actor_id"], "Ep0Zx7cMLlwR1FN97")
        self.assertEqual(snap["name"], "airbnb-listing-details-scraper")
        self.assertEqual(snap["store_url"], ACTOR_URL)
        self.assertEqual(snap["mcp_url"], MCP_URL)
        self.assertTrue(snap["is_public"])
        self.assertTrue(snap["is_listed"])
        self.assertFalse(snap["is_deprecated"])
        self.assertEqual(snap["actor_permission_level"], "LIMITED_PERMISSIONS")
        self.assertEqual(snap["pricing_model"], "PAY_PER_EVENT")
        self.assertEqual(snap["pricing_effective_since"], "2026-11-21T16:45:38.000Z")
        self.assertEqual(snap["categories"], ["REAL_ESTATE", "TRAVEL", "LEAD_GENERATION"])
        events = {e["event"]: e for e in snap["pricing_events"]}
        self.assertEqual(set(events), {"apify-actor-start", "listing"})
        self.assertEqual(events["listing"]["price_usd"], 0.0035)
        self.assertEqual(events["listing"]["tier_prices_usd"], {
            "FREE": 0.0035, "BRONZE": 0.003, "SILVER": 0.0025, "GOLD": 0.0018,
        })
        self.assertEqual(events["apify-actor-start"]["price_usd"], 0.00005)
        self.assertEqual(snap["scheduled_pricing"], [])
        self.assertEqual(len(snap["pricing_records"]), 3)
        self.assertEqual(
            [r["started_at"] for r in snap["pricing_records"]],
            ["2026-07-15T11:01:11.615Z", "2026-08-02T09:42:00.000Z",
             "2026-11-21T16:45:38.000Z"],
        )
        self.assertEqual(snap["pricing_records"][0]["events"],
                         ["apify-actor-start", "apify-default-dataset-item"])
        self.assertEqual(snap["pricing_records"][2]["events"],
                         ["apify-actor-start", "listing"])
        build = snap["latest_build"]
        self.assertEqual(build["build_id"], "E7h2WDeoFq5GjO7vE")
        self.assertEqual(build["build_number"], "1.0.11")
        self.assertEqual(build["min_memory_mbytes"], 256)
        self.assertEqual(build["max_memory_mbytes"], 1024)
        self.assertEqual(snap["input_keys"], [
            "calendarMonths", "currency", "includeBusinessDetails",
            "includeCalendar", "locale", "proxyConfiguration", "startUrls",
        ])
        self.assertEqual(snap["input_start_urls"]["default"], [
            {"url": "https://www.airbnb.com/rooms/22715002"},
        ])
        self.assertEqual(snap["input_start_urls"]["editor"], "requestListSources")
        self.assertEqual(snap["input_calendar_months"], {
            "type": "integer", "default": 12, "minimum": 1, "maximum": 12,
        })
        self.assertEqual(snap["default_run_options"], {
            "build": "latest", "memory_mbytes": 256, "timeout_secs": 3600,
        })
        self.assertEqual(snap["run_permissions"], ["datasets.write"])
        self.assertIsNone(snap["standby_url"])

    def test_input_schema_summary(self):
        schema = json.loads((ROOT / "data" / "actor.json").read_text(encoding="utf-8"))["input_schema"]
        self.assertEqual(schema["includeCalendar"]["default"], True)
        self.assertEqual(schema["includeBusinessDetails"]["default"], False)
        self.assertEqual(schema["currency"]["default"], "USD")
        self.assertEqual(schema["locale"]["default"], "en")
        self.assertEqual(schema["proxyConfiguration"]["default"], {"useApifyProxy": False})
        self.assertEqual(schema["proxyConfiguration"]["editor"], "proxy")

    def test_effective_pricing_selection(self):
        infos = [
            {"pricingModel": "PAY_PER_EVENT", "startedAt": "2026-08-02T09:42:00.000Z"},
            {"pricingModel": "PAY_PER_EVENT", "startedAt": "2026-11-21T16:45:38.000Z"},
        ]
        self.assertEqual(
            gs.effective_pricing_info(infos)["startedAt"], "2026-11-21T16:45:38.000Z")
        future = [
            {"pricingModel": "PAY_PER_EVENT", "startedAt": "2026-11-21T16:45:38.000Z"},
            {"pricingModel": "PAY_PER_EVENT", "startedAt": "2099-01-01T00:00:00.000Z"},
        ]
        self.assertEqual(
            gs.effective_pricing_info(future)["startedAt"], "2026-11-21T16:45:38.000Z")
        self.assertIsNone(gs.effective_pricing_info([]))

    def test_parse_input_schema_from_build(self):
        sample = {
            "inputSchema": json.dumps({
                "properties": {
                    "startUrls": {
                        "type": "array",
                        "default": [{"url": "https://www.airbnb.com/rooms/22715002"}],
                        "prefill": [{"url": "https://www.airbnb.com/rooms/22715002"}],
                        "editor": "requestListSources",
                    },
                    "calendarMonths": {"type": "integer", "default": 12,
                                       "minimum": 1, "maximum": 12},
                    "currency": {"type": "string", "default": "USD"},
                }
            })
        }
        keys, start_urls, months, summary = gs.parse_input_schema(sample)
        self.assertEqual(keys, ["calendarMonths", "currency", "startUrls"])
        self.assertEqual(start_urls["default"], [{"url": "https://www.airbnb.com/rooms/22715002"}])
        self.assertEqual(months["maximum"], 12)
        self.assertEqual(summary["currency"]["default"], "USD")
        definition_only = {
            "inputSchema": None,
            "actorDefinition": {"input": sample["inputSchema"] and json.loads(sample["inputSchema"])},
        }
        keys2, _, _, _ = gs.parse_input_schema(definition_only)
        self.assertEqual(keys2, keys)


class ScriptTests(unittest.TestCase):
    def make_args(self, **over):
        base = dict(
            room=None, include_calendar=True,
            calendar_months=12, include_business_details=False,
            currency="USD", locale="en", memory_mbytes=256, timeout=300,
            max_charge_usd=None, dry_run=True, output=None,
            min_rating=None, max_rating=None, min_reviews=None,
            min_guests=None, max_guests=None, min_bedrooms=None,
            max_bedrooms=None, min_beds=None, min_bathrooms=None,
            property_type=None, room_type=None, superhost=False,
            guest_favorite=False, business_host=False, pets_allowed=False,
            amenities=None, min_available_nights=None,
            min_unavailable_share=None, max_unavailable_share=None,
            calendar_status=None, complete_only=False, contains=None,
            sort=None, desc=False, limit=None,
        )
        base.update(over)
        return __import__("argparse").Namespace(**base)

    def test_room_id_parsing(self):
        self.assertEqual(q.room_id("https://www.airbnb.com/rooms/22715002?adults=2"), "22715002")
        self.assertEqual(q.room_id("https://www.airbnb.de/rooms/plus/123456"), "123456")
        self.assertEqual(q.room_id("https://www.airbnb.co.uk/rooms/987654"), "987654")
        self.assertEqual(q.room_id("https://airbnb.com/rooms/42"), "42")
        self.assertEqual(q.room_id(" 22715002 "), "22715002")
        self.assertIsNone(q.room_id("https://www.airbnb.com/s/Lisbon/homes"))
        self.assertIsNone(q.room_id("https://x.com/rooms/1"))
        self.assertIsNone(q.room_id("not a room"))

    def test_parse_rooms_default_and_dedupe(self):
        self.assertEqual(q.parse_rooms(None), ["22715002"])
        self.assertEqual(q.parse_rooms([]), ["22715002"])
        self.assertEqual(
            q.parse_rooms(["22715002", "https://www.airbnb.de/rooms/22715002",
                           {"url": "https://www.airbnb.com/rooms/1792731572773594589"}]),
            ["22715002", "1792731572773594589"],
        )
        with self.assertRaises(ValueError) as ctx:
            q.parse_rooms(["https://www.airbnb.com/s/Lisbon/homes"])
        self.assertIn("Search page links are not room links", str(ctx.exception))

    def test_build_payload_defaults_and_explicit_keys(self):
        payload, rooms = q.build_payload(self.make_args())
        self.assertEqual(rooms, ["22715002"])
        self.assertEqual(payload, {
            "startUrls": [{"url": "https://www.airbnb.com/rooms/22715002"}],
            "includeCalendar": True,
            "calendarMonths": 12,
            "includeBusinessDetails": False,
            "currency": "USD",
            "locale": "en",
            "proxyConfiguration": {"useApifyProxy": False},
        })

        payload, rooms = q.build_payload(self.make_args(
            room=["22715002", "https://www.airbnb.co.uk/rooms/1792731572773594589?x=1"],
            include_calendar=False, calendar_months=6,
            include_business_details=True, currency="eur", locale="en-GB",
            memory_mbytes=1024,
        ))
        self.assertEqual(rooms, ["22715002", "1792731572773594589"])
        self.assertEqual(payload, {
            "startUrls": [
                {"url": "https://www.airbnb.com/rooms/22715002"},
                {"url": "https://www.airbnb.com/rooms/1792731572773594589"},
            ],
            "includeCalendar": False,
            "calendarMonths": 6,
            "includeBusinessDetails": True,
            "currency": "EUR",
            "locale": "en-GB",
            "proxyConfiguration": {"useApifyProxy": False},
        })

    def test_build_payload_validation(self):
        for bad in (
            dict(room=["https://www.airbnb.com/s/Lisbon/homes"]),
            dict(room=["bad"]),
            dict(calendar_months=0),
            dict(calendar_months=13),
            dict(currency="US"),
            dict(currency="USDD"),
            dict(locale="de"),
            dict(locale="fr"),
            dict(locale="en_US"),
            dict(memory_mbytes=128),
            dict(memory_mbytes=2048),
        ):
            with self.assertRaises(ValueError, msg=str(bad)):
                q.build_payload(self.make_args(**bad))
        many = [str(100000 + i) for i in range(91)]
        with self.assertRaises(ValueError) as ctx:
            q.build_payload(self.make_args(room=many))
        self.assertIn("at most 90", str(ctx.exception))

    def test_cost_math(self):
        self.assertEqual(q.actor_start_events(256), 1)
        self.assertEqual(q.actor_start_events(1024), 1)
        self.assertEqual(q.actor_start_events(2048), 2)
        self.assertEqual(q.estimate_cost(1, 256), 0.00355)
        self.assertEqual(q.estimate_cost(2, 256), 0.00705)
        self.assertEqual(q.estimate_cost(3, 512), 0.01055)
        self.assertEqual(q.estimate_cost(10, 1024), 0.03505)
        self.assertEqual(q.cost_cap(1, 256), 0.00455)
        self.assertEqual(q.cost_cap(2, 256), 0.00805)
        self.assertEqual(q.cost_cap(3, 256), 0.01155)
        self.assertEqual(q.cost_cap(10, 256), 0.03605)
        self.assertEqual(q.cost_cap(10, 256, 0.5), 0.5)
        with self.assertRaises(ValueError):
            q.cost_cap(1, 256, 0)
        with self.assertRaises(ValueError):
            q.cost_cap(1, 256, -1)
        with self.assertRaises(ValueError):
            q.cost_cap(1, 256, float("nan"))

    def test_request_url_and_bounds(self):
        url = q.request_url(0.00455, 300, 256)
        parsed = urllib.parse.urlparse(url)
        query = urllib.parse.parse_qs(parsed.query)
        self.assertEqual(
            parsed.path,
            "/v2/acts/benthepythondev~airbnb-listing-details-scraper/run-sync-get-dataset-items",
        )
        self.assertEqual(parsed.netloc, "api.apify.com")
        self.assertEqual(query["timeout"], ["300"])
        self.assertEqual(query["memory"], ["256"])
        self.assertEqual(query["maxTotalChargeUsd"], ["0.00455"])
        for kwargs in (dict(timeout=60), dict(timeout=301), dict(memory_mbytes=128),
                       dict(memory_mbytes=2048)):
            args = dict(cap=0.00455, timeout=300, memory_mbytes=256)
            args.update(kwargs)
            with self.assertRaises(ValueError, msg=str(kwargs)):
                q.request_url(**args)

    def test_local_filters_and_sorting(self):
        rows = json.loads(
            (EXAMPLES / "two-rooms-sample-output.json").read_text(encoding="utf-8")
        )
        rows.append({
            "type": "listing", "listingId": "90001", "url": "https://www.airbnb.com/rooms/90001",
            "title": "Cabin with lake view", "description": "Quiet cabin", "propertyType": "Entire cabin",
            "roomType": "ENTIRE_HOME", "guests": 6, "bedrooms": 3, "beds": 4, "bathrooms": 2,
            "rating": 4.6, "reviewsCount": 250,
            "categoryRatings": {"cleanliness": 4.8},
            "ratingDistribution": {"5": 0.8},
            "reviewTopics": [],
            "isGuestFavorite": True, "isNewListing": True,
            "host": {"isSuperhost": True},
            "hostType": "business", "hostBusiness": {"businessName": "Lake Stays"},
            "amenities": ["Wifi", "Kitchen", "Free parking"],
            "amenitiesNotIncluded": [],
            "houseRules": ["No smoking"], "petsAllowed": True,
            "highlights": [], "photos": ["https://example.com/1.jpg"],
            "minimumNights": 3, "calendar": {"minimumNights": 3, "nightsChecked": 100,
                                              "availableNights": 40, "unavailableShare": 0.6},
            "calendarStatus": "ok", "businessDetailsStatus": "ok", "missingFields": [],
            "scrapedAt": "2026-12-30T00:00:00+00:00",
        })
        ids = lambda out: [r.get("listingId") for r in out]
        self.assertEqual(len(q.local_filters(rows)), 3)
        self.assertEqual(ids(q.local_filters(rows, min_rating=4.8)), ["22715002", "1792731572773594589"])
        self.assertEqual(ids(q.local_filters(rows, max_rating=4.7)), ["90001"])
        self.assertEqual(ids(q.local_filters(rows, min_rating=4.8, max_rating=4.9)), ["1792731572773594589"])
        self.assertEqual(ids(q.local_filters(rows, min_reviews=10)), ["22715002", "1792731572773594589", "90001"])
        self.assertEqual(ids(q.local_filters(rows, min_reviews=100)), ["22715002", "90001"])
        self.assertEqual(ids(q.local_filters(rows, min_guests=5)), ["90001"])
        self.assertEqual(ids(q.local_filters(rows, max_guests=4)), ["22715002", "1792731572773594589"])
        self.assertEqual(ids(q.local_filters(rows, min_bedrooms=2)), ["22715002", "90001"])
        self.assertEqual(ids(q.local_filters(rows, max_bedrooms=1)), ["1792731572773594589"])
        self.assertEqual(ids(q.local_filters(rows, min_beds=3)), ["22715002", "90001"])
        self.assertEqual(ids(q.local_filters(rows, min_bathrooms=2)), ["22715002", "90001"])
        self.assertEqual(ids(q.local_filters(rows, property_type="cabin")), ["90001"])
        self.assertEqual(ids(q.local_filters(rows, room_type="entire_home")), ["22715002", "1792731572773594589", "90001"])
        self.assertEqual(ids(q.local_filters(rows, superhost=True)), ["22715002", "90001"])
        self.assertEqual(ids(q.local_filters(rows, guest_favorite=True)), ["22715002", "90001"])
        self.assertEqual(ids(q.local_filters(rows, business_host=True)), ["90001"])
        self.assertEqual(ids(q.local_filters(rows, pets_allowed=True)), ["90001"])
        self.assertEqual(ids(q.local_filters(rows, amenities=["wifi", "kitchen"])),
                         ["22715002", "1792731572773594589", "90001"])
        self.assertEqual(ids(q.local_filters(rows, amenities=["free parking"])), ["90001"])
        self.assertEqual(ids(q.local_filters(rows, min_available_nights=100)), ["1792731572773594589"])
        self.assertEqual(ids(q.local_filters(rows, min_unavailable_share=0.5)), ["22715002", "90001"])
        self.assertEqual(ids(q.local_filters(rows, max_unavailable_share=0.3)), ["1792731572773594589"])
        self.assertEqual(ids(q.local_filters(rows, calendar_status="ok")),
                         ["22715002", "1792731572773594589", "90001"])
        self.assertEqual(ids(q.local_filters(rows, complete_only=True)),
                         ["22715002", "1792731572773594589", "90001"])
        self.assertEqual(ids(q.local_filters(rows, contains="cabin")), ["90001"])
        self.assertEqual(ids(q.local_filters(rows, contains="lisbon")),
                         ["22715002", "1792731572773594589"])
        # Sorting: nulls last in both directions.
        sparse = rows + [{
            "listingId": "90002", "title": None, "rating": None, "reviewsCount": 0,
            "calendar": {}, "calendarStatus": "unavailable",
        }]
        self.assertEqual(ids(q.local_filters(sparse, sort="rating", desc=True)),
                         ["22715002", "1792731572773594589", "90001", "90002"])
        self.assertEqual(ids(q.local_filters(sparse, sort="rating")),
                         ["90001", "1792731572773594589", "22715002", "90002"])
        self.assertEqual(ids(q.local_filters(sparse, sort="availableNights", desc=True)),
                         ["1792731572773594589", "22715002", "90001", "90002"])
        self.assertEqual(ids(q.local_filters(sparse, sort="title")),
                         ["22715002", "90001", "1792731572773594589", "90002"])
        self.assertEqual(ids(q.local_filters(sparse, sort="listingId")),
                         ["1792731572773594589", "22715002", "90001", "90002"])
        self.assertEqual(ids(q.local_filters(rows, sort="reviewsCount", desc=True, limit=2)),
                         ["22715002", "90001"])

    def test_run_request_http_shape(self):
        seen = {}

        class Handler(http.server.BaseHTTPRequestHandler):
            def log_message(self, *args):
                return

            def do_POST(self):
                length = int(self.headers.get("Content-Length") or 0)
                seen["path"] = self.path
                seen["auth"] = self.headers.get("Authorization")
                seen["ua"] = self.headers.get("User-Agent")
                seen["body"] = json.loads(self.rfile.read(length).decode())
                body = json.dumps([
                    {"type": "listing", "listingId": "22715002", "title": "Sample"},
                ]).encode()
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

        server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            base = f"http://127.0.0.1:{server.server_address[1]}/v2"
            payload, _ = q.build_payload(self.make_args())
            rows = q.run_request(payload, 0.00455, 90, "test-token", 256, base)
        finally:
            server.shutdown()
            server.server_close()
        self.assertEqual(rows[0]["listingId"], "22715002")
        parsed = urllib.parse.urlparse(seen["path"])
        query = urllib.parse.parse_qs(parsed.query)
        self.assertEqual(
            parsed.path,
            "/v2/acts/benthepythondev~airbnb-listing-details-scraper/run-sync-get-dataset-items",
        )
        self.assertEqual(query["timeout"], ["90"])
        self.assertEqual(query["memory"], ["256"])
        self.assertEqual(query["maxTotalChargeUsd"], ["0.00455"])
        self.assertEqual(seen["auth"], "Bearer test-token")
        self.assertEqual(seen["ua"], "airbnb-listing-details-scraper-skill/1.0")
        self.assertEqual(seen["body"], payload)

    def test_http_error_raises(self):
        class Handler(http.server.BaseHTTPRequestHandler):
            def log_message(self, *args):
                return

            def do_POST(self):
                body = b'{"error": {"message": "invalid token"}}'
                self.send_response(401)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

        server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            base = f"http://127.0.0.1:{server.server_address[1]}/v2"
            with self.assertRaises(RuntimeError) as ctx:
                q.run_request({}, 0.00455, 90, "bad-token", 256, base)
        finally:
            server.shutdown()
            server.server_close()
        self.assertIn("HTTP 401", str(ctx.exception))
        self.assertIn("invalid token", str(ctx.exception))
        self.assertIn("check APIFY_TOKEN", str(ctx.exception))

    def test_non_list_response_raises(self):
        class Handler(http.server.BaseHTTPRequestHandler):
            def log_message(self, *args):
                return

            def do_POST(self):
                body = b'{"error": "unexpected"}'
                self.send_response(200)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

        server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            base = f"http://127.0.0.1:{server.server_address[1]}/v2"
            with self.assertRaises(RuntimeError) as ctx:
                q.run_request({}, 0.00455, 90, "token", 256, base)
        finally:
            server.shutdown()
            server.server_close()
        self.assertIn("unexpected Apify response", str(ctx.exception))

    def test_cli_dry_run_default_and_complex(self):
        proc = subprocess.run(
            [sys.executable, str(SCRIPT), "--dry-run"],
            capture_output=True, text=True, check=True,
        )
        out = json.loads(proc.stdout)
        self.assertTrue(out["dry_run"])
        self.assertEqual(out["actor"], "benthepythondev~airbnb-listing-details-scraper")
        self.assertEqual(out["body"], {
            "startUrls": [{"url": "https://www.airbnb.com/rooms/22715002"}],
            "includeCalendar": True, "calendarMonths": 12,
            "includeBusinessDetails": False, "currency": "USD", "locale": "en",
            "proxyConfiguration": {"useApifyProxy": False},
        })
        self.assertEqual(out["rooms"], [
            {"listingId": "22715002", "url": "https://www.airbnb.com/rooms/22715002"},
        ])
        self.assertEqual(out["estimated_rows"], 1)
        self.assertEqual(out["actor_start_events"], 1)
        self.assertEqual(out["memory_mbytes"], 256)
        self.assertEqual(out["estimated_cost_usd"], 0.00355)
        self.assertEqual(out["max_total_charge_usd"], 0.00455)
        self.assertIn("timeout=300", out["request_url"])
        self.assertIn("memory=256", out["request_url"])
        self.assertIn("maxTotalChargeUsd=0.00455", out["request_url"])
        for needle in ("$0.0035", "$0.00005", "2026-11-21T16:45:38.000Z",
                       "maxTotalChargeUsd", "$0.001 buffer", "Local filters"):
            self.assertIn(needle, out["note"])

        proc = subprocess.run(
            [sys.executable, str(SCRIPT),
             "--room", "22715002", "--room", "https://www.airbnb.de/rooms/1792731572773594589",
             "--room", "22715002", "--no-calendar", "--calendar-months", "6",
             "--currency", "eur", "--locale", "en-GB",
             "--min-rating", "4.5", "--max-rating", "5", "--min-reviews", "10",
             "--min-guests", "2", "--max-guests", "8", "--min-bedrooms", "1",
             "--max-bedrooms", "4", "--min-beds", "1", "--min-bathrooms", "1",
             "--property-type", "entire", "--room-type", "ENTIRE_HOME",
             "--superhost", "--guest-favorite", "--business-host", "--pets-allowed",
             "--amenity", "wifi", "--amenity", "kitchen",
             "--min-available-nights", "10", "--min-unavailable-share", "0.1",
             "--max-unavailable-share", "0.9", "--calendar-status", "ok",
             "--complete-only", "--contains", "lisbon", "--sort", "availableNights",
             "--desc", "--limit", "5", "--max-charge-usd", "0.5",
             "--memory-mbytes", "1024", "--dry-run"],
            capture_output=True, text=True, check=True,
        )
        out = json.loads(proc.stdout)
        self.assertEqual(out["rooms"], [
            {"listingId": "22715002", "url": "https://www.airbnb.com/rooms/22715002"},
            {"listingId": "1792731572773594589", "url": "https://www.airbnb.com/rooms/1792731572773594589"},
        ])
        self.assertEqual(out["body"]["startUrls"], [
            {"url": "https://www.airbnb.com/rooms/22715002"},
            {"url": "https://www.airbnb.com/rooms/1792731572773594589"},
        ])
        self.assertFalse(out["body"]["includeCalendar"])
        self.assertEqual(out["body"]["calendarMonths"], 6)
        self.assertEqual(out["body"]["currency"], "EUR")
        self.assertEqual(out["body"]["locale"], "en-GB")
        self.assertEqual(out["estimated_rows"], 2)
        self.assertEqual(out["actor_start_events"], 1)
        self.assertEqual(out["memory_mbytes"], 1024)
        self.assertEqual(out["estimated_cost_usd"], 0.00705)
        self.assertEqual(out["max_total_charge_usd"], 0.5)
        lf = out["local_filters"]
        self.assertEqual(lf["min_rating"], 4.5)
        self.assertEqual(lf["max_rating"], 5.0)
        self.assertEqual(lf["min_reviews"], 10.0)
        self.assertEqual(lf["min_guests"], 2.0)
        self.assertEqual(lf["max_guests"], 8.0)
        self.assertEqual(lf["min_bedrooms"], 1.0)
        self.assertEqual(lf["max_bedrooms"], 4.0)
        self.assertEqual(lf["min_beds"], 1.0)
        self.assertEqual(lf["min_bathrooms"], 1.0)
        self.assertEqual(lf["property_type"], "entire")
        self.assertEqual(lf["room_type"], "ENTIRE_HOME")
        self.assertTrue(lf["superhost"])
        self.assertTrue(lf["guest_favorite"])
        self.assertTrue(lf["business_host"])
        self.assertTrue(lf["pets_allowed"])
        self.assertEqual(lf["amenities"], ["wifi", "kitchen"])
        self.assertEqual(lf["min_available_nights"], 10.0)
        self.assertEqual(lf["min_unavailable_share"], 0.1)
        self.assertEqual(lf["max_unavailable_share"], 0.9)
        self.assertEqual(lf["calendar_status"], "ok")
        self.assertTrue(lf["complete_only"])
        self.assertEqual(lf["contains"], "lisbon")
        self.assertEqual(lf["sort"], "availableNights")
        self.assertTrue(lf["desc"])
        self.assertEqual(lf["limit"], 5)

    def test_cli_invalid_options(self):
        cases = [
            (["--room", "https://www.airbnb.com/s/Lisbon/homes"], "Search page links are not room links"),
            (["--room", "not-a-room"], "--room must be an Airbnb room URL"),
            (["--calendar-months", "0"], "between 1 and 12"),
            (["--calendar-months", "13"], "between 1 and 12"),
            (["--currency", "EURO"], "three-letter currency"),
            (["--locale", "de"], "English locale"),
            (["--memory-mbytes", "128"], "between 256 and 1024"),
            (["--memory-mbytes", "2048"], "between 256 and 1024"),
            (["--timeout", "60"], "between 90 and 300"),
            (["--timeout", "301"], "between 90 and 300"),
            (["--max-charge-usd", "0"], "greater than 0"),
            (["--min-rating", "4", "--max-rating", "3"], "at most --max-rating"),
            (["--min-guests", "5", "--max-guests", "2"], "at most --max-guests"),
            (["--min-bedrooms", "4", "--max-bedrooms", "1"], "at most --max-bedrooms"),
            (["--limit", "0"], "at least 1"),
            (["--sort", "bogus"], ""),
        ]
        for argv, message in cases:
            proc = subprocess.run(
                [sys.executable, str(SCRIPT), *argv, "--dry-run"],
                capture_output=True, text=True,
            )
            self.assertEqual(proc.returncode, 2, argv)
            if message:
                self.assertIn(message, proc.stderr)

    def test_missing_token_and_no_token_flag(self):
        env = {k: v for k, v in os.environ.items() if k != "APIFY_TOKEN"}
        proc = subprocess.run(
            [sys.executable, str(SCRIPT), "--room", "22715002"],
            capture_output=True, text=True, env=env,
        )
        self.assertEqual(proc.returncode, 2)
        self.assertIn("APIFY_TOKEN", proc.stderr)
        proc = subprocess.run(
            [sys.executable, str(SCRIPT), "--token", "secret", "--dry-run"],
            capture_output=True, text=True,
        )
        self.assertEqual(proc.returncode, 2)
        self.assertIn("unrecognized arguments", proc.stderr)


class ExamplesTests(unittest.TestCase):
    def test_example_inputs(self):
        for name in (
            "input-two-rooms.json", "input-single-room-no-calendar.json",
            "input-business-details.json", "input-missing-room.json",
            "input-invalid-search-url.json",
        ):
            data = json.loads((EXAMPLES / name).read_text(encoding="utf-8"))
            self.assertEqual(set(data), INPUT_KEYS, name)
            self.assertEqual(data["proxyConfiguration"], {"useApifyProxy": False}, name)
        two = json.loads((EXAMPLES / "input-two-rooms.json").read_text(encoding="utf-8"))
        self.assertEqual(two["startUrls"], [
            {"url": "https://www.airbnb.com/rooms/22715002"},
            {"url": "https://www.airbnb.com/rooms/1792731572773594589"},
        ])
        self.assertTrue(two["includeCalendar"])
        self.assertFalse(two["includeBusinessDetails"])
        no_cal = json.loads(
            (EXAMPLES / "input-single-room-no-calendar.json").read_text(encoding="utf-8"))
        self.assertFalse(no_cal["includeCalendar"])
        self.assertEqual(no_cal["calendarMonths"], 6)
        self.assertEqual(no_cal["currency"], "EUR")
        biz = json.loads(
            (EXAMPLES / "input-business-details.json").read_text(encoding="utf-8"))
        self.assertTrue(biz["includeBusinessDetails"])
        self.assertEqual(biz["calendarMonths"], 3)
        missing = json.loads(
            (EXAMPLES / "input-missing-room.json").read_text(encoding="utf-8"))
        self.assertEqual(missing["startUrls"],
                         [{"url": "https://www.airbnb.com/rooms/999999999999999"}])
        invalid = json.loads(
            (EXAMPLES / "input-invalid-search-url.json").read_text(encoding="utf-8"))
        self.assertEqual(invalid["startUrls"],
                         [{"url": "https://www.airbnb.com/s/Lisbon/homes"}])

    def test_two_rooms_sample_rows(self):
        rows = json.loads(
            (EXAMPLES / "two-rooms-sample-output.json").read_text(encoding="utf-8"))
        self.assertEqual(len(rows), 2)
        for row in rows:
            self.assertEqual(set(row), ROW_FIELDS)
            self.assertEqual(set(row["host"]), HOST_FIELDS)
            self.assertEqual(set(row["calendar"]), CALENDAR_FIELDS)
            self.assertEqual(len(row["calendar"]["months"]), 12)
            self.assertEqual(row["type"], "listing")
            self.assertEqual(row["missingFields"], [])
            self.assertEqual(row["calendarStatus"], "ok")
            self.assertEqual(row["businessDetailsStatus"], "notRequested")
            self.assertEqual(row["hostType"], None)
            self.assertEqual(row["hostBusiness"], {})
            self.assertEqual(set(row["categoryRatings"]), {
                "cleanliness", "accuracy", "checkin", "communication", "location", "value",
            })
            self.assertEqual(set(row["ratingDistribution"]), {"1", "2", "3", "4", "5"})
            self.assertTrue(row["scrapedAt"].startswith("2026-12-30T04:12:55"))
        first, second = rows
        self.assertEqual([r["listingId"] for r in rows], ["22715002", "1792731572773594589"])
        self.assertEqual(first["url"], "https://www.airbnb.com/rooms/22715002")
        self.assertEqual(first["title"], "Big terrace apartment - Graça")
        self.assertEqual(first["guests"], 4)
        self.assertEqual(first["bedrooms"], 2)
        self.assertEqual(first["beds"], 3)
        self.assertEqual(first["bathrooms"], 2)
        self.assertEqual(first["rating"], 4.95)
        self.assertEqual(first["reviewsCount"], 426)
        self.assertEqual(first["host"]["name"], "Monique")
        self.assertTrue(first["host"]["isSuperhost"])
        self.assertEqual(first["host"]["responseRate"], "100%")
        self.assertEqual(first["calendar"]["nightsChecked"], 336)
        self.assertEqual(first["calendar"]["availableNights"], 82)
        self.assertEqual(first["calendar"]["unavailableShare"], 0.756)
        self.assertEqual(first["calendar"]["nextAvailableDate"], "2027-01-03")
        self.assertEqual(first["calendar"]["months"][0],
                         {"month": "2026-12", "nights": 2, "availableNights": 0})
        self.assertTrue(first["photos"][0].startswith("https://a0.muscache.com/im/pictures/"))
        self.assertEqual(second["listingId"], "1792731572773594589")
        self.assertEqual(second["url"], "https://www.airbnb.com/rooms/1792731572773594589")
        self.assertEqual(second["rating"], 4.82)
        self.assertEqual(second["reviewsCount"], 11)
        self.assertEqual(second["host"]["isSuperhost"], False)
        self.assertEqual(second["calendar"]["availableNights"], 246)
        self.assertEqual(second["calendar"]["unavailableShare"], 0.268)

    def test_no_calendar_sample_row(self):
        rows = json.loads(
            (EXAMPLES / "no-calendar-sample-output.json").read_text(encoding="utf-8"))
        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertEqual(len(row), 37)
        self.assertEqual(set(row), ROW_FIELDS - NO_CALENDAR_OMITTED)
        self.assertEqual(row["listingId"], "1792731572773594589")
        self.assertEqual(row["businessDetailsStatus"], "notRequested")
        self.assertTrue(row["scrapedAt"].startswith("2026-12-30T04:13:34"))

    def test_business_details_sample_row(self):
        rows = json.loads(
            (EXAMPLES / "business-details-sample-output.json").read_text(encoding="utf-8"))
        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertEqual(set(row), ROW_FIELDS)
        self.assertEqual(row["listingId"], "22715002")
        self.assertEqual(row["hostType"], "individual")
        self.assertEqual(row["hostBusiness"], {})
        self.assertEqual(row["businessDetailsStatus"], "ok")
        self.assertEqual(len(row["calendar"]["months"]), 3)
        self.assertEqual(row["calendar"]["months"][0]["month"], "2026-12")

    def test_missing_room_sample(self):
        rows = json.loads(
            (EXAMPLES / "missing-room-sample-output.json").read_text(encoding="utf-8"))
        self.assertEqual(rows, [])

    def test_output_docs_cover_nested_fields(self):
        out = (SKILL_DIR / "references" / "output-fields.md").read_text(encoding="utf-8")
        for field in HOST_FIELDS | CALENDAR_FIELDS:
            self.assertIn(f"`{field}`", out, field)
        for needle in ("40 top-level fields", "37 top-level fields", "businessDetailsRoute",
                       "notRead", "stoppedBy", "readViaEu", "euRouteFailed", "residential DE"):
            self.assertIn(needle, out, needle)

    def test_install_docs(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        llms = (ROOT / "llms.txt").read_text(encoding="utf-8")
        for text in (readme, llms):
            self.assertIn(
                "npx skills add benthepythondev00/airbnb-listing-details-scraper-skill "
                "--skill airbnb-listing-details-scraper -y", text)
            self.assertIn(ACTOR_URL, text)
            self.assertIn(MCP_URL, text)
            self.assertIn("from $1.80 / 1,000 listings", text)
            self.assertIn("APIFY_TOKEN", text)
        self.assertIn("SKILL.md", llms)
        self.assertIn("references/actor-inputs.md", llms)
        self.assertIn(
            "skills/airbnb-listing-details-scraper/scripts/query_airbnb_listings.py",
            readme)

    def test_publisher_config(self):
        text = (ROOT.parent / "publish.py").read_text(encoding="utf-8")
        for needle in (
            'OWNER = "benthepythondev00"',
            'REPO_NAME = "airbnb-listing-details-scraper-skill"',
            'SKILL_NAME = "airbnb-listing-details-scraper"',
            'ACTOR_URL = "https://apify.com/benthepythondev/airbnb-listing-details-scraper"',
            'MCP_URL = "https://mcp.apify.com/?tools=benthepythondev/airbnb-listing-details-scraper"',
            'ASSET_CHANNEL = "agent_skills_distribution"',
            'ASSET_SOURCE = "apify"',
            'ASSET_SLUG = "prd_63c9da22dcfe41d7"',
            'ASSET_PRODUCT_ID = "prd_63c9da22dcfe41d7"',
            "record_route", "127.0.0.1:8796", "npx", "maxTotalChargeUsd",
        ):
            self.assertIn(needle, text, needle)

    def test_bundle_scan(self):
        for path in ROOT.rglob("*"):
            if (not path.is_file() or ".git" in path.parts
                    or "__pycache__" in path.parts or path.suffix == ".pyc"
                    or path.name == ".gitignore" or "tests" in path.parts):
                continue
            text = path.read_text(encoding="utf-8", errors="ignore")
            lower = text.lower()
            for bad in PROHIBITED:
                self.assertNotIn(bad, lower, f"{bad} in {path.relative_to(ROOT)}")
            if path.suffix in (".md", ".txt", ".json", ".jsonld"):
                for ch in ("\u2014", "\u2013", "\u200b", "\u200c", "\u200d", "\ufeff"):
                    self.assertNotIn(ch, text, f"{ch!r} in {path.relative_to(ROOT)}")


if __name__ == "__main__":
    unittest.main()
