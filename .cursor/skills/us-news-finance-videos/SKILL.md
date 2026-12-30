---
name: us-news-finance-videos
description: >-
  Builds and checks the daily U.S. news Short (one story) and the Sunday
  weekly recap longer than 9 minutes, with retention hooks and rival comparison. Use when
  the user asks for a U.S. news Short, layout or safe-zone checks, rival
  Short analysis, weekly channel review, or updates to this daily pipeline.
---

# U.S. news and finance Shorts

Reply to the user in Vietnamese. Spoken words in the videos stay English.

Do not publish, upload, or schedule anything on YouTube, TikTok, or email unless the user explicitly asks. Keys stay in `.env` and are never printed.

## Daily pack (current)

Since 2026-12-21 the pack is built for watch time and a single niche:

| Slot | File | Job |
|---|---|---|
| Daily news | `short-tin.mp4` + `short-tin-2.mp4` | Two separate U.S. stories, ranked and hooked |
| Sunday recap | `dai-tuan.mp4` | 1280×720 weekly recap, longer than 9 minutes, sourced stories from that week |

Daily IRS/calendar money Shorts are stopped. After local `ĐẠT`, Studio publishes **Public immediately** (no schedule). Keep old videos: their public views still count toward YPP. Hide only near-zero duplicate reuploads (`us-daily/an_trung.py`).

Built by `us-daily/lam_short.py` and `us-daily/lam_dai.py`. Verified by `us-daily/kiem_dinh.py`. Do **not** cut Shorts out of a 1280×720 long video.

Automation (Vietnam time):

**Paused since 2026-12-31 while YouTube has removed the channel.** Do not build, publish, reply to comments, update playlists, or send scheduled mail until the user asks to resume. To resume, set `PAUSED = False` in `us-daily/nhip.py` and uncomment the `schedule` block in `.github/workflows/us-daily.yml`.

- Cloud is the primary host. GitHub Actions `us-daily.yml` on `main` retries every 30 minutes because scheduled runs can start hours late.
- Publish only from 6:00 AM New York: `chay_cloud.py lich` builds, checks, publishes. Skip if it is earlier or today's slot is already done.
- From 8:00 AM New York until 5:00 PM New York: measure the channel, reply to unreplied comments, update playlist `Top U.S. stories`. Cloud logs must show the measure, comment, and playlist results.
- Sunday from 9:00 AM New York: weekly review and email.
- Mark the publish slot done only after two public Shorts that New York day, plus the weekly recap on Sunday. The recap must be longer than 9 minutes.
- Do not publish at noon New York just because a delayed job finally started.
- When `YOUTUBE_REFRESH_TOKEN` is present, publish/comments/playlist use YouTube Data API (`dang_api.py`).
- Home PC scheduled tasks stay disabled so the local machine does not open jobs or pop windows. A manual local run may still claim a slot in `ca-lam.json` on branch `trang-thai`; cloud then skips that slot.

Weekly review: `python us-daily/phan_tich_kenh.py --mail`. Comment replies: `python us-daily/tuong_tac.py`. Playlist: `python us-daily/playlist.py`.

Retention, hooks, and rival-beat rules live in [retention.md](retention.md). The latest high-view rival snapshot is [rival-compare.md](rival-compare.md). Read both before changing scripts or layout.

## Write rules (short version)

**News**

1. Rank stories (two outlets, hot words, digits). Prefer power, war, China, chips, and Trump over generic labor or lifestyle. Make two separate Shorts from the top two different stories.
2. Hook is the outlet headline, attributed: "According to {outlet}: {headline}." Big on-screen text for muted viewers.
3. Re-hook is the first sentence of the outlet RSS summary, attributed. Speak later summary sentences, cited-article sentences, and another allowed outlet's summary of the same story, so the Short tells the day's news. Attribute the other outlet. Do not add a channel opinion such as "why it matters."
4. Credit the outlet and author. If a second allowed newsroom covered it, add that headline and link.
5. Close with follow CTA and the not-advice line. No invented facts. Keep the outlet headline unchanged. Numbers may appear only if they are in that outlet's RSS title or summary. Do not use newsroom photos. Each spoken beat gets its own original scene: a pen sketch of that place on paper when the line names a country or place, a running chip factory when the line is about chips, the reported action when that line describes a strike or attack, otherwise an illustration of that sentence. Do not draw events the headline and summary did not say.
6. Title is the outlet headline, max 100 characters. No date suffix, no `#Shorts` on the title.

## Pipeline

1. **Collect.** RSS in `us-daily/run.py` (PBS NewsHour, New York Times, NPR, including politics/world/U.S. desks). Pick the hottest pictured stories first, not the first RSS items. Optional `newspaper3k` only for an article the RSS already named.
2. **Write.** Follow [retention.md](retention.md). Do not invent seat counts, poll numbers, or prices.
3. **Speak.** `edge-tts`, `en-US-AndrewNeural`, rate `-4%`. First word ASAP; no greeting.
4. **Picture.** News: one original scene per spoken beat, Ken Burns motion, no newsroom photo. Map for a place line, action art for an action line. Money: new icon each beat. Captions word-highlight inside the phone safe zone.
5. **Check local first.** `python us-daily/kiem_dinh.py output/us-daily/YYYY-MM-DD` must print `ĐẠT` before any Studio open. `job.py` and `dang_studio.py` both refuse upload until local check passes. Also compare duration/loudness to `us-daily/doi_thu_short.json`.
6. **Rival deep dive (when asked).** `python us-daily/phan_tich_doi_thu.py` → `doi_thu_phan_tich.json`. Beat rivals on at least two retention axes before claiming an upgrade.

## Sources that were checked

Read [sources.md](sources.md) before adding a tool. Defaults:

- Production voice/layout: local `us-daily/lam_short.py` + Edge-TTS + dynamic 9:16 AI scene art (Pollinations FLUX, with local `scene-*.jpg` fallback)
- Installed YouTube channel skills (`.cursor/skills/yt-*` from `jakeschincariol/youtube-agent-skill`): `yt-script`, `yt-package`, `yt-shorts`, `yt-edit`, `yt-retention`, `yt-viral`, `yt-seo`, `yt-audit`, `yt-plan`, `yt-chapters`, `yt-comment`
- Retention craft (adapted, not copied wholesale): Spotlight-Revenue short-form-video-script-writer; xsrazy fyp-skills `video-hook`
- Rival measurement: `yt-dlp` + Deno JS runtime + `imageio_ffmpeg`
- Article text: `newspaper3k`
- Bar-chart race (rare): `dexplo/bar_chart_race` only with a sourced year table

## Verify

```bash
python us-daily/kiem_dinh.py output/us-daily/YYYY-MM-DD
```

`ĐẠT` means both daily news Shorts are present (plus the Sunday weekly recap, longer than 9 minutes) and every blocking check passed. Fix named errors and run again.
