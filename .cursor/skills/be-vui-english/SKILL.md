---
name: be-vui-english
description: >-
  Builds and reviews the Bé Vui English kids channel: two daily vocabulary
  Shorts, a Sunday recap, local checks, and the weekly email review. Use when
  the user asks about Bé Vui English, kids English videos, or this channel's
  schedule and review mail.
---

# Bé Vui English

Reply to the user in Vietnamese. Spoken words in the videos are English only. Vietnamese meaning stays on screen and is not spoken. Use `.cursor/skills/be-vui-youtube/SKILL.md` when packaging, reviewing retention, or deciding the next video.

The user assigned this agent as the main manager of Bé Vui English and wants results: views, subscribers, and revenue progress. Do not narrate topics or production steps unless asked. Report mail stays on the same address already used for channel reports.

Study rival kids channels for format, length, title shape, and posting rhythm. Make original videos. Do not copy their footage, songs, characters, or scripts.

Publishing, hiding weak videos, playlists, and Made for Kids changes are allowed when Studio access exists. After each publish, send the result mail to the channel report address. Keys stay in `.env` and are never printed. Do not buy views, subscribers, or engagement.

Channel: https://www.youtube.com/@BeVuiEnglish — kids 1–6, Made for Kids. No comment replies.

## Daily pack

| Slot | File | Job |
|---|---|---|
| Daily | `short-1.mp4` + `short-2.mp4` | One English word each, rabbit teacher, repeat-after-me |
| Sunday | `dai-tuan.mp4` | 1280×720 recap of the week's words, about 5 minutes, with time for the child to repeat |

Built by `bevui/lam_short.py` and `bevui/lam_dai.py`. Verified by `bevui/kiem_dinh.py` and `bevui/so_sanh.py`. Both must pass before any Studio step. Shorts need large moving letters that jump, fly, or turn into a large moving picture. A one-letter word such as A, B, or C must be larger than the letters inside a longer word. A held picture must touch the teacher's hands, with a gap of at most 8 px. Before publish, watch same-niche rival Shorts and reject a pack whose letters or picture stay small or nearly still. Default job does not open Studio. Publish with `bevui/dang.py` only after both checks pass. The home-PC 07:00 task only builds and checks. It does not publish.

Automation, Vietnam time:

- 07:00 daily: `chay_an.py --now` builds and local-checks. Home PC registers this with `bevui/dang_ky_lich.ps1`.
- 19:00 daily: publish the day's pack with `bevui/dang.py`, Public and Made for Kids, then send the result mail. This is the posting slot for early views. After publish, reopen the edit page and confirm the saved tags include the Vietnamese search phrase, then open the topic playlist and confirm the new Short is listed.
- 22:00 daily: `chay_kenh.py` measures the channel.
- Sunday 22:00: `chay_tuan.py` measures and emails the review.

Weekly review: `python bevui/phan_tich_kenh.py --mail`.

## Write rules

1. One word per Short. Big English word, Vietnamese meaning on screen, child repeats three times. Speak every line in English with `en-US-JennyNeural`. Do not speak the Vietnamese meaning. From the first second, Thỏ thầy acts the word: eat, hold, hop, point, wave, cheer. The picture stays on screen while the letters fly.
2. Title is bilingual, max 100 characters, names the word.
3. Description says the video is for children and tells parents to watch along.
4. No Veo, Pippit, or Canva watermark. No copied rival characters.
5. Hide the 9-second duplicate uploads and other videos that hurt the channel once Studio access exists.

## Verify

```bash
python bevui/kiem_dinh.py output/bevui/YYYY-MM-DD
```
