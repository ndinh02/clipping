"""Text model calls for the pipeline: z.ai GLM flash first (direct API, ~1-3 s), Claude Pro Haiku as backup.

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


def claude_lean(prompt, model="haiku", cwd=None, timeout=240, tools="Read"):
    r = subprocess.run(claude_cmd(model, tools) + [prompt], capture_output=True, text=True, timeout=timeout,
                       stdin=subprocess.DEVNULL, cwd=cwd)
    if r.returncode:
        # 2 Dec: stdout first. The real cause ("You've hit your 5-hour limit") is on stdout; stderr carried only a
        # sign-in expiry warning, and showing stderr alone made a usage limit look like a broken login.
        msg = " | ".join(x.strip() for x in (r.stdout, r.stderr) if x and x.strip())
        raise RuntimeError(f"claude exit {r.returncode}: {msg[:300]}")
    return r.stdout


def _claude(prompt, timeout):
    try:
        return claude_lean(prompt, "haiku", timeout=timeout, tools="")
    except RuntimeError as e:
        raise RuntimeError(str(e)[-140:])


def ask(prompt, timeout=120, ok=lambda out: bool(out.strip())):
    """Return (text, backend). Falls through to Claude if z.ai fails or `ok(text)` is false."""
    order = [("claude", _claude)] if os.environ.get("LLM") == "claude" else [("zai", _zai), ("claude", _claude)]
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
