---
name: be-vui-english
description: >-
  Builds and reviews the Bé Vui English kids channel: one daily bilingual
  long video and one Short cut from it, local checks, and the weekly email review. Use when
  the user asks about Bé Vui English, kids English videos, or this channel's
  schedule and review mail.
---

# Bé Vui English

Reply to the user in Vietnamese. Videos are bilingual: every spoken English line is followed right away by its spoken Vietnamese translation ("Hello" then "Xin chào"). Use `.cursor/skills/be-vui-youtube/SKILL.md` when packaging, reviewing retention, or deciding the next video.

The user assigned this agent as the main manager of Bé Vui English and wants results: views, subscribers, and revenue progress. Do not narrate topics or production steps unless asked. Report mail stays on the same address already used for channel reports.

Study rival kids channels for format, length, title shape, and posting rhythm. Make original videos. Do not copy their footage, songs, characters, or scripts.

Publishing, hiding weak videos, playlists, and Made for Kids changes are allowed when Studio access exists. After each publish, send the result mail to the channel report address. Keys stay in `.env` and are never printed. Do not buy views, subscribers, or engagement.

Channel: https://www.youtube.com/@BeVuiEnglish — kids 1–6, Made for Kids. Keep videos Made for Kids even though YouTube turns comments off on them.

## Daily pack

From 2026-12-31 the channel uses the bilingual topic format. The owner found the old 16-second one-word Shorts too short and dull.

The owner asked for exactly one long video and one Short every day, with the Short cut from that long video.

| File | Job |
|---|---|
| `video-dai.mp4` | 1280×720, at least 9 minutes (the owner requires this for watch time and revenue): four parts of four new words each, a short story, five different games, a word parade, and a lead-in to tomorrow. Add real content when more length is needed; never loop footage |
| `short-1.mp4` | One contiguous part of that long video, about 50 seconds. Same scenes and timing, audio cut from the long video, picture rearranged vertically |

The plan lives in `bevui/ke_hoach.txt` and is read by `bevui/chu_de.py`. `bevui/canh.py` draws the scenes and `bevui/song_ngu.py` builds both videos together. Art is Noto Emoji 3D (OFL) stored in `bevui/assets/hinh/<codepoint>.webp`; add the webp for any new emoji from `googlefonts/noto-emoji` `3D/png/512`. The videos form one continuing journey. Each day is one chapter with its own play style, different from the day before. A chapter has four parts and a short story of at least six `* word | English | Vietnamese` lines using that chapter's words. The first three parts close by leading into the next part, and the last leads into tomorrow. The Short is cut from part 1 unless the chapter line names part 2. Never repeat a topic, target word, main picture, or sentence, and never reorder published chapters. Append new chapters at the end, rewrite the previous last closing line to lead into them before it is published, use an existing playlist, and run `python3 bevui/chu_de.py` to check. Keep at least two weeks of unused chapters; the build stops when they run out.

`bevui/kiem_dinh.py` and `bevui/so_sanh.py` must both pass before any Studio step. Default job does not open Studio. Publish with `bevui/dang.py` only after both checks pass. The home-PC 07:00 task only builds and checks. Cloud publish runs after those checks pass.

Automation, Vietnam time:

- 07:00 daily: run `python3 bevui/dang.py --day YYYY-MM-DD`. It builds the pack, runs `kiem_dinh.py` and `so_sanh.py`, and publishes the long video and then the Short only when both pass. It uploads Public and Made for Kids, saves and rechecks tags and playlist, and sends the result mail. The outcome is saved in `output/bevui/YYYY-MM-DD/ket-qua.json`. A day with nothing published moves its lessons to the next day. Use `--thu` to rehearse a day without uploading or mailing. Home PC registers the build-only task with `bevui/dang_ky_lich.ps1`.
- 08:00 daily: run `python3 bevui/binh_luan.py`. If there are unreplied comments, write a short, friendly, kid-safe reply for each in the commenter's language to `output/bevui/tra-loi.json` and post with `binh_luan.py --tra-loi`. Skip spam and abuse. Never ask for personal information.
- Sunday 19:00: weekly review. This is the main decision point of the week.

## Weekly review

1. Run `python3 bevui/phan_tich_kenh.py` and read `output/bevui/kenh-tuan.txt`.
2. Check whether last week's plan in `output/bevui/huong-tuan.json` worked.
3. Watch the best and weakest public Shorts and long videos. Compare with same-niche rivals.
4. Write `output/bevui/ke-hoach-tuan.txt`: one main direction for next week, the videos or lessons to change, what to stop, the view and subscriber targets, and how this moves the channel toward revenue.
5. Run `python3 bevui/chay_tuan.py --huong output/bevui/ke-hoach-tuan.txt` to mail the review and save the plan.
6. Extend `bevui/ke_hoach.txt` with new chapters that continue the journey. Favor play styles that performed best, keep consecutive days different, and add new styles when useful.
7. Apply the plan to the pipeline before Monday 07:00, and follow it on every daily run that week.

## Write rules

1. One surprising, kid-friendly, never-repeated chapter per day (adventures, guessing games, silly twists, counting games). Open with a curious hook. Every English line is followed by its Vietnamese translation, spoken and on screen.
2. Title is bilingual, max 100 characters: English topic, curious Vietnamese name, then a search phrase.
3. Description says the video is for children and tells parents to watch along.
4. No Veo, Pippit, or Canva watermark. No copied rival characters.
5. Hide the 9-second duplicate uploads and other videos that hurt the channel once Studio access exists.

## Verify

```bash
python bevui/kiem_dinh.py output/bevui/YYYY-MM-DD
```
