"""Twitch Helix helper (app token from .env; read-only public data).

  python pipeline/twitch_api.py clips kaicenat ludwig --days 30 --n 25   -> research/twitch/<login>_clips.json
"""
import argparse, datetime as dt, json, os, urllib.error, urllib.parse, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _env():
    return dict(l.strip().split("=", 1) for l in open(os.path.join(ROOT, ".env")) if "=" in l and not l.startswith("#"))


class Helix:
    def __init__(self):
        e = _env()
        self.cid = e["TWITCH_CLIENT_ID"].strip()
        data = urllib.parse.urlencode({"client_id": self.cid, "client_secret": e["TWITCH_CLIENT_SECRET"].strip(),
                                       "grant_type": "client_credentials"}).encode()
        self.tok = json.load(urllib.request.urlopen("https://id.twitch.tv/oauth2/token", data))["access_token"]

    def get(self, path, **q):
        url = f"https://api.twitch.tv/helix/{path}?" + urllib.parse.urlencode(q, doseq=True)
        for retry in (0, 1):
            req = urllib.request.Request(url, headers={"Client-Id": self.cid, "Authorization": f"Bearer {self.tok}"})
            try:
                return json.load(urllib.request.urlopen(req))
            except urllib.error.HTTPError as e:
                # the app token expires/gets revoked; 19 Nov 04:21 it went 401 and froze the slot picker for 6 h
                if e.code != 401 or retry:
                    raise
                self.__init__()  # fresh app token, then retry once

    def user_ids(self, logins):
        return {u["login"]: u["id"] for u in self.get("users", login=logins)["data"]}

    def live(self, logins):
        return {s["user_login"]: s for s in self.get("streams", user_login=logins)["data"]}

    def top_clips(self, uid, days=30, n=25):
        end = dt.datetime.now(dt.timezone.utc)
        start = end - dt.timedelta(days=days)
        return self.get("clips", broadcaster_id=uid, first=min(n, 100),
                        started_at=start.strftime("%Y-%m-%dT%H:%M:%SZ"), ended_at=end.strftime("%Y-%m-%dT%H:%M:%SZ"))["data"]


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["clips", "live"])
    ap.add_argument("logins", nargs="+")
    ap.add_argument("--days", type=int, default=30)
    ap.add_argument("--n", type=int, default=25)
    a = ap.parse_args()
    h = Helix()
    if a.cmd == "live":
        L = h.live(a.logins)
        for l in a.logins:
            s = L.get(l.lower())
            print(f"{l}: " + (f"LIVE {s['viewer_count']:,} viewers | {s['game_name']} | {s['title'][:70]}" if s else "offline"))
    else:
        ids = h.user_ids(a.logins)
        os.makedirs(os.path.join(ROOT, "research", "twitch"), exist_ok=True)
        for login, uid in ids.items():
            cl = h.top_clips(uid, a.days, a.n)
            json.dump(cl, open(os.path.join(ROOT, "research", "twitch", f"{login}_clips.json"), "w"), indent=1, ensure_ascii=False)
            print(f"\n=== {login}: top {len(cl)} clips, last {a.days} days")
            for c in cl:
                print(f"  {c['view_count']:>9,}  {c['duration']:>4.0f}s  {c['created_at'][:10]}  {c['game_id'] or '-':>10}  {c['title'][:80]}")
