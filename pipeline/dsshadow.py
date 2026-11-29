"""DeepSeek shadow test (29 Nov): the text + sense reviewers' exact prompt also goes to DeepSeek, in the background.

DeepSeek's answer NEVER affects a clip: it is only logged next to the real reviewer's verdict, so we can see how often
the two agree before trusting a cheaper model with any part of the gate. Report: python3 pipeline/dsshadow.py

On only when a key is set: env DEEPSEEK_API_KEY, else DEEPSEEK_API_KEY=... in the project's .env.
Off switch: env DEEPSEEK_SHADOW=0. Model: env DEEPSEEK_MODEL (default deepseek-chat).
Log: output/analytics/deepseek_shadow.jsonl (one row per reviewer call).
Cost: env DEEPSEEK_PRICE_IN / DEEPSEEK_PRICE_OUT in $ per 1M tokens (defaults are an estimate; check the price page).
"""
import json, os, re, sys, threading, time, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOG = os.path.join(ROOT, "output", "analytics", "deepseek_shadow.jsonl")
URL = os.environ.get("DEEPSEEK_BASE_URL", "https://api.deepseek.com").rstrip("/") + "/chat/completions"
MODEL = os.environ.get("DEEPSEEK_MODEL", "deepseek-chat")
PRICE_IN = float(os.environ.get("DEEPSEEK_PRICE_IN", "0.28"))
PRICE_OUT = float(os.environ.get("DEEPSEEK_PRICE_OUT", "0.42"))
_slots = threading.BoundedSemaphore(3)  # never more than 3 shadow calls in flight
_lock = threading.Lock()


def key():
    k = os.environ.get("DEEPSEEK_API_KEY")
    if k:
        return k
    try:
        for line in open(os.path.join(ROOT, ".env")):
            if line.startswith("DEEPSEEK_API_KEY="):
                return line.split("=", 1)[1].strip().strip('"') or None
    except OSError:
        pass
    return None


def on():
    return os.environ.get("DEEPSEEK_SHADOW", "1") != "0" and bool(key())


def call(prompt, timeout=90):
    """One DeepSeek chat call. Returns (text, usage dict)."""
    body = {"model": MODEL, "max_tokens": 800, "temperature": 0,
            "messages": [{"role": "system", "content": "You are a careful assistant for a livestream Shorts clipping "
                          "pipeline. Follow the reply format in the prompt exactly."},
                         {"role": "user", "content": prompt}]}
    req = urllib.request.Request(URL, json.dumps(body).encode(), {
        "Authorization": f"Bearer {key()}", "content-type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        data = json.load(r)
    u = data.get("usage") or {}
    return (data["choices"][0]["message"].get("content") or ""), {
        "model": data.get("model") or MODEL, "in": u.get("prompt_tokens", 0), "out": u.get("completion_tokens", 0),
        "cached_in": u.get("prompt_cache_hit_tokens", 0)}


def _verdict(text):
    """PASS/FAIL, quality and reason from a reviewer reply; never raises."""
    try:
        d = json.loads(re.search(r"\{.*\}", text or "", re.S).group(0))
        v = str(d.get("verdict", "")).strip().upper()
        q = d.get("quality")
        return {"verdict": v if v in ("PASS", "FAIL") else None,
                "quality": float(q) if isinstance(q, (int, float, str)) and str(q).replace(".", "", 1).isdigit() else None,
                "reason": " ".join(str(d.get("reason") or "").split())[:300]}
    except Exception:
        return {"verdict": None, "quality": None, "reason": (text or "").strip()[:160]}


def _write(row):
    try:
        os.makedirs(os.path.dirname(LOG), exist_ok=True)
        with _lock, open(LOG, "a") as fh:
            fh.write(json.dumps(row) + "\n")
    except Exception:
        pass


def shadow(prompt, primary_text, primary_backend, kind, clip):
    """Fire-and-forget: ask DeepSeek the same prompt, log both answers. Never raises, never blocks the caller."""
    if not on():
        return
    base = {"t": time.time(), "kind": kind, "clip": clip, "prompt_chars": len(prompt),
            "primary": dict(_verdict(primary_text), backend=primary_backend)}

    def run():
        if not _slots.acquire(timeout=5):
            return _write(dict(base, ds={"error": "skipped: 3 shadow calls already running"}))
        t0 = time.time()
        try:
            text, u = call(prompt)
            cost = (u["in"] * PRICE_IN + u["out"] * PRICE_OUT) / 1e6
            _write(dict(base, ds=dict(_verdict(text), secs=round(time.time() - t0, 2), cost=round(cost, 6), **u)))
        except Exception as e:
            _write(dict(base, ds={"error": str(e)[:160], "secs": round(time.time() - t0, 2)}))
        finally:
            _slots.release()

    threading.Thread(target=run, daemon=True, name="ds-shadow").start()


# ---------- report ----------

def rows():
    try:
        return [json.loads(l) for l in open(LOG) if l.strip()]
    except OSError:
        return []


def report(since_h=None):
    rs = rows()
    if since_h:
        rs = [r for r in rs if r["t"] >= time.time() - since_h * 3600]
    if not rs:
        print(f"No shadow rows yet ({LOG}).", "Key found." if key() else "No DEEPSEEK_API_KEY set, so the shadow is off.")
        return
    print(f"DeepSeek shadow: {len(rs)} reviewer calls"
          f" since {time.strftime('%d %b %H:%M', time.localtime(rs[0]['t']))}\n")
    for kind in sorted({r["kind"] for r in rs}):
        k = [r for r in rs if r["kind"] == kind]
        ok = [r for r in k if r["ds"].get("verdict") and r["primary"].get("verdict")]
        errs = len(k) - len(ok)
        agree = sum(r["ds"]["verdict"] == r["primary"]["verdict"] for r in ok)
        lenient = [r for r in ok if r["ds"]["verdict"] == "PASS" and r["primary"]["verdict"] == "FAIL"]
        strict = [r for r in ok if r["ds"]["verdict"] == "FAIL" and r["primary"]["verdict"] == "PASS"]
        qd = [abs(r["ds"]["quality"] - r["primary"]["quality"]) for r in ok
              if r["ds"].get("quality") is not None and r["primary"].get("quality") is not None]
        secs = [r["ds"]["secs"] for r in ok if r["ds"].get("secs") is not None]
        cost = sum(r["ds"].get("cost", 0) for r in k)
        backends = sorted({r["primary"].get("backend") or "?" for r in k})
        print(f"[{kind}] {len(k)} calls, compared {len(ok)} (vs {', '.join(backends)}), {errs} unusable")
        if ok:
            print(f"  agree           {agree}/{len(ok)} = {100 * agree / len(ok):.0f}%")
            print(f"  DS too lenient  {len(lenient)}  (DeepSeek PASS, real reviewer FAIL: the dangerous kind)")
            print(f"  DS too strict   {len(strict)}  (DeepSeek FAIL, real reviewer PASS: lost clips)")
        if qd:
            print(f"  quality gap     mean {sum(qd) / len(qd):.1f} points (0-10 scale)")
        if secs:
            print(f"  DeepSeek speed  median {sorted(secs)[len(secs) // 2]:.1f} s")
        print(f"  DeepSeek cost   ${cost:.4f} total, ${cost / max(1, len(k)):.5f} per call\n")
        for r in lenient[-5:]:
            print(f"    lenient  {r['clip']}\n      real: {r['primary']['reason'][:140]}\n      ds:   {r['ds']['reason'][:140]}")
        for r in strict[-3:]:
            print(f"    strict   {r['clip']}\n      real: {r['primary']['reason'][:140]}\n      ds:   {r['ds']['reason'][:140]}")
        if lenient or strict:
            print()
    # clip level: the gate needs text AND sense to pass, so compare that combined call per clip
    by = {}
    for r in rs:
        if r["ds"].get("verdict") and r["primary"].get("verdict"):
            by.setdefault(r["clip"], {})[r["kind"]] = r
    both = {c: d for c, d in by.items() if {"text", "sense"} <= d.keys()}
    if both:
        same = sum((all(d[k]["ds"]["verdict"] == "PASS" for k in ("text", "sense")) ==
                    all(d[k]["primary"]["verdict"] == "PASS" for k in ("text", "sense"))) for d in both.values())
        print(f"Clip level (text AND sense pass): same outcome on {same}/{len(both)} clips = {100 * same / len(both):.0f}%")
    errs = [r["ds"]["error"] for r in rs if r["ds"].get("error")]
    if errs:
        print(f"DeepSeek errors: {len(errs)}, latest: {errs[-1]}")


if __name__ == "__main__":
    if sys.argv[1:2] == ["--ping"]:  # check the key + model answer without touching any clip
        if not key():
            sys.exit("No DEEPSEEK_API_KEY in env or .env")
        text, u = call('Reply with exactly this JSON: {"verdict": "PASS", "quality": 7, "reason": "ping"}', 30)
        print(u, _verdict(text))
    else:
        report(float(sys.argv[1]) if sys.argv[1:] else None)
