"""Text model calls for the pipeline: Claude Haiku via `claude -p` (1 Dec: z.ai GLM dropped, owner decision).
Set LLM=zai to try z.ai GLM first again (old setup, Haiku as backup).

The z.ai key is read from env ZAI_API_KEY, else from the `claudia` function in ~/.zshrc (not copied anywhere).
Going through the `claudia` CLI itself hung (Claude Code startup), so the API is called directly.
Env LLM=claude skips z.ai.
"""
import inspect, json, os, re, subprocess, sys, time, urllib.request

USAGE_LOG = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "output", "analytics", "llm.jsonl")


def _caller():
    """script:function of whoever called ask() — the analytics tab groups model use by this."""
    for f in inspect.stack()[2:8]:  # skip thin wrappers like review.ask_text so text vs sense reviewer stay apart
        if os.path.basename(f.filename) != "llm.py" and not f.function.startswith("ask"):
            return f"{os.path.splitext(os.path.basename(f.filename))[0]}:{f.function}"
    return os.path.basename(sys.argv[0])


def _log(**kw):
    """Never lets logging break a model call."""
    try:
        os.makedirs(os.path.dirname(USAGE_LOG), exist_ok=True)
        with open(USAGE_LOG, "a") as fh:
            fh.write(json.dumps(dict(t=time.time(), **kw)) + "\n")
    except Exception:
        pass

ZAI_URL = "https://api.z.ai/api/anthropic/v1/messages"
ZAI_MODEL = os.environ.get("ZAI_MODEL", "glm-5.3-flash")


def _zai_key():
    k = os.environ.get("ZAI_API_KEY")
    if k:
        return k
    try:
        src = open(os.path.expanduser("~/.zshrc")).read()
        block = src[src.index("claudia()"):]
        return re.search(r'ANTHROPIC_AUTH_TOKEN="([^"]+)"', block).group(1)
    except Exception:
        return None


def _zai(prompt, timeout):
    key = _zai_key()
    if not key:
        raise RuntimeError("no z.ai key (ZAI_API_KEY or claudia in ~/.zshrc)")
    # 29 Nov: glm-5.3 always thinks and 400s on thinking:disabled, so leave thinking at the model default.
    # Thinking tokens count against max_tokens; 2400 leaves room for the ~800-token reply after it.
    body = {"model": ZAI_MODEL, "max_tokens": 2400,
            "messages": [{"role": "user", "content": prompt}]}
    req = urllib.request.Request(ZAI_URL, json.dumps(body).encode(), {
        "x-api-key": key, "anthropic-version": "2023-06-01", "content-type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        data = json.load(r)
    u = data.get("usage") or {}
    _zai.last = {"model": data.get("model") or ZAI_MODEL, "in": u.get("input_tokens", 0), "out": u.get("output_tokens", 0)}
    return "".join(b.get("text", "") for b in data.get("content", []) if b.get("type") == "text")


_zai.last = {}


LEAN_SYSTEM = ("You are a careful assistant for a livestream Shorts clipping pipeline. When the prompt names image files, "
               "look at them with the Read tool. Follow the reply format in the prompt exactly.")


def claude_cmd(model, tools="Read"):
    """`claude -p` without Claude Code's own baggage (cost cut, 18 Nov): no default system prompt, no MCP servers,
    no skills/plugins/settings, only the tools named. Measured on a contact-sheet review: ~117k -> ~6.6k tokens,
    $0.0086 -> $0.0011 per Haiku call. Keeps the Pro OAuth login (unlike --bare) and session transcripts (analytics)."""
    cmd = ["claude", "-p", "--model", model, "--strict-mcp-config", "--disable-slash-commands",
           "--setting-sources", "", "--system-prompt", LEAN_SYSTEM, "--tools", tools]
    if tools:
        cmd += ["--allowedTools", tools]
    return cmd + ["--"]


DOWN_FILE = os.path.join(os.path.dirname(USAGE_LOG), "llm_down.json")
_LIMIT_RE = re.compile(r"hit your [^\n]*?limit[^\n]*?resets\s+(\d{1,2})(?::(\d{2}))?\s*([ap]m)?(?:\s*\(([^)]+)\))?", re.I)
_AUTH_RE = re.compile(r"not logged in|please run /login|invalid api key|oauth token has expired|authentication_error|"
                       # 3 Dec: an expired claude.ai login says "Failed to authenticate: this login reached its time
                       # limit and cannot be renewed"; unmatched, every call kept failing and review burned retries
                       r"failed to authenticate|cannot be renewed|claude auth login|"
                      r"credit balance is too low", re.I)


def _reset_at(m):
    """'resets 3:10am (Europe/Berlin)' -> epoch of the next such clock time (+2 min slack)."""
    from datetime import datetime, timedelta
    h, mi, ap, tz = int(m.group(1)), int(m.group(2) or 0), (m.group(3) or "").lower(), m.group(4)
    if ap == "pm" and h < 12:
        h += 12
    if ap == "am" and h == 12:
        h = 0
    try:
        from zoneinfo import ZoneInfo
        zone = ZoneInfo(tz) if tz else None
    except Exception:
        zone = None
    now = datetime.now(zone) if zone else datetime.now()
    at = now.replace(hour=h % 24, minute=mi, second=0, microsecond=0)
    if at <= now:
        at += timedelta(days=1)
    return at.timestamp() + 120


def down():
    """2 Dec: {'until', 'reason'} while the Claude backend is known to be unusable (usage limit / sign-in), else None.
    Callers skip work instead of failing every call: 14 live clips got the generic 'GTA 6 got X like 😭' title and
    ~230 calls/hour failed in 2 s each during one 5-hour limit."""
    try:
        d = json.load(open(DOWN_FILE))
        return d if d.get("until", 0) > time.time() else None
    except Exception:
        return None


def _mark(msg):
    """Remember a usage limit until its reset time, a sign-in problem for 15 min; anything else is not 'down'."""
    m = _LIMIT_RE.search(msg)
    hit = re.search(r"[^|\n]*hit your [^|\n]*limit[^|\n]*", msg, re.I)
    if m:
        until, kind, msg = _reset_at(m), "usage limit", hit.group(0).strip() if hit else msg
    elif hit:  # 'resets Dec 5, 9pm' (weekly) and other wordings: look again in 30 min
        until, kind, msg = time.time() + 1800, "usage limit", hit.group(0).strip()
    elif _AUTH_RE.search(msg):
        until, kind = time.time() + 900, "sign-in"
    else:
        return
    try:
        os.makedirs(os.path.dirname(DOWN_FILE), exist_ok=True)
        with open(DOWN_FILE + ".tmp", "w") as fh:
            json.dump({"until": until, "kind": kind, "reason": msg[-200:], "since": time.time()}, fh)
        os.replace(DOWN_FILE + ".tmp", DOWN_FILE)
    except Exception:
        pass


def _clear():
    try:
        os.remove(DOWN_FILE)
    except FileNotFoundError:
        pass
    except Exception:
        pass


def claude_lean(prompt, model="haiku", cwd=None, timeout=240, tools="Read"):
    d = down()
    if d:
        raise RuntimeError(f"claude {d.get('kind', 'down')} until {time.strftime('%H:%M', time.localtime(d['until']))}"
                           f" (not called): {d.get('reason', '')[-120:]}")
    r = subprocess.run(claude_cmd(model, tools) + [prompt], capture_output=True, text=True, timeout=timeout,
                       stdin=subprocess.DEVNULL, cwd=cwd)
    if r.returncode:
        # 2 Dec: stdout first. The real cause ("You've hit your 5-hour limit") is on stdout; stderr carried only a
        # sign-in expiry warning, and showing stderr alone made a usage limit look like a broken login.
        msg = " | ".join(x.strip() for x in (r.stdout, r.stderr) if x and x.strip())
        _mark(msg)
        raise RuntimeError(f"claude exit {r.returncode}: {msg[:300]}")
    if os.path.exists(DOWN_FILE):
        _clear()
    return r.stdout


def _claude(prompt, timeout):
    try:
        return claude_lean(prompt, "haiku", timeout=timeout, tools="")
    except RuntimeError as e:
        # keep the head too: "claude usage limit until 03:12 (not called)" is the useful part of a skip
        s = str(e)
        raise RuntimeError(s if len(s) <= 220 else s[:80] + " … " + s[-140:])


def ask(prompt, timeout=120, ok=lambda out: bool(out.strip())):
    """Return (text, backend). Falls through to Claude if z.ai fails or `ok(text)` is false."""
    order = [("zai", _zai), ("claude", _claude)] if os.environ.get("LLM") == "zai" else [("claude", _claude)]
    last = ""
    who = _caller()
    for name, fn in order:
        t0 = time.time()
        _zai.last = {}
        try:
            out = fn(prompt, 45 if name == "zai" else timeout)
            good = ok(out)
            _log(backend=name, caller=who, ok=good, secs=round(time.time() - t0, 2), prompt_chars=len(prompt),
                 **(_zai.last if name == "zai" else {"model": "claude-haiku (claude -p)"}))
            if good:
                return out, name
            last = f"{name}: unexpected reply {out.strip()[:80]!r}"
        except Exception as e:
            _log(backend=name, caller=who, ok=False, secs=round(time.time() - t0, 2), error=str(e)[:120])
            last = f"{name}: {e}"
        print(f"llm {last}; trying next", flush=True)
    raise RuntimeError(last)
