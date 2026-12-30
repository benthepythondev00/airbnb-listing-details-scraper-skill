#!/usr/bin/env python3
"""Run the Airbnb Listing Details & Calendar Scraper Apify Actor from the command line.

Standard library only. Prints Airbnb listing rows as JSON. Use --dry-run to see
the exact request payload, resolved room ids and cost cap without making a paid
call. Local filters run after the paid fetch and never reduce the billed row count.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ACTOR = "benthepythondev~airbnb-listing-details-scraper"
API_BASE = "https://api.apify.com/v2"
BASE = "https://www.airbnb.com"
DEFAULT_ROOM = "https://www.airbnb.com/rooms/22715002"

# Live Store pricing record checked 2026-12-30 (PAY_PER_EVENT, effective
# 2026-11-21T16:45:38.000Z, FREE tier). Paid plans pay less; FREE is the safe cap.
# shortcut: fixed 2026-12-30 Free tier rates, refresh when the live pricing record changes.
PRICE_PER_LISTING_USD = 0.0035
START_PRICE_USD = 0.00005
CAP_BUFFER_USD = 0.001

MIN_MEMORY_MBYTES = 256
MAX_MEMORY_MBYTES = 1024
DEFAULT_MEMORY_MBYTES = 256
MIN_CALENDAR_MONTHS = 1
MAX_CALENDAR_MONTHS = 12
DEFAULT_CALENDAR_MONTHS = 12
MIN_TIMEOUT_SECS = 90
MAX_TIMEOUT_SECS = 300
DEFAULT_TIMEOUT_SECS = 300
STOP_RESERVE_SECS = 75
MAX_ROOMS_SYNC = 90

ROOM_ID_RE = re.compile(r"airbnb\.[a-z.]+/rooms/(?:plus/)?(\d+)")
CURRENCY_RE = re.compile(r"^[A-Z]{3}$")
LOCALE_RE = re.compile(r"^en(-[A-Za-z]{2})?$")

SORT_CHOICES = (
    "rating",
    "reviewsCount",
    "guests",
    "bedrooms",
    "beds",
    "bathrooms",
    "availableNights",
    "unavailableShare",
    "minimumNights",
    "title",
    "listingId",
)


def _finite(value, flag: str) -> float:
    try:
        num = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{flag} must be a number") from exc
    if not math.isfinite(num):
        raise ValueError(f"{flag} must be a finite number")
    return num


def room_id(value: str) -> str | None:
    """Room id from an Airbnb room URL (any country domain, /rooms/<id> or /rooms/plus/<id>) or a bare id."""
    text = str(value or "").strip()
    if text.isdigit():
        return text
    match = ROOM_ID_RE.search(text)
    return match.group(1) if match else None


def parse_rooms(values: list[str] | None) -> list[str]:
    raw_values = list(values) if values else [DEFAULT_ROOM]
    ids: list[str] = []
    for raw in raw_values:
        rid = room_id(raw)
        if not rid:
            raise ValueError(
                "--room must be an Airbnb room URL (https://www.airbnb.com/rooms/<id>, "
                "any Airbnb country domain, /rooms/plus/<id>) or a bare room id; got "
                f"{str(raw)[:100]!r}. Search page links are not room links: collect room "
                "IDs with the Airbnb search Actor first."
            )
        if rid not in ids:
            ids.append(rid)
    return ids


def actor_start_events(memory_mbytes: int) -> int:
    """Actor Start bills one event per GB of memory with a minimum of one event."""
    return max(1, math.ceil(memory_mbytes / 1024))


def estimate_cost(
    rows: int,
    memory_mbytes: int = DEFAULT_MEMORY_MBYTES,
) -> float:
    starts = actor_start_events(memory_mbytes)
    return round(starts * START_PRICE_USD + rows * PRICE_PER_LISTING_USD, 5)


def cost_cap(
    rows: int,
    memory_mbytes: int = DEFAULT_MEMORY_MBYTES,
    max_charge_usd: float | None = None,
) -> float:
    if max_charge_usd is not None:
        val = _finite(max_charge_usd, "--max-charge-usd")
        if val <= 0:
            raise ValueError("--max-charge-usd must be greater than 0")
        return round(val, 5)
    return round(estimate_cost(rows, memory_mbytes) + CAP_BUFFER_USD, 5)


def build_payload(args: argparse.Namespace) -> tuple[dict, list[str]]:
    rooms = parse_rooms(getattr(args, "room", None))

    months = int(getattr(args, "calendar_months", DEFAULT_CALENDAR_MONTHS))
    if not MIN_CALENDAR_MONTHS <= months <= MAX_CALENDAR_MONTHS:
        raise ValueError(
            f"--calendar-months must be between {MIN_CALENDAR_MONTHS} and {MAX_CALENDAR_MONTHS}"
        )

    currency = str(getattr(args, "currency", "USD") or "USD").strip().upper()
    if not CURRENCY_RE.match(currency):
        raise ValueError("--currency must be a three-letter currency code such as USD or EUR")

    locale = str(getattr(args, "locale", "en") or "en").strip()
    if not LOCALE_RE.match(locale):
        raise ValueError(
            "--locale must be an English locale such as en or en-GB; non-English "
            "codes receive Airbnb's country-domain redirect page and land in notRead"
        )

    memory = int(getattr(args, "memory_mbytes", DEFAULT_MEMORY_MBYTES))
    if not MIN_MEMORY_MBYTES <= memory <= MAX_MEMORY_MBYTES:
        raise ValueError(
            f"--memory-mbytes must be between {MIN_MEMORY_MBYTES} and {MAX_MEMORY_MBYTES}"
        )

    if len(rooms) > MAX_ROOMS_SYNC:
        raise ValueError(
            f"--room accepts at most {MAX_ROOMS_SYNC} unique rooms per synchronous run; "
            "split larger batches or start an async Actor run"
        )

    # Every key is sent explicitly so schema defaults cannot add a hidden room,
    # calendar call or proxy route.
    payload = {
        "startUrls": [{"url": f"{BASE}/rooms/{rid}"} for rid in rooms],
        "includeCalendar": bool(getattr(args, "include_calendar", True)),
        "calendarMonths": months,
        "includeBusinessDetails": bool(getattr(args, "include_business_details", False)),
        "currency": currency,
        "locale": locale,
        "proxyConfiguration": {"useApifyProxy": False},
    }
    return payload, rooms


def _num(value):
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return float(value)
    return None


def _text(row: dict, keys: tuple[str, ...]) -> str:
    parts = []
    for key in keys:
        value = row.get(key)
        if value not in (None, ""):
            parts.append(str(value))
    return " ".join(parts).lower()


def _calendar_num(row: dict, key: str):
    calendar = row.get("calendar")
    if not isinstance(calendar, dict):
        return None
    return _num(calendar.get(key))


def _host_flag(row: dict, key: str) -> bool:
    host = row.get("host")
    return bool(isinstance(host, dict) and host.get(key) is True)


def _sort_value(row: dict, field: str):
    if field == "rating":
        return _num(row.get("rating"))
    if field == "reviewsCount":
        return _num(row.get("reviewsCount"))
    if field == "guests":
        return _num(row.get("guests"))
    if field == "bedrooms":
        return _num(row.get("bedrooms"))
    if field == "beds":
        return _num(row.get("beds"))
    if field == "bathrooms":
        return _num(row.get("bathrooms"))
    if field == "minimumNights":
        return _num(row.get("minimumNights"))
    if field == "availableNights":
        return _calendar_num(row, "availableNights")
    if field == "unavailableShare":
        return _calendar_num(row, "unavailableShare")
    return None


def local_filters(
    rows: list,
    min_rating: float | None = None,
    max_rating: float | None = None,
    min_reviews: float | None = None,
    min_guests: float | None = None,
    max_guests: float | None = None,
    min_bedrooms: float | None = None,
    max_bedrooms: float | None = None,
    min_beds: float | None = None,
    min_bathrooms: float | None = None,
    property_type: str | None = None,
    room_type: str | None = None,
    superhost: bool = False,
    guest_favorite: bool = False,
    business_host: bool = False,
    pets_allowed: bool = False,
    amenities: list[str] | None = None,
    min_available_nights: float | None = None,
    min_unavailable_share: float | None = None,
    max_unavailable_share: float | None = None,
    calendar_status: str | None = None,
    complete_only: bool = False,
    contains: str | None = None,
    sort: str | None = None,
    desc: bool = False,
    limit: int | None = None,
) -> list:
    type_needle = (property_type or "").strip().lower()
    room_needle = (room_type or "").strip().lower()
    status_needle = (calendar_status or "").strip().lower()
    contains_needle = (contains or "").strip().lower()
    wanted_amenities = [str(a).strip().lower() for a in (amenities or []) if str(a).strip()]

    kept = []
    for row in rows:
        if min_rating is not None:
            value = _num(row.get("rating"))
            if value is None or value < min_rating:
                continue
        if max_rating is not None:
            value = _num(row.get("rating"))
            if value is None or value > max_rating:
                continue
        if min_reviews is not None:
            value = _num(row.get("reviewsCount"))
            if value is None or value < min_reviews:
                continue
        if min_guests is not None:
            value = _num(row.get("guests"))
            if value is None or value < min_guests:
                continue
        if max_guests is not None:
            value = _num(row.get("guests"))
            if value is None or value > max_guests:
                continue
        if min_bedrooms is not None:
            value = _num(row.get("bedrooms"))
            if value is None or value < min_bedrooms:
                continue
        if max_bedrooms is not None:
            value = _num(row.get("bedrooms"))
            if value is None or value > max_bedrooms:
                continue
        if min_beds is not None:
            value = _num(row.get("beds"))
            if value is None or value < min_beds:
                continue
        if min_bathrooms is not None:
            value = _num(row.get("bathrooms"))
            if value is None or value < min_bathrooms:
                continue
        if type_needle and type_needle not in str(row.get("propertyType") or "").lower():
            continue
        if room_needle and str(row.get("roomType") or "").strip().lower() != room_needle:
            continue
        if superhost and not _host_flag(row, "isSuperhost"):
            continue
        if guest_favorite and row.get("isGuestFavorite") is not True:
            continue
        if business_host and str(row.get("hostType") or "").strip().lower() != "business":
            continue
        if pets_allowed and row.get("petsAllowed") is not True:
            continue
        if wanted_amenities:
            row_amenities = [str(a).lower() for a in (row.get("amenities") or [])]
            if not all(any(w in a for a in row_amenities) for w in wanted_amenities):
                continue
        if min_available_nights is not None:
            value = _calendar_num(row, "availableNights")
            if value is None or value < min_available_nights:
                continue
        if min_unavailable_share is not None:
            value = _calendar_num(row, "unavailableShare")
            if value is None or value < min_unavailable_share:
                continue
        if max_unavailable_share is not None:
            value = _calendar_num(row, "unavailableShare")
            if value is None or value > max_unavailable_share:
                continue
        if status_needle and str(row.get("calendarStatus") or "").strip().lower() != status_needle:
            continue
        if complete_only and row.get("missingFields") != []:
            continue
        if contains_needle and contains_needle not in _text(
                row, ("title", "description", "locationName", "propertyType")):
            continue
        kept.append(row)

    if sort == "title":
        kept.sort(key=lambda r: str(r.get("title") or "").lower(), reverse=desc)
        kept.sort(key=lambda r: r.get("title") is None)
    elif sort == "listingId":
        kept.sort(key=lambda r: str(r.get("listingId") or ""), reverse=desc)
        kept.sort(key=lambda r: r.get("listingId") is None)
    elif sort in SORT_CHOICES:
        if desc:
            kept.sort(key=lambda r: (
                _sort_value(r, sort) is None,
                -(_sort_value(r, sort) or 0),
            ))
        else:
            kept.sort(key=lambda r: (
                _sort_value(r, sort) is None,
                _sort_value(r, sort) or 0,
            ))
    if limit is not None:
        kept = kept[:limit]
    return kept


def request_url(cap: float, timeout: int, memory_mbytes: int, base: str = API_BASE) -> str:
    if not MIN_TIMEOUT_SECS <= timeout <= MAX_TIMEOUT_SECS:
        raise ValueError(
            f"--timeout must be between {MIN_TIMEOUT_SECS} and {MAX_TIMEOUT_SECS} seconds "
            f"(the Actor reserves {STOP_RESERVE_SECS} seconds to save progress)"
        )
    if not MIN_MEMORY_MBYTES <= memory_mbytes <= MAX_MEMORY_MBYTES:
        raise ValueError(
            f"--memory-mbytes must be between {MIN_MEMORY_MBYTES} and {MAX_MEMORY_MBYTES}"
        )
    query = urllib.parse.urlencode({
        "timeout": timeout,
        "memory": memory_mbytes,
        "maxTotalChargeUsd": f"{cap:.5f}",
    })
    return f"{base}/acts/{ACTOR}/run-sync-get-dataset-items?{query}"


def run_request(
    payload: dict,
    cap: float,
    timeout: int,
    token: str,
    memory_mbytes: int = DEFAULT_MEMORY_MBYTES,
    base: str = API_BASE,
) -> list:
    url = request_url(cap, timeout, memory_mbytes, base)
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        method="POST",
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "airbnb-listing-details-scraper-skill/1.0",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout + 30) as resp:
            body = resp.read().decode("utf-8")
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")[:600]
        hint = " (check APIFY_TOKEN)" if exc.code in (401, 403) else ""
        raise RuntimeError(f"Apify API HTTP {exc.code}{hint}: {detail}") from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f"Apify API request failed: {exc.reason}") from exc
    data = json.loads(body) if body.strip() else []
    if not isinstance(data, list):
        raise RuntimeError(f"unexpected Apify response: {body[:400]}")
    return data


def parse_args(argv: list[str]) -> argparse.Namespace:
    p = argparse.ArgumentParser(
        description="Run the Airbnb Listing Details & Calendar Scraper Apify Actor and print JSON listing rows.",
        epilog=(
            "Cost checked live 2026-12-30: $0.0035 per saved listing on the Apify Free "
            "plan (Bronze $0.003, Silver $0.0025, Gold and above $0.0018) plus a "
            "$0.00005 Actor Start event per started GB with a minimum of one event. "
            "The live build allows 256 to 1024 MB, so one start event is billed: "
            "1 room $0.00355, 2 rooms $0.00705, 3 rooms $0.01055, 10 rooms $0.03505 on "
            "Free. Rooms that cannot be read save no row and bill no listing event, "
            "but the start event still applies. State the estimate before a paid run "
            "and keep maxTotalChargeUsd. Local filters run after the paid fetch."
        ),
    )
    p.add_argument("--room", action="append", dest="room", default=None,
                   help="Airbnb room URL (any country domain, /rooms/<id> or /rooms/plus/<id>) "
                        "or bare room id; repeat for several rooms. Defaults to the sample room 22715002.")
    p.add_argument("--include-calendar", dest="include_calendar", action="store_true", default=True,
                   help="Read each room's availability calendar (default on; included in the listing price).")
    p.add_argument("--no-calendar", dest="include_calendar", action="store_false",
                   help="Skip the calendar call; omits calendar, calendarStatus and minimumNights.")
    p.add_argument("--calendar-months", type=int, default=DEFAULT_CALENDAR_MONTHS,
                   help="Months ahead starting with the current month, 1 to 12 (default 12).")
    p.add_argument("--include-business-details", action="store_true",
                   help="Read EU business-host trader details through an Apify residential proxy in Germany; "
                        "same listing price, needs residential proxy on the plan.")
    p.add_argument("--currency", default="USD",
                   help="Three-letter currency code passed to Airbnb (default USD).")
    p.add_argument("--locale", default="en",
                   help="English locale code such as en or en-GB (default en; non-English codes land in notRead).")
    p.add_argument("--memory-mbytes", type=int, default=DEFAULT_MEMORY_MBYTES,
                   help="Apify run memory in MB, 256 to 1024 (default 256, one start event).")
    p.add_argument("--timeout", type=int, default=DEFAULT_TIMEOUT_SECS,
                   help=f"Apify run timeout in seconds, {MIN_TIMEOUT_SECS} to {MAX_TIMEOUT_SECS} "
                        f"(default {DEFAULT_TIMEOUT_SECS}; the Actor reserves {STOP_RESERVE_SECS} seconds).")
    p.add_argument("--max-charge-usd", type=float,
                   help="Explicit maxTotalChargeUsd cap. Default is worst-case Free estimate plus a $0.001 buffer.")
    p.add_argument("--dry-run", action="store_true",
                   help="Print the request body, resolved rooms and cost cap without calling Apify.")
    p.add_argument("--output", default=None,
                   help="Write the returned JSON rows to this file.")
    p.add_argument("--min-rating", type=float, default=None,
                   help="Local filter: minimum overall rating, 0 to 5.")
    p.add_argument("--max-rating", type=float, default=None,
                   help="Local filter: maximum overall rating, 0 to 5.")
    p.add_argument("--min-reviews", type=float, default=None,
                   help="Local filter: minimum reviewsCount.")
    p.add_argument("--min-guests", type=float, default=None,
                   help="Local filter: minimum guest capacity.")
    p.add_argument("--max-guests", type=float, default=None,
                   help="Local filter: maximum guest capacity.")
    p.add_argument("--min-bedrooms", type=float, default=None,
                   help="Local filter: minimum bedrooms (0 is a studio).")
    p.add_argument("--max-bedrooms", type=float, default=None,
                   help="Local filter: maximum bedrooms.")
    p.add_argument("--min-beds", type=float, default=None,
                   help="Local filter: minimum beds.")
    p.add_argument("--min-bathrooms", type=float, default=None,
                   help="Local filter: minimum bathrooms (0.5 is a half-bath).")
    p.add_argument("--property-type", default=None,
                   help="Local filter: case-insensitive substring on propertyType.")
    p.add_argument("--room-type", default=None,
                   help="Local filter: exact roomType code such as ENTIRE_HOME or PRIVATE_ROOM.")
    p.add_argument("--superhost", action="store_true",
                   help="Local filter: keep only rows whose host is a Superhost.")
    p.add_argument("--guest-favorite", action="store_true",
                   help="Local filter: keep only rows flagged isGuestFavorite.")
    p.add_argument("--business-host", action="store_true",
                   help="Local filter: keep only rows with hostType business.")
    p.add_argument("--pets-allowed", action="store_true",
                   help="Local filter: keep only rows with petsAllowed true.")
    p.add_argument("--amenity", action="append", dest="amenities", default=None,
                   help="Local filter: required amenity name substring; repeat to require several.")
    p.add_argument("--min-available-nights", type=float, default=None,
                   help="Local filter: minimum calendar.availableNights.")
    p.add_argument("--min-unavailable-share", type=float, default=None,
                   help="Local filter: minimum calendar.unavailableShare (0 to 1).")
    p.add_argument("--max-unavailable-share", type=float, default=None,
                   help="Local filter: maximum calendar.unavailableShare (0 to 1).")
    p.add_argument("--calendar-status", choices=["ok", "empty", "unavailable"], default=None,
                   help="Local filter: exact calendarStatus.")
    p.add_argument("--complete-only", action="store_true",
                   help="Local filter: keep only rows with an empty missingFields array.")
    p.add_argument("--contains", default=None,
                   help="Local filter: case-insensitive substring on title, description, locationName or propertyType.")
    p.add_argument("--sort", choices=list(SORT_CHOICES), default=None,
                   help="Local sort after filtering.")
    p.add_argument("--desc", action="store_true",
                   help="Sort descending (null values stay last).")
    p.add_argument("--limit", type=int, default=None,
                   help="Local maximum rows to print or save after filtering and sorting.")
    return p.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(sys.argv[1:] if argv is None else argv)
    if args.limit is not None and args.limit < 1:
        print("error: --limit must be at least 1", file=sys.stderr)
        return 2
    try:
        for flag, value in (
            ("--min-rating", args.min_rating), ("--max-rating", args.max_rating),
            ("--min-reviews", args.min_reviews), ("--min-guests", args.min_guests),
            ("--max-guests", args.max_guests), ("--min-bedrooms", args.min_bedrooms),
            ("--max-bedrooms", args.max_bedrooms), ("--min-beds", args.min_beds),
            ("--min-bathrooms", args.min_bathrooms),
            ("--min-available-nights", args.min_available_nights),
            ("--min-unavailable-share", args.min_unavailable_share),
            ("--max-unavailable-share", args.max_unavailable_share),
        ):
            if value is not None:
                _finite(value, flag)
        if args.min_rating is not None and args.max_rating is not None and args.min_rating > args.max_rating:
            raise ValueError("--min-rating must be at most --max-rating")
        if args.min_guests is not None and args.max_guests is not None and args.min_guests > args.max_guests:
            raise ValueError("--min-guests must be at most --max-guests")
        if args.min_bedrooms is not None and args.max_bedrooms is not None and args.min_bedrooms > args.max_bedrooms:
            raise ValueError("--min-bedrooms must be at most --max-bedrooms")
        payload, rooms = build_payload(args)
        rows = len(rooms)
        memory = int(args.memory_mbytes)
        starts = actor_start_events(memory)
        estimate = estimate_cost(rows, memory)
        cap = cost_cap(rows, memory, args.max_charge_usd)
        url = request_url(cap, args.timeout, memory)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    local = {
        "min_rating": args.min_rating,
        "max_rating": args.max_rating,
        "min_reviews": args.min_reviews,
        "min_guests": args.min_guests,
        "max_guests": args.max_guests,
        "min_bedrooms": args.min_bedrooms,
        "max_bedrooms": args.max_bedrooms,
        "min_beds": args.min_beds,
        "min_bathrooms": args.min_bathrooms,
        "property_type": args.property_type,
        "room_type": args.room_type,
        "superhost": bool(args.superhost),
        "guest_favorite": bool(args.guest_favorite),
        "business_host": bool(args.business_host),
        "pets_allowed": bool(args.pets_allowed),
        "amenities": args.amenities or [],
        "min_available_nights": args.min_available_nights,
        "min_unavailable_share": args.min_unavailable_share,
        "max_unavailable_share": args.max_unavailable_share,
        "calendar_status": args.calendar_status,
        "complete_only": bool(args.complete_only),
        "contains": (args.contains or "").strip(),
        "sort": args.sort,
        "desc": bool(args.desc),
        "limit": args.limit,
    }

    if args.dry_run:
        out = {
            "dry_run": True,
            "actor": ACTOR,
            "body": payload,
            "rooms": [{"listingId": rid, "url": f"{BASE}/rooms/{rid}"} for rid in rooms],
            "request_url": url,
            "estimated_rows": rows,
            "actor_start_events": starts,
            "memory_mbytes": memory,
            "estimated_cost_usd": estimate,
            "max_total_charge_usd": cap,
            "local_filters": local,
            "note": (
                "Airbnb Listing Details & Calendar Scraper pricing checked live on "
                "2026-12-30: PAY_PER_EVENT since 2026-11-21T16:45:38.000Z. Free plan "
                "$0.0035 per saved listing (Bronze $0.003, Silver $0.0025, Gold, "
                "Platinum and Diamond $0.0018) plus $0.00005 per Actor Start event, "
                "one event per started GB with a minimum of one. The live build allows "
                "256 to 1024 MB, so one start event is billed. A removed or private room "
                "saves no row and bills no listing event, but the run start event still "
                "applies ($0.00005 on Free). maxTotalChargeUsd is the worst-case Free "
                "estimate plus a $0.001 buffer. All seven Actor inputs are sent "
                "explicitly with proxyConfiguration off. Local filters run after the "
                "paid fetch and do not lower the billed row count."
            ),
        }
        print(json.dumps(out, indent=2))
        return 0

    token = os.environ.get("APIFY_TOKEN")
    if not token:
        print("error: set APIFY_TOKEN in the environment", file=sys.stderr)
        return 2
    try:
        data = run_request(payload, cap, args.timeout, token, memory)
        data = local_filters(
            data,
            min_rating=args.min_rating,
            max_rating=args.max_rating,
            min_reviews=args.min_reviews,
            min_guests=args.min_guests,
            max_guests=args.max_guests,
            min_bedrooms=args.min_bedrooms,
            max_bedrooms=args.max_bedrooms,
            min_beds=args.min_beds,
            min_bathrooms=args.min_bathrooms,
            property_type=args.property_type,
            room_type=args.room_type,
            superhost=args.superhost,
            guest_favorite=args.guest_favorite,
            business_host=args.business_host,
            pets_allowed=args.pets_allowed,
            amenities=args.amenities,
            min_available_nights=args.min_available_nights,
            min_unavailable_share=args.min_unavailable_share,
            max_unavailable_share=args.max_unavailable_share,
            calendar_status=args.calendar_status,
            complete_only=args.complete_only,
            contains=args.contains,
            sort=args.sort,
            desc=args.desc,
            limit=args.limit,
        )
    except (RuntimeError, ValueError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    text = json.dumps(data, indent=2, ensure_ascii=False)
    if args.output:
        Path(args.output).write_text(text + "\n", encoding="utf-8")
        print(json.dumps({
            "rows": len(data),
            "output": args.output,
            "max_total_charge_usd": cap,
            "estimated_rows": rows,
        }))
    else:
        print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
