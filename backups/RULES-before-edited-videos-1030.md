# Clipping, reuse and credit rules (checked 18 Nov 2026)

This is not legal advice. It sums up the platform rules and press reports as of 18 Nov 2026. Some sources are blogs or clipping marketplaces, so read the official page before you rely on a number.

## 1. The core rule: permission comes before editing
- **Streamers own the copyright** to their streams. Twitch's terms only give *Twitch* a licence, not other users.
- **Credit is not permission.** Tagging `@streamer` or writing "no copyright intended" does not give you a licence. Content Rewards says the same thing: being able to make a clip on Twitch or Kick does not mean you may repost it for money.
- **You are in Germany, and US "fair use" does not apply here.** German law only has narrow exceptions (quotation §51 UrhG, pastiche §51a). Treat clips of streams that are not in a campaign as **tolerated, not allowed**.
- **The game is a second rights holder.** GTA 6 footage belongs to Rockstar/Take-Two. Music in the stream belongs to its labels.

## 2. Who has given permission
| Streamer | Public blanket clip permission? | Paid campaign? | What happens without a campaign |
|---|---|---|---|
| Kai Cenat | No direct quote found | Listed as paying clippers (Content Rewards pool) | Widely tolerated (~760 clip accounts) |
| IShowSpeed | **No** program of his own | Only brand campaigns (e.g. Expedia via Reach on Content Rewards, $1 CPM, Oct 2026) | YouTube usually sends a **Content ID claim**, so the ad money goes to him. A strike is rare |
| xQc, Ludwig, CaseOh, Jynxzi, others | No public statement found | Check Content Rewards / clipping.net on Wednesday | Same as Speed: claims are possible, takedowns are possible |

→ **Before you post: search Content Rewards and clipping.net for each watchlist name.** A campaign is the only clean licence, and it is also where the money comes from (WORKFLOW §4).
→ Campaign footage is licensed **only for that campaign's clips**. Do not reuse Rivet footage on your own accounts.

## 3. Credit (what we do)
No platform has a legal credit format. Credit is courtesy, it keeps streamers and their communities friendly, and campaign briefs often require it. Our standard:
- **On video:** the `@streamer` pill on the thumbnail plus a 2 s end card that says "● LIVE NOW", the name, and the right link (`twitch.tv/x`, or `youtube.com/@x` for YouTube-only streamers like Speed). ✅ live.py and vod.py already choose the right link.
- **In the caption/description:** `🎥 @streamer`. ✅ Written into every `.txt` and used by publish.py.
- **In the YouTube description:** a full clickable link ("Watch the full stream: https://www.twitch.tv/ludwig"). On YouTube, `@name` only links when that YouTube handle exists and matches. ✅ render_seam.py writes a `LINK:` line, and publish.py adds it. Older clips fall back to the channel in the clip log.
- **Campaign clips:** the brief decides. Use the exact handle or hashtag it requires on every platform. Only rules written **in the brief** can be used to reject your clip.

## 4. YouTube
- **Reused content policy (monetization):** clips, compilations and reactions need **substantial added value**: commentary, editing, story, ranking. This applies **even with the streamer's permission**, and it can demonetize the **whole channel**, not only one video.
- **Since Oct 2026, Shorts reach:** channels that mostly re-upload clips with small edits, automated voiceovers or the same template get **less reach**. Clips are not banned.
- **Content ID:** a claim sends that Short's revenue to the claimant. Claimed Shorts **over 60 s are not monetizable** → keep GTA clips under 60 s.
- **GTA violence (Sept 2026 update):** for graphic content, the **first 7 s** must be safe for ads. Titles and thumbnails are reviewed on their own. Avoid gore and NPC-cruelty frames as the hook or cover.
- Do not burn music into the file. Add trending sounds only from the in-app library.

## 5. TikTok
- **Unoriginal content** (copied, slightly changed, other people's videos with no new idea) is **excluded from Creator Rewards** and gets less reach. A watermark or logo does not make it yours.
- Creator Rewards needs 10k followers, 100k views in 30 days, videos ≥ 1 min, and original content. You cannot reach this in launch week.
- Reposting without permission can still lead to an IP takedown, **even with credit**.

## 6. Rockstar / Take-Two (GTA 6)
Rockstar's general video policy (updated Jan 2025) targets:
1. Videos that show the **ending**
2. **Edited compilations of cutscenes or plot dialogue** ("full movie" cuts)
3. Standalone **major story reveals**

A spoiler warning does **not** protect you. There is no end date. → Clip **reactions and gameplay chaos**. Never post a clip where the cutscene is the content. Do not title a clip "ending" or "story". Keep the review step mandatory.

## 7. Paid campaign clips: ad label
A paid campaign clip is advertising. In Germany (UWG §5a) and on TikTok, IG and YouTube, it needs a disclosure: the platform's "paid partnership / branded content" toggle and/or `#ad` / `#Werbung`. ✅ Render campaign clips with `render_seam.py … --ad`. That puts `#ad #Werbung` first in the caption and adds an AD reminder line. Turn on the toggle by hand when you post.

## 8. Checklist for each clip
- [ ] Streamer is in an active campaign, **or** you accept the claim/takedown risk (own account)
- [ ] Our own layer is in it: banner/premise, captions, story cut, chat, ranking (not a raw re-upload)
- [ ] Under 60 s (GTA), first 7 s are ad-safe, no gore on the cover
- [ ] No cutscene-led or ending clip, no story spoiler in the title
- [ ] Credit: pill + end card + `🎥 @streamer` + full link in the description
- [ ] Campaign: the brief's exact tag, CTA and length, plus the ad label
- [ ] No burned-in music

## Sources
- YouTube reused content / Shorts reach: [vidIQ](https://vidiq.com/blog/post/youtube-reused-content-policy-guide/), [Android Headlines](https://www.androidheadlines.com/2026/10/youtube-cuts-reach-reuploaded-shorts-originality-push.html), [Dexerto](https://www.dexerto.com/youtube/youtube-cracks-down-on-clipping-channels-in-shorts-update-prioritizing-original-content-3415700/), [PPC Land](https://ppc.land/re-uploaded-shorts-lose-reach-as-youtube-favours-original-clips/)
- YouTube GTA violence rules: [Dexerto](https://www.dexerto.com/gta/youtube-updates-gaming-violence-monetization-rules-ahead-of-gta-6-launch-3405945/), [Gaming Amigos](https://www.gamingamigos.com/post/youtube-updates-monetization-graphic-gaming-gta-6)
- Twitch rights: [Twitch Creator Camp](https://twitch.tv/creatorcamp/paths/getting-started-on-twitch/copyrights-and-your-channel), [Bird & Bird](https://brandwrites.twobirds.com/post/102itse/copyright-of-streamers-on-twitch-and-its-relationship-with-traditional-media)
- Content Rewards: [Is clipping legal](https://contentrewards.com/articles/is-clipping-legal), [Clipper terms](https://www.contentrewards.com/terms-of-service/clippers), [Get paid to clip streamers](https://contentrewards.com/articles/get-paid-clip-streamers)
- Streamers: [ClipSpeed on IShowSpeed](https://www.clipspeed.ai/blog/clip-ishowspeed-videos-viral-shorts.html), [Clyper programs](https://www.clyper.io/clipping-programs), [Lumina Clippers](https://luminaclippers.com/blog/clipping-streamers)
- TikTok: [FindClout](https://findclout.com/blog/tiktok-creator-rewards-reposted-clips), [Social Boost Digital](https://socialboostdigital.com/blog/tiktok-creator-rewards-unoriginal-content-flag)
- Rockstar: [Tbreak](https://tbreak.com/gta-6-spoilers-rockstar-video-takedown-policy/), [finalboss.io](https://finalboss.io/gta-6-spoiler-takedowns-what-rockstar-targets-and-safer-coverage), [Insider Gaming](https://insider-gaming.com/rockstar-might-dmca-gta-6-spoilers/)
