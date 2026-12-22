---
name: be-vui-english
description: >-
  Builds and reviews the Bé Vui English kids channel: two daily vocabulary
  Shorts, a Sunday recap, local checks, and the weekly email review. Use when
  the user asks about Bé Vui English, kids English videos, or this channel's
  schedule and review mail.
---

# Bé Vui English

Reply to the user in Vietnamese. Spoken words in the videos stay English. On-screen meaning may be Vietnamese.

Do not publish, upload, or hide videos unless the user explicitly asks. Keys stay in `.env` and are never printed.

Channel: https://www.youtube.com/@BeVuiEnglish — kids 1–6, Made for Kids. No comment replies.

## Daily pack

| Slot | File | Job |
|---|---|---|
| Daily | `short-1.mp4` + `short-2.mp4` | One English word each, rabbit teacher, repeat-after-me |
| Sunday | `dai-tuan.mp4` | 1280×720 recap of the week's words, at least 3 minutes |

Built by `bevui/lam_short.py` and `bevui/lam_dai.py`. Verified by `bevui/kiem_dinh.py`. `ĐẠT` is required before any Studio step. Default job does not open Studio.

Automation, Vietnam time, after `bevui/dang_ky_lich.ps1` is run on the home PC:

- 07:00 daily: `chay_an.py --now` builds and local-checks.
- 20:00 daily: `chay_kenh.py` measures the channel.
- Sunday 21:00: `chay_tuan.py` measures and emails the review.

Weekly review: `python bevui/phan_tich_kenh.py --mail`.

## Write rules

1. One word per Short. Big English word, Vietnamese meaning, child repeats three times.
2. Title is bilingual, max 100 characters, names the word.
3. Description says the video is for children and tells parents to watch along.
4. No Veo, Pippit, or Canva watermark. No copied rival characters.
5. Hide the 9-second duplicate uploads only when the user asks.

## Verify

```bash
python bevui/kiem_dinh.py output/bevui/YYYY-MM-DD
```
