"""Shared trakt.tv helpers: credentials, OAuth (PIN + refresh), and paginated fetch.

Used by today_history_csv.py. The bulkops tool (trakt-bulkops.py) keeps its own
copy because it's vendored from upstream TheFacc/Trakt-BulkOps.
"""
import json
import os
import sys
import time

import requests

CREDENTIALS_FILE = "trakt_credentials.json"
TOKEN_FILE = "trakt_token.json"
TRAKT_API = "https://api.trakt.tv"
TOKEN_SKEW = 300  # refresh 5 min before expiry
TRAFFIC_DELAY = 1.05  # GET rate-limit headroom (1000 req / 5 min)


def load_credentials():
    with open(CREDENTIALS_FILE) as f:
        c = json.load(f)
    return c["client_id"], c["client_secret"], c["username"]


def _save_token(tok):
    with open(TOKEN_FILE, "w") as f:
        json.dump(tok, f, indent=2)
    try:
        os.chmod(TOKEN_FILE, 0o600)
    except OSError:
        pass


def _load_token():
    if not os.path.exists(TOKEN_FILE):
        return None
    with open(TOKEN_FILE) as f:
        return json.load(f)


def _post_token(data, label):
    r = requests.post(
        f"{TRAKT_API}/oauth/token",
        data=data,
        headers={"Accept": "application/json", "User-Agent": "trakt-common"},
    )
    if r.status_code != 200:
        print(f"{label} failed: {r.status_code} {r.text}", file=sys.stderr)
        return None
    return r.json()


def _pin_auth(client_id, client_secret):
    pin = os.environ.get("TRAKT_PIN")
    if not pin:
        print("No saved token and no TRAKT_PIN in env. Need PIN flow.", file=sys.stderr)
        sys.exit(1)
    tok = _post_token(
        {
            "code": pin,
            "client_id": client_id,
            "client_secret": client_secret,
            "redirect_uri": "urn:ietf:wg:oauth:2.0:oob",
            "grant_type": "authorization_code",
        },
        "auth",
    )
    if not tok:
        sys.exit(1)
    tok["created_at"] = int(time.time())
    _save_token(tok)
    print(f"Saved token to {TOKEN_FILE} (expires in ~{tok.get('expires_in', '?')}s)")
    return tok


def _refresh_auth(client_id, client_secret, refresh_token):
    tok = _post_token(
        {
            "refresh_token": refresh_token,
            "client_id": client_id,
            "client_secret": client_secret,
            "redirect_uri": "urn:ietf:wg:oauth:2.0:oob",
            "grant_type": "refresh_token",
        },
        "refresh",
    )
    if not tok:
        return None
    tok["created_at"] = int(time.time())
    _save_token(tok)
    return tok


def get_session(client_id, client_secret):
    """Return an authenticated requests.Session, refreshing or re-PINning as needed."""
    tok = _load_token()
    now = int(time.time())
    access = None
    if tok and tok.get("created_at") and tok.get("expires_in"):
        expires_at = tok["created_at"] + int(tok["expires_in"]) - TOKEN_SKEW
        if now < expires_at:
            access = tok["access_token"]
        elif tok.get("refresh_token"):
            print("Access token expired, refreshing...", flush=True)
            refreshed = _refresh_auth(client_id, client_secret, tok["refresh_token"])
            if refreshed:
                access = refreshed["access_token"]
    if not access:
        access = _pin_auth(client_id, client_secret)["access_token"]
    s = requests.Session()
    s.headers.update({
        "Content-Type": "application/json",
        "trakt-api-version": "2",
        "trakt-api-key": client_id,
        "Authorization": f"Bearer {access}",
    })
    return s


def fetch_all(session, url, params=None):
    """Fetch every page from a trakt endpoint that returns X-Pagination headers."""
    params = dict(params or {})
    params.setdefault("page", 1)
    params.setdefault("limit", 100)
    out = []
    while True:
        r = session.get(url, params=params)
        r.raise_for_status()
        out.extend(r.json())
        total = int(r.headers.get("X-Pagination-Page-Count", 1))
        if params["page"] >= total:
            break
        params["page"] += 1
        time.sleep(TRAFFIC_DELAY)
    return out
