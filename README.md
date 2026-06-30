# Google Saved Watchlist → trakt.tv Import Guide

A guide for getting your Google "Saved" / Google Play Movies &amp; TV watchlist into [trakt.tv](https://trakt.tv).

The official trakt importer accepts CSV and JSON, but its [format spec](https://trakt.tv/welcome/7) is strict and the Google Takeout exports don't match it. This guide covers the end-to-end workflow — including a workable LLM prompt for the conversion step.

---

## Prerequisites

- A [trakt.tv](https://trakt.tv/) account (free or VIP).
- A Google account with a saved watchlist (Google TV app, or legacy Google Play Movies &amp; TV).
- Access to any modern LLM with file/code understanding (Claude, GPT-4, Gemini, etc.). The conversion step needs reading several hundred titles, looking up IMDB IDs, and writing JSON/CSV.
- A text editor.

---

## Workflow

### 1. Export from Google Takeout

Go to <https://takeout.google.com>.

**Select both of these:**

- **"Saved"** — this is where the Google TV watchlist lives. Pick at minimum the "Saved" data; you can uncheck the other Saved categories (Recipes, Products, etc.) if you want a smaller archive.
- **"Google Play Movies and TV"** — this is the legacy watchlist, exported as a JSON file. **If your account was created after January 2024 you can skip this** — Google Play Movies &amp; TV is deprecated and newer Google TV accounts don't have this data.

For both, choose `.zip`, then click **Create export**. Google emails a download link within minutes to a few hours depending on archive size.

### 2. Examine the exports

Unzip the download. You'll get a folder tree:

```
Takeout/
├── Saved/
│   ├── Default list.csv         ← your TV/movie watchlist
│   ├── Default list (1).csv     ← a second export, if you have one
│   ├── Other categories...      ← Recipes, Products, etc. — ignore
│   └── ...
└── Google Play Movies and TV/
    └── takeout-.../
        └── Watchlist.json        ← legacy Play Movies &amp; TV watchlist
```

**Inspect before doing anything else.** Common things you'll see:

- The CSV `Default list*.csv` files have a `URL` column set to `https://www.google.com` for every row — placeholder, drop it.
- `Note`, `Tags`, `Comment` columns are usually empty — drop them.
- The JSON `Watchlist.json` has a top-level `items` array; each item has `title` and `added_time`.
- Some JSON rows are literal `{"title": "Unknown Item"}` placeholders — skip them.
- Titles can include a year in parentheses for disambiguation (e.g. `"The Wheel Of Time (2021)"`). Keep them — they're useful.
- Titles can be in Portuguese/Spanish for non-English exports (e.g. `Pulp Fiction: Tempo de Violência`). Use the original English IMDB ID.
- The same title can appear multiple times when you wanted different releases (Hairspray 1988 vs 2007, Tomb Raider 2001 vs 2018, etc.). The fix is per-row IMDB ID lookup, not adding a year column.

### 3. Convert with an LLM

The conversion is mechanical but tedious — look up the IMDB ID for each title, decide the type (`movie`/`show`), and emit CSV or JSON in the trakt format below. An LLM is the right tool.

**Sample prompt** (paste into Claude / GPT / Gemini, attach the source files):

```
I have a Google Takeout export of my movie/TV watchlist in these files:
- Default list.csv
- Default list(1).csv
- Watchlist.json

I need to convert them to the trakt.tv import format per the spec at
https://trakt.tv/welcome/7 (see full spec below).

For each title:
1. Look up the IMDB ID via web search (e.g. site:imdb.com <Title> <year>).
2. Decide type (movie or show). Series = show, films = movie.
3. If the same title appears multiple times in the source with no
   year annotation, assign by row order to the most common releases
   chronologically (e.g. Hairspray row 1 → 1988, row 2 → 2007).
   Flag this so I can verify.
4. Set watchlisted_at to today's date in ISO 8601 with Z suffix
   (e.g. "2024-05-20T10:00:00Z"). CSV-only items have no source date
   so use the conversion date.

CRITICAL: Every row MUST have watchlisted_at set. If watchlisted_at is
blank, trakt silently drops the row from the watchlist and only adds
it to history. I want these in my watchlist.

Output one CSV (matching the source structure) and one JSON, and a
short README listing any ambiguous picks so I can verify before import.

[then paste both the JSON Guidelines and CSV Guidelines from the
 trakt.tv spec — see "Trakt.tv format spec" below]
```

LLMs handle this in one shot for a few hundred titles. Expect the LLM to flag ~20 ambiguous picks (titles with no year hint that have multiple IMDB hits — `Forever`, `Star Trek`, `Thelma`, `Snowpiercer`, etc.) where it picked the most-likely mainstream version. Review those before importing.

### 4. Import to trakt.tv

Go to <https://trakt.tv/welcome/7> (or `Settings → Advanced → Import Data`). For each file:

1. Click **Choose File** and select the file.
2. Trakt parses it and shows a preview — confirm.
3. Click **Import**.
4. Wait for the success message. **Check the actual watchlist** (not just the toast) before uploading the next file, since watchlist additions are silent (no error if it worked, no clear error if it didn't).

Trakt dedupes across imports, so order doesn't matter. Multiple identical `imdb_id` rows in one file also dedupe. There's typically no waiting period for the watchlist to update.

**If the import page fails to load** (a known bug), the workaround is to navigate directly to <https://trakt.tv/welcome/7> while signed in.

### 5. Verify

Open your watchlist at <https://trakt.tv/watchlist> (or the relevant list) and spot-check a handful of titles, including any the LLM flagged as ambiguous. For ambiguous picks where you disagree with the LLM's choice, edit the file before re-running the import — or, post-import, find and remove the wrong entry on trakt directly and add the right one.

---

## After import: handling duplicates

The trakt v3 site has two built-in features that handle the same job the [`trakt-bulkops/`](./trakt-bulkops/) tool was written for. Use them first.

**`Settings → Behavior → Enable Multiple Plays` — turn it OFF.** This prevents duplicates from being created in the first place. Most duplicate-play problems come from scrobbling sources (e.g. Stremio's Trakt addon, media players that re-emit "playing" events on source switch) that don't dedupe. With this off, trakt ignores subsequent plays of the same item on the same day. This is the single best thing you can do.

**`Settings → Advanced → History Cleanup` — "Remove Rewatches" button.** If your history already has duplicates (e.g. you imported the same file twice, or the players above were on for a while), this button analyzes your history and lets you remove every duplicate in one click. It keeps the **oldest** watch per item, which is what you want.

**[`trakt-bulkops/`](./trakt-bulkops/) — for when the above aren't enough.** The bundled Python tool covers two cases the UI doesn't:

- **Bulk remove plays from a specific date** (e.g. "everything I watched on 2026-05-15 is junk, nuke it"). The History Cleanup only does rewatches, not date-range deletes.
- **Scriptable / headless** runs from the terminal without going through the web UI.

If your only need is removing existing duplicates, prefer the built-in "Remove Rewatches" button — it's faster, has a confirmation preview, and the UI description matches the behavior. Use trakt-bulkops for the date-range and headless cases.

---

## Trakt.tv format spec

The spec below is what trakt's custom importer expects. Copied from <https://trakt.tv/welcome/7>.

### CSV Guidelines

Your CSV file should contain a header row followed by one row per item to import.

**Fields**

- `id` — The ID can be a Trakt ID, IMDB ID, or TMDB ID. For TV shows it can also be a TVDB ID. Prefix with the service name: `trakt_id`, `imdb_id`, `tmdb_id`, `tvdb_id`.
- `type` — Specifies what the ID refers to. Optional but recommended. Values: `movie`, `episode`, `show`, `season`.
- `watched_at` (optional) — Date and time the item was watched. ISO 8601 format. Can be `"unknown"` to import with an unknown watch date. Omit if only adding to watchlist.
- `watchlisted_at` (optional) — Date and time the item was added to your watchlist. ISO 8601 format. Omit if only marking as watched.
- `rating` (optional) — Rating for the item. Must be a value from 1 to 10.
- `rated_at` (optional) — Date and time the item was rated. ISO 8601 format. Only parsed if a `rating` is also present.

**Example**

```csv
imdb_id,type,watched_at,watchlisted_at,rating,rated_at
tt0068646,movie,2024-10-25T20:00:00Z,2024-10-01T10:00:00Z,7,2024-10-25T21:00:00Z
tt15239678,movie,,2024-04-30T11:00:00Z,,
tt4281724,movie,2024-01-12T02:00:00Z,,,
```

### JSON Guidelines

Your JSON file should contain an array of objects. Each object represents an item to import.

**Fields**

- `"id": "string"` — The ID can be a Trakt ID, IMDB ID, or TMDB ID. For TV shows it can also be a TVDB ID. Prefix with the service name: `trakt_id`, `imdb_id`, `tmdb_id`, `tvdb_id`.
- `"type": "string"` — Specifies what the ID refers to. Optional but recommended. Values: `movie`, `episode`, `show`, `season`.
- `"watched_at": "string"` (optional) — Date and time the item was watched. ISO 8601 format. Can be `"unknown"` to import with an unknown watch date. Omit if only adding to watchlist.
- `"watchlisted_at": "string"` (optional) — Date and time the item was added to your watchlist. ISO 8601 format. Omit if only marking as watched.
- `"rating": "number"` (optional) — Rating for the item. Must be a value from 1 to 10.
- `"rated_at": "string"` (optional) — Date and time the item was rated. ISO 8601 format. Only parsed if a `rating` is also present.

**Example**

```json
[
  {
    "imdb_id": "tt0068646",
    "type": "movie",
    "watched_at": "2024-10-25T20:00:00Z",
    "watchlisted_at": "2024-10-01T10:00:00Z",
    "rating": 6,
    "rated_at": "2024-10-26T21:00:00Z"
  },
  {
    "imdb_id": "tt15239678",
    "type": "movie",
    "watchlisted_at": "2024-04-30T11:00:00Z",
    "rating": 9,
    "rated_at": "2024-10-25T21:00:00Z"
  },
  {
    "imdb_id": "tt4281724",
    "type": "movie",
    "watched_at": "2024-01-12T02:00:00Z"
  }
]
```

---

## Example output

See [`examples/`](./examples/) for a 3-row CSV and the equivalent JSON, both in valid trakt format. Use them as a sanity check after your LLM produces output.

---

## Common pitfalls

- **Blank `watchlisted_at` is silently dropped.** The most common failure mode: the LLM doesn't set `watchlisted_at`, trakt parses the row as "watched" with no date, and your watchlist is empty. Always confirm every row has `watchlisted_at` populated.
- **Non-ISO-8601 dates fail.** Trakt wants `YYYY-MM-DDTHH:MM:SSZ` (date-only `YYYY-MM-DD` is also accepted). Google Takeout's `added_time` field is `"Apr 28, 2023, 4:32:51 AM GMT"` — the LLM must convert it.
- **Same title, different year, different work.** Trakt doesn't take titles, it takes IMDB IDs. The fix is always IMDB ID lookup, not adding a year column to the title. Year-annotated source rows (e.g. `Tomb Raider (2018)`) map to the year-suffixed release; bare `Tomb Raider` maps to the original (2001).
- **Trakt backup files are NOT compatible.** The `.json` files in a trakt data export use a different (nested) schema. Re-importing a trakt backup needs a separate conversion step.
- **File size limit ~10MB.** Custom file uploads cap at 10MB. A typical personal watchlist is well under this; if you have thousands of items, split by type (movies vs shows) or alphabetically.
- **"Unknown Item" placeholders.** The Google Play Movies &amp; TV `Watchlist.json` often has rows with `title: "Unknown Item"` (deleted/unmatched entries). Drop them — they have no IMDB ID.
- **"Mrs. Doubtfire 2" and similar rumored titles** do not exist as released films even if the LLM is confident. Verify IMDB-year pairs that look unusual.
- **In-development titles** (e.g. `G.I. Joe: Ever Vigilant`) have an IMDB ID but no release year. The import works but the title shows as "in development" on trakt.

---

## License

MIT — see [LICENSE](./LICENSE).
