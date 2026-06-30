"""Fetch Trakt watch history for a single local day and write a CSV.

Usage:
    TRAKT_PIN=<pin> python3 today_history_csv.py [YYYY-MM-DD] [--tz=America/Chicago]
    python3 today_history_csv.py [YYYY-MM-DD]                # uses saved token, refreshes if needed
"""
import argparse
import csv
import sys
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

import trakt_common

TRAKT_API = trakt_common.TRAKT_API
DEFAULT_TZ = "America/Chicago"

FIELDS = [
    "watched_at_utc", "type", "title", "year", "season",
    "episode_number", "episode_title", "trakt_id", "imdb", "tmdb", "slug",
]


def row_for(item):
    data = item.get("movie") or item.get("show") or item.get("episode") or {}
    ep = item.get("episode") or {}
    ids = data.get("ids") or {}
    return {
        "watched_at_utc": item.get("watched_at", ""),
        "type": item.get("type", ""),
        "title": data.get("title", ""),
        "year": data.get("year", ""),
        "season": ep.get("season", ""),
        "episode_number": ep.get("number", ""),
        "episode_title": ep.get("title", ""),
        "trakt_id": ids.get("trakt", ""),
        "imdb": ids.get("imdb", ""),
        "tmdb": ids.get("tmdb", ""),
        "slug": ids.get("slug", ""),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("date", nargs="?", help="Local date YYYY-MM-DD (default: today in --tz)")
    ap.add_argument("--tz", default=DEFAULT_TZ, help=f"IANA timezone (default: {DEFAULT_TZ})")
    ap.add_argument("--out", help="Output CSV path (default: history_<date>_<tz>.csv)")
    args = ap.parse_args()

    tz = ZoneInfo(args.tz)
    local_day = datetime.strptime(args.date, "%Y-%m-%d").date() if args.date else datetime.now(tz).date()
    start_utc = datetime.combine(local_day, datetime.min.time(), tzinfo=tz).astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")
    end_utc = datetime.combine(local_day, datetime.max.time(), tzinfo=tz).astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.999Z")
    print(f"Local day {local_day} ({args.tz}) => UTC {start_utc} to {end_utc}", flush=True)

    client_id, client_secret, username = trakt_common.load_credentials()
    session = trakt_common.get_session(client_id, client_secret)

    rows = []
    for ct in ("movies", "episodes"):
        items = trakt_common.fetch_all(
            session,
            f"{TRAKT_API}/users/{username}/history/{ct}",
            params={"start_at": start_utc, "end_at": end_utc, "limit": 100},
        )
        rows.extend(row_for(i) for i in items)
        print(f"  {ct} +{len(items)}", flush=True)

    rows.sort(key=lambda r: r["watched_at_utc"])
    out_path = args.out or f"history_{local_day}_{args.tz.replace('/', '_')}.csv"
    with open(out_path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(rows)
    print(f"\nWrote {len(rows)} rows to {out_path}")


if __name__ == "__main__":
    main()
