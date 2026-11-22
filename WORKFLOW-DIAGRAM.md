# Clipping pipeline: whole workflow

Generated 20 Nov 2026 from `launch.sh` and `pipeline/*.py`. Prose version: [WORKFLOW.md](WORKFLOW.md).

```mermaid
flowchart TD
    %% ── entry ──────────────────────────────────────────────
    START(["./launch.sh"]) --> PF{"preflight.py<br/>tools, keys, whisper,<br/>disk, power, network"}
    PF -- "not READY<br/>(FORCE=1 overrides)" --> STOP(["stop"])
    PF -- READY --> SUP["supervisor + restart loops<br/>each service restarts 5 s after exit"]

    %% ── clip sources ───────────────────────────────────────
    subgraph SRC["1 · Clip sources"]
        direction TB
        WL[/"watchlist<br/>Tier A · German group · Tier B<br/>any game / Just Chatting / IRL (topic.py)"/]
        subgraph LIVE["live.py (service: live)"]
            direction TB
            PICK["slot_picker every 2 min<br/>top 4 live streams, max 1 German slot<br/>asleep/AFK streamer loses slot"]
            REC["streamlink → 6 s segments<br/>rolling 4-min ring buffer"]
            TRIG{"trigger?"}
            CHAT["chat.py<br/>chat velocity spike"]
            AUD["audiospike.py<br/>streamer's own scream/laugh"]
            LATE["late-stream mode<br/>tired chat → lower bars"]
            PICK --> REC --> TRIG
            CHAT --> TRIG
            AUD --> TRIG
            LATE -.-> TRIG
        end
        OVF["overflow.py (every 15 min)<br/>viewer Twitch clips of<br/>streamers with no slot"]
        VODQ[/"output/vod/queue.txt<br/>./launch.sh vod #lt;url&gt;"/]
        VOD["vod.py (nice 15)<br/>scan whole VOD chat,<br/>download only top sections"]
        STORY["vodstory.py (service: stories)<br/>stream ENDED → multi-cut story<br/>setup → escalation → payoff → reaction"]
        WL --> PICK
        WL --> OVF
        VODQ --> VOD
    end

    SUP --> PICK & OVF & VOD & STORY

    %% ── gates before rendering ─────────────────────────────
    TRIG -- "spike = anchor → cut −70 s / +125 s" --> SCORE
    VOD --> SCORE
    SCORE{"score.py 0–100<br/>chat ≤60 + audio ≤40"}
    SCORE -- "#lt; MIN_SCORE (35)" --> LOW[("low/ raw clip<br/>no render, no LLM call")]
    SCORE -- pass --> MOMENT{"moment.py CONTEXT GATE (ranking)<br/>hard skip only: nudity, menus,<br/>nothing happens (score #lt; 4)"}
    MOMENT -- "hard skip" --> LOW

    %% ── render ─────────────────────────────────────────────
    subgraph RENDER["2 · render_seam.py (v7 Kai Cenat Live split, STYLE.md)"]
        direction TB
        FC["facecam.py<br/>stable face crop"]
        CF["chatfilter.py<br/>drop slurs, NSFW, links, doxx"]
        WH["mlx-whisper transcript<br/>+ FIXES name corrections"]
        BND["boundary.py: short / normal / extended /<br/>brief / editor / tight candidates,<br/>refined + scored, best + fallback"]
        CUT["silence trim + reaction floor<br/>captions, chat panel, layout"]
        TT["titler.py<br/>TITLE / BANNER / CAPTION / PIN<br/>written LAST from final cut"]
        TC{"titlecheck.py + grounding.py<br/>every claim → timestamped<br/>transcript/frame of the final cut"}
        DE["DE translation render"]
        SIDE["sidecars: .txt · .ig.txt · .tiktok.txt"]
        TH["thumbs.py<br/>local gameplay-first cover"]
        FC --> CF --> WH --> BND --> CUT --> TT --> TC
        TC -- "rewrite" --> TT
        TC -- ok --> DE --> SIDE --> TH
    end

    MOMENT -- "go + brief" --> FC
    OVF --> FC
    STORY --> FC
    TH --> CLIP[("output/live/#lt;day&gt;/#lt;streamer&gt;/CLIP.mp4")]

    %% ── review gate ────────────────────────────────────────
    subgraph REVIEW["3 · review.py + policy.py — severity-tagged findings"]
        direction TB
        V["VISUAL<br/>~36 time-labelled frames + loudness<br/>+ aligned transcript"]
        T["TEXT (GLM → Haiku)<br/>spelling, names, title ≤70,<br/>spoilers, slurs"]
        S["SENSE (GLM → Haiku)<br/>makes sense to a stranger?<br/>worth posting?"]
        VERD{"policy: BLOCKER / FIXABLE /<br/>PREFERENCE (evidence required)"}
        V --> T & S --> VERD
    end
    CLIP --> V

    VERD -- "FIXABLE / repairable BLOCKER<br/>(one repair)" --> FIX["retitle · fallback window re-render ·<br/>recut · captions · no-cam · drop DE"]
    FIX --> V
    VERD -- "verified BLOCKER" --> REJ[("rejected")]
    VERD -- "unresolved FIXABLE / split /<br/>low quality" --> HOLD[("hold: owner decides<br/>never auto-posted")]
    VERD -- "approve" --> APP[("approved.txt<br/>per account en / de")]
    HOLD -. "panel approve" .-> APP

    %% ── learning loops ─────────────────────────────────────
    REJ --> LEARN["learn.py<br/>BLOCKER/FIXABLE evidence →<br/>rule PROPOSALS (enable needed)"]
    REJ -- "every 10 final rejects<br/>or 6 in a row" --> PM["postmortem.py<br/>study all verdicts,<br/>tune or pause pipeline"]
    LEARN -. "rules_text" .-> TT
    LEARN -. "rules" .-> V
    PM -. "paused / tuning" .-> TRIG
    PM -. "paused / tuning" .-> CUT
    PM -. paused .-> OVF

    %% ── human panel ────────────────────────────────────────
    PANEL["panel.py :8790 (phone on LAN)<br/>watch streams, approve clips"]
    CLIP -.-> PANEL
    PANEL -- "manual approve" --> APP

    %% ── publishing ─────────────────────────────────────────
    subgraph PUBLISH["4 · Publishing"]
        direction TB
        MODE{"publish.py watch<br/>per account"}
        YT["YouTube Shorts<br/>en: @liveshorts_gamez000 · de"]
        IG["publish_ig.py<br/>Reel mirror of public en Shorts<br/>≤42 s, 1 / 20 min, ≤20 / day<br/>cover burned on frame 1"]
        MODE -- "awake: approved only<br/>sleep: 3/3 gate (score ≥75)" --> YT
        YT -- "public" --> IG
    end
    APP --> MODE

    %% ── submit desk ────────────────────────────────────────
    CR["crsubmit.py — 30-min submit desk<br/>mapped + joined campaign<br/>min_views check after ~8 min"]
    YT --> CR
    IG --> CR
    CR -- "alert + URL on clipboard<br/>2nd alert at 10 min left" --> USER(["YOU submit on Content Rewards<br/>crsubmit.py done #lt;url&gt;"])
    CR -- "30 min passed" --> MISS[("MISSED")]

    %% ── analytics ──────────────────────────────────────────
    AN["analytics.py · 📊 panel tab<br/>cost, tokens, streams, clip quality"]
    REJ -.-> AN
    APP -.-> AN
    YT -.-> AN

    classDef gate fill:#fff4d6,stroke:#c99a00,color:#3a2c00
    classDef store fill:#e8f0ff,stroke:#4a6fd1,color:#0d2160
    classDef human fill:#e6f7ea,stroke:#2f9e55,color:#0b3a1c
    classDef bad fill:#fde8e8,stroke:#d14a4a,color:#5a0d0d
    class PF,TRIG,SCORE,MOMENT,TC,VERD,MODE gate
    class LOW,CLIP,APP,VODQ store
    class USER,PANEL human
    class REJ,MISS,STOP bad
```

## Services `launch.sh` keeps alive

| Service | Script | Role |
|---|---|---|
| `live` | `start-live.sh` → `live.py` | record top 4, detect, score, gate, render |
| `overflow` | `overflow.py watch` | viewer clips for streamers without a slot |
| `vod` | shell worker → `vod.py` | catch-up from `output/vod/queue.txt` |
| `stories` | `vodstory.py watch` | multi-cut story Shorts after a stream ends |
| `review` | `review.py watch` | 3-agent gate, second chance, learning |
| `panel` | `panel.py` | browser/phone control panel on :8790 |
| `publish-<acct>` | `publish.py watch --launch` | YouTube Shorts per signed-in account |
| `instagram` | `publish_ig.py watch` | Reels mirror (only if `.secrets/instagram.json`) |
| `crsubmit` | `crsubmit.py watch` | Content Rewards 30-min alerts |
