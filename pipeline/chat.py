"""Anonymous Twitch chat reader + spike detector (no login, no API keys).

Run standalone to watch a channel:  .venv/bin/python pipeline/chat.py darkviperau
"""
import glob, json, os, random, re, socket, statistics, subprocess, sys, tempfile, threading, time
from collections import deque

GAME_WORDS = re.compile(r"\b(bug+ed|bug|glitch\w*|lag+y?|lagging|t[\s-]?pose|npc|crash\w*|physics|ragdoll|rockstar|broken|desync|clipping|stuck|wtf|what happened|how did|ICANT|jumpscare|aaa+|no+o+|rip)\b|💀", re.I)
TALK_WORDS = re.compile(r"\b(true+|real|based|facts|hot take|w take|l take|agree|cap|ratio|he'?s right|so true|valid|preach|rant|story time|chat is this real)\b", re.I)
CLIP_WORDS = re.compile(r"\b(clip+(\s?(it|that|this))?|clipped)\b", re.I)
# what chat types when something actually happened (learned from Ludwig's chat, 17 Nov)
REACT = re.compile(r"\b(l+m+f*a+o+|lo+l+|wtf+|what+|huh+|holy|wo+a+h+|no+ ?wa+y|no+o+|omg+|gg+|ff*|w+|l+|karma|deserved|sniped|owned|geeg|insane|crazy|nah+|dead|ded|im+ crying|icant|kekw|omegalul|lulw?|pog\w*|meme|template|video essay|rip|o7|(ha){2,}h?|(ja){2,}|(ah){3,})\b|\?{2,}|!{2,}|💀|😭|😂|🤣|:skull:|:loudly_crying_face:|:face_with_tears_of_joy:|:rolling_on_the_floor_laughing:", re.I)
GREET = re.compile(r"\b(hi+|hello|hey+|yo+|gm|gn|good ?(morning|night)|bye+|o7|w stream|yt|youtube|twitch|play|plz|please)\b", re.I)
ANSWER = re.compile(r"^\s*(\d+|[a-d]|yes+|ye+a*h*|yep|no|nope|nah|true|false|left|right|up|down)\s*[!.]*\s*$", re.I)


class Chat:
    """Reads one channel's chat on a background thread; keeps 10 minutes of messages."""

    def __init__(self, channel):
        self.channel = channel.lower()
        self.msgs = deque()  # (wall_time, text, user, color)
        self.lock = threading.Lock()
        self.started = time.time()
        threading.Thread(target=self._run, daemon=True).start()

    def _run(self):
        while True:
            try:
                s = socket.create_connection(("irc.chat.twitch.tv", 6667), timeout=300)
                nick = f"justinfan{random.randint(10000, 999999)}"
                s.sendall(f"CAP REQ :twitch.tv/tags\r\nNICK {nick}\r\nJOIN #{self.channel}\r\n".encode())
                buf = b""
                while True:
                    data = s.recv(4096)
                    if not data:
                        break
                    buf += data
                    *lines, buf = buf.split(b"\r\n")
                    for ln in lines:
                        t = ln.decode("utf-8", "ignore")
                        if t.startswith("PING"):
                            s.sendall(b"PONG :tmi.twitch.tv\r\n")
                        elif " PRIVMSG " in t:
                            tags = dict(kv.split("=", 1) for kv in t[1:].split(" ", 1)[0].split(";") if "=" in kv) if t.startswith("@") else {}
                            body = t.split(" PRIVMSG ", 1)[1]
                            text = body.split(" :", 1)[1] if " :" in body else ""
                            user = tags.get("display-name") or t.split("!", 1)[0].split(":")[-1]
                            with self.lock:
                                self.msgs.append((time.time(), text, user, tags.get("color", "")))
                                while self.msgs and self.msgs[0][0] < time.time() - 600:
                                    self.msgs.popleft()
            except Exception:  # network drop or an odd message: reconnect, never die silently
                time.sleep(5)

    def window(self, a, b):
        with self.lock:
            return [m[1] for m in self.msgs if a <= m[0] < b]

    def window_full(self, a, b):
        with self.lock:
            return [m for m in self.msgs if a <= m[0] < b]


YT_COLORS = ["#FF4500", "#1E90FF", "#9ACD32", "#FF69B4", "#DAA520", "#00FF7F", "#FF7F50", "#8A2BE2", "#5F9EA0", "#D2691E"]


class YTChat(Chat):
    """YouTube live chat for a channel handle. No login/API key: yt-dlp polls the live chat (~every 10 s) into a
    file we tail. Messages are stamped with YouTube's own send time, so batching doesn't blur spikes."""

    def __init__(self, handle, workdir=None):
        self.handle = handle.lstrip("@")
        self.lag = 30  # yt-dlp delivers chat in ~10 s batches, up to ~25 s late: judge spikes 30 s behind real time
        self.workdir = workdir or os.path.join(tempfile.gettempdir(), f"ytchat_{self.handle}")
        self.proc = None
        super().__init__(self.handle)

    def stop(self):
        """End this reader's yt-dlp (and only it)."""
        if self.proc and self.proc.poll() is None:
            self.proc.terminate()

    def _run(self):
        os.makedirs(self.workdir, exist_ok=True)
        url = f"https://www.youtube.com/@{self.handle}/live"
        while True:
            for f in glob.glob(os.path.join(self.workdir, "chat*")):
                os.remove(f)
            out = os.path.join(self.workdir, "chat")
            p = self.proc = subprocess.Popen(["yt-dlp", "--no-warnings", "--js-runtimes", "node", "--skip-download", "--write-subs",
                                  "--sub-langs", "live_chat", "-o", out, url],
                                 stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            part, pos, buf = out + ".live_chat.json.part", 0, b""
            while p.poll() is None:
                time.sleep(2)
                if not os.path.exists(part):
                    continue
                with open(part, "rb") as fh:
                    fh.seek(pos)
                    data = fh.read()
                pos += len(data)
                buf += data
                *lines, buf = buf.split(b"\n")
                for ln in lines:
                    self._ingest(ln)
            time.sleep(30)  # offline / stream ended: try again

    def _ingest(self, ln):
        try:
            d = json.loads(ln)
        except Exception:
            return
        for act in d.get("replayChatItemAction", {}).get("actions", []):
            r = act.get("addChatItemAction", {}).get("item", {})
            r = r.get("liveChatTextMessageRenderer") or r.get("liveChatPaidMessageRenderer")
            if not r:
                continue
            text = "".join(x.get("text") or (" " + ((x.get("emoji") or {}).get("shortcuts") or [""])[0] + " ")
                           for x in r.get("message", {}).get("runs", [])).strip()
            user = r.get("authorName", {}).get("simpleText", "").lstrip("@")
            t = int(r.get("timestampUsec", 0)) / 1e6 or time.time()
            col = YT_COLORS[sum(map(ord, user)) % len(YT_COLORS)]
            with self.lock:
                self.msgs.append((t, text, user, col))
                while self.msgs and self.msgs[0][0] < time.time() - 600:
                    self.msgs.popleft()


class SpikeDetector:
    """Chat-rate spike vs. the channel's own recent baseline, plus a talk/game guess."""

    def __init__(self, chat, cooldown=75, warmup=60):
        self.chat, self.cooldown, self.warmup = chat, cooldown, warmup
        self.last = 0.0
        # late-stream mode (set by live.py's slot picker after ~10 h live or when chat has thinned out): tired chat
        # never reaches the prime-time bars, so a smaller jump counts and the context gate (frames) judges the rest
        self.late = False

    def check(self, now=None):
        now = now or time.time() - getattr(self.chat, "lag", 0)
        if now - self.chat.started < self.warmup or now - self.last < self.cooldown:
            return None
        recent = self.chat.window(now - 6, now)
        # only time AFTER chat connected: before that the windows are empty, and counting them as "0 messages" made
        # normal chat look like a 5-12x spike on every channel ~80 s after each live.py restart (18 Nov 23:18)
        base = [len(self.chat.window(t, t + 6)) for t in range(int(max(now - 186, self.chat.started)), int(now - 12), 6)]
        if len(base) < 8:
            return None
        mu = statistics.mean(base)
        sd = statistics.pstdev(base) or 1.0
        clips = sum(1 for m in recent if CLIP_WORDS.search(m))
        z = (len(recent) - mu) / sd
        ratio = len(recent) / max(mu, 0.5)
        zmin, rmin, nmin = (2.5, 1.8, 4) if self.late else (3, 2.2, 6)
        hit = (z >= zmin and ratio >= rmin and len(recent) >= nmin) or (clips >= (1 if self.late else 2) and ratio >= 1.5)
        # Huge fast chats (Kai, Speed, CaseOh, xQc: >=20 msgs/6s) rarely jump 2.2x in raw volume;
        # detect reaction-share surges just like vod.py's detect_react().
        if not hit and mu >= 20 and len(recent) >= 20 and ratio >= 1.15:
            base_msgs = self.chat.window(max(now - 186, self.chat.started), now - 12)
            base_react = (sum(1 for m in base_msgs if REACT.search(m)) / len(base_msgs)) if base_msgs else 0.0
            cur_react = sum(1 for m in recent if REACT.search(m)) / len(recent)
            if cur_react >= max(0.35, base_react + 0.18):
                hit = True
        if not hit:
            return None
        short = [m.strip().lower() for m in recent if len(m.strip()) <= 6]
        if len(short) >= 0.7 * len(recent) and len(set(short)) <= max(3, len(short) // 3) and not clips:
            return None  # chat answering a question / poll ("yes yes 1 2 east"), not a moment
        if sum(1 for m in recent if re.fullmatch(r"\s*\d+\s*", m)) >= 0.3 * len(recent) and not clips:
            return None  # number poll / vote
        real = [m for m in recent if "http" not in m and not m.startswith("!") and not ANSWER.match(m) and not GREET.search(m)]
        if len(real) < 0.5 * len(recent) and not clips:
            return None  # mostly answers to a question/trivia/poll or links
        uniq = {m.strip().lower() for m in real if len(m) > 25}
        long_dupes = sum(1 for m in real if len(m) > 25) - len(uniq)
        react = sum(1 for m in real if REACT.search(m) or TALK_WORDS.search(m) or
                    (sum(c.isupper() for c in m) >= 3 and sum(c.isupper() for c in m) > 0.6 * sum(c.isalpha() for c in m)))
        strong = sum(1 for m in real if REACT.search(m) or TALK_WORDS.search(m))
        rq, sq = (2, 1) if self.late else (3, 2)
        if (react < max(rq, 0.4 * (len(real) - long_dupes)) or strong < sq) and not clips:
            return None  # chat is busy but not reacting (questions, copypasta, small talk)
        self.last = now
        ctx = self.chat.window(now - 12, now)
        g = sum(1 for m in ctx if GAME_WORDS.search(m))
        k = sum(1 for m in ctx if TALK_WORDS.search(m))
        return {"t": now, "z": round(z, 1), "ratio": round(ratio, 1), "msgs": len(recent), "react": react, "clip_calls": clips,
                "type": "talk" if k > g else "game", "chat": ctx[-25:], "late": self.late}


if __name__ == "__main__":
    ch = Chat(sys.argv[1])
    det = SpikeDetector(ch, warmup=int(sys.argv[2]) if len(sys.argv) > 2 else 60)
    print(f"listening to #{ch.channel} …", flush=True)
    while True:
        time.sleep(1)
        ev = det.check()
        if ev:
            print(time.strftime("%H:%M:%S"), {k: v for k, v in ev.items() if k != "chat"}, "|", " / ".join(ev["chat"][-6:])[:300], flush=True)
