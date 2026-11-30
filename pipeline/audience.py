#!/usr/bin/env python3
"""AUDIENCE (29 Nov, panel phase 5): who watches the EN channel, from the YouTube Analytics API.

Its own sign-in (yt-analytics.readonly + youtube.readonly), separate from publish.py's upload token:
  .venv/bin/python pipeline/audience.py auth     # once: browser opens, pick @liveshorts_gamez000, press Allow
  .venv/bin/python pipeline/audience.py fetch    # last 28 days -> output/perf/audience.json

What it reads (last 28 days, the channel as a whole): age x gender viewer share, top countries by views, traffic
sources, and the YouTube-search terms that brought views. The panel's Insights tab shows it and refreshes it in the
background twice a day; until the sign-in exists, Insights keeps using the saved Studio export.
"""
import argparse, json, os, sys, threading, time
from datetime import date, timedelta

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
TOKEN = os.path.join(ROOT, ".secrets", "youtube_token_analytics.json")
SCOPES = ["https://www.googleapis.com/auth/yt-analytics.readonly", "https://www.googleapis.com/auth/youtube.readonly"]
OUT = os.path.join(ROOT, "output", "perf", "audience.json")
STALE_S = 12 * 3600
_LOCK = threading.Lock()


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def _creds(interactive=False):
    from google.oauth2.credentials import Credentials
    from google.auth.transport.requests import Request
    import publish as P
    creds = Credentials.from_authorized_user_file(TOKEN, SCOPES) if os.path.exists(TOKEN) else None
    if creds and creds.expired and creds.refresh_token:
        creds.refresh(Request())
    if not creds or not creds.valid:
        if not interactive:
            return None
        from google_auth_oauthlib.flow import InstalledAppFlow
        creds = InstalledAppFlow.from_client_secrets_file(P.CLIENT, SCOPES).run_local_server(port=0, prompt="consent")
    with open(TOKEN, "w") as fh:
        fh.write(creds.to_json())
    os.chmod(TOKEN, 0o600)
    return creds


def connected():
    return os.path.exists(TOKEN)


def auth():
    from googleapiclient.discovery import build
    import publish as P
    creds = _creds(interactive=True)
    ch = build("youtube", "v3", credentials=creds, cache_discovery=False).channels().list(part="snippet", mine=True) \
        .execute().get("items", [])
    name = ch[0]["snippet"].get("customUrl", ch[0]["snippet"]["title"]) if ch else "?"
    want = P.load_accounts()["en"]["channel"]
    if name.lower() != want.lower():
        os.remove(TOKEN)
        sys.exit(f"Signed in as {name}, not {want}. Run auth again and pick the {want} channel.")
    log(f"analytics sign-in OK for {name}")
    fetch()


def _rows(yta, **kw):
    r = yta.reports().query(ids="channel==MINE", **kw).execute()
    cols = [h["name"] for h in r.get("columnHeaders", [])]
    return [dict(zip(cols, row)) for row in r.get("rows", []) or []]


def fetch():
    """Query the last 28 days and save them. Returns the saved dict (or raises)."""
    from googleapiclient.discovery import build
    creds = _creds()
    if not creds:
        raise RuntimeError("not connected: run .venv/bin/python pipeline/audience.py auth")
    yta = build("youtubeAnalytics", "v2", credentials=creds, cache_discovery=False)
    end = date.today()
    start = end - timedelta(days=28)
    span = {"startDate": start.isoformat(), "endDate": end.isoformat()}
    out = {"fetched": time.time(), "start": span["startDate"], "end": span["endDate"], "errors": {}}

    def q(key, **kw):
        try:
            out[key] = _rows(yta, **span, **kw)
        except Exception as ex:   # one failing report must not hide the others
            out[key], out["errors"][key] = [], (getattr(ex, "reason", None) or str(ex))[:300]

    q("age_gender", metrics="viewerPercentage", dimensions="ageGroup,gender", sort="gender,ageGroup")
    q("countries", metrics="views,estimatedMinutesWatched", dimensions="country", sort="-views", maxResults=10)
    q("traffic", metrics="views,estimatedMinutesWatched", dimensions="insightTrafficSourceType", sort="-views")
    q("search_terms", metrics="views", dimensions="insightTrafficSourceDetail",
      filters="insightTrafficSourceType==YT_SEARCH", sort="-views", maxResults=15)
    # 29 Nov: per-video retention (insights.top_videos joins it by video id as avg_view_pct)
    q("top_retention", metrics="views,averageViewDuration,averageViewPercentage", dimensions="video",
      sort="-views", maxResults=25)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    tmp = OUT + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    os.replace(tmp, OUT)
    return out


def load():
    try:
        with open(OUT, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return None


def refresh_if_stale():
    """Background refresh for the panel: at most one at a time, only when connected and the data is old."""
    if not connected() or not _LOCK.acquire(blocking=False):
        return
    try:
        d = load()
        age = time.time() - (d or {}).get("fetched", 0)
        if not d or age > STALE_S or (d.get("errors") and age > 15 * 60):   # failed fetch: retry after 15 min
            fetch()
    except Exception as ex:
        log(f"audience refresh failed: {ex}")
    finally:
        _LOCK.release()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["auth", "fetch", "show"])
    a = ap.parse_args()
    if a.cmd == "auth":
        auth()
    elif a.cmd == "fetch":
        d = fetch()
        log(f"saved {OUT}: " + ", ".join(f"{k} {len(d.get(k) or [])}" for k in ("age_gender", "countries", "traffic", "search_terms"))
            + (f" · errors {d['errors']}" if d["errors"] else ""))
    else:
        print(json.dumps(load(), indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
