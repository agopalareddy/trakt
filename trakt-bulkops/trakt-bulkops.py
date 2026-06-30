"""Trakt bulk-ops: remove duplicate plays or all plays from a specific date.

Forked from TheFacc/Trakt-BulkOps (credited in README). Refactored to use
the shared trakt_common module for auth and paginated history fetch.
"""
import json
import sys

import trakt_common

TRAKT_API = trakt_common.TRAKT_API
TYPE_LABELS = {"movies": "MOVIES", "episodes": "EPISODES"}
ENTRY_KEY = {"movies": "movie", "episodes": "episode"}


def _save_history(content_type, history):
    path = f"{content_type}.json"
    with open(path, "w") as f:
        json.dump(history, f, indent=4)
    print(f"History saved to {path}")


def _fetch_history(session, username, content_type):
    return trakt_common.fetch_all(
        session,
        f"{TRAKT_API}/users/{username}/history/{content_type}",
        params={"limit": 1000},
    )


def remove_duplicates(session, history, content_type, keep_per_day):
    """Delete duplicate plays. Keep oldest, or one per day if keep_per_day."""
    print(f"Removing {content_type} duplicates")
    entry_key = ENTRY_KEY[content_type]
    seen = {}  # trakt_id -> first-seen date
    duplicates = []
    for item in reversed(history):
        trakt_id = item[entry_key]["ids"]["trakt"]
        date = item["watched_at"].split("T")[0]
        if trakt_id in seen:
            if not keep_per_day or date == seen[trakt_id]:
                duplicates.append(item["id"])
        else:
            seen[trakt_id] = date
    if not duplicates:
        print(f"No {content_type} duplicates found")
        return
    print(f"{len(duplicates)} {content_type} duplicates to be removed")
    r = session.post(f"{TRAKT_API}/sync/history/remove", json={"ids": duplicates})
    r.raise_for_status()
    print(f"{len(duplicates)} {content_type} duplicates removed")


def remove_plays_from_date(session, history, content_type, date):
    """Interactively pick plays from `date` and delete them."""
    print(f"\nSearching for {content_type} plays from {date}")
    plays = [i for i in history if i["watched_at"].split("T")[0] == date]
    if not plays:
        print(f"No {content_type} plays from {date}")
        return

    while plays:
        print(f"{len(plays)} {content_type} plays found:")
        for idx, play in enumerate(plays):
            ts = play["watched_at"]
            if content_type == "movies":
                m = play["movie"]
                print(f"[{idx}] {ts} - {m['title']} ({m.get('year', 'Unknown Year')})")
            else:
                show = play.get("show") or {}
                ep = play["episode"]
                print(
                    f"[{idx}] {ts} - {show.get('title', '')} - "
                    f"S{ep['season']:02d}E{ep['number']:02d} - {ep.get('title', '')}"
                )
        print()
        print(" y   = remove all listed")
        print(" n   = cancel")
        print(" idx = keep those (e.g. '0 3 12'), re-show remaining")
        choice = input("Choose: ").strip().lower()
        if choice == "y":
            r = session.post(
                f"{TRAKT_API}/sync/history/remove",
                json={"ids": [p["id"] for p in plays]},
            )
            r.raise_for_status()
            print(f"{len(plays)} {content_type} plays removed")
            return
        if choice == "n":
            print("Cancelled.")
            return
        try:
            keep = {int(x) for x in choice.split()}
            plays = [p for i, p in enumerate(plays) if i in keep]
            if not plays:
                print("Nothing left. Exiting.")
                return
        except ValueError:
            print("Invalid input. y, n, or space-separated indexes.")


def _choose_target():
    print("\nTarget:")
    print(" [1] Movies only")
    print(" [2] Episodes only")
    print(" [3] Both")
    choice = input(" 1, 2, or 3: ").strip()
    return {"1": ["movies"], "2": ["episodes"], "3": ["movies", "episodes"]}.get(choice)


def main():
    client_id, client_secret, username = trakt_common.load_credentials()
    session = trakt_common.get_session(client_id, client_secret)
    print("Trakt session active.")

    print("\nOperation:")
    print(" [1] Remove duplicate plays")
    print(" [2] Remove plays from a specific date")
    op = input(" 1 or 2: ").strip()

    types = _choose_target()
    if not types:
        print("Invalid target. Enter 1, 2, or 3.")
        sys.exit(1)

    if op == "1":
        keep_per_day = input("\nKeep one entry per day? (y/n): ").strip().lower() == "y"
        for content_type in types:
            print(f"\n ***** {TYPE_LABELS[content_type]} *****")
            history = _fetch_history(session, username, content_type)
            _save_history(content_type, history)
            remove_duplicates(session, history, content_type, keep_per_day)
    elif op == "2":
        date = input("\nDate to remove plays from (YYYY-MM-DD): ").strip()
        for content_type in types:
            print(f"\n ***** {TYPE_LABELS[content_type]} *****")
            history = _fetch_history(session, username, content_type)
            _save_history(content_type, history)
            remove_plays_from_date(session, history, content_type, date)
    else:
        print("Invalid operation. Enter 1 or 2.")
        sys.exit(1)


if __name__ == "__main__":
    main()
