"""Dựng video song ngữ: một câu tiếng Anh, ngay sau là câu tiếng Việt."""

from __future__ import annotations

import asyncio
import hashlib
import json
import math
import subprocess
import sys
import wave
from multiprocessing import Pool
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import canh
import chu_de
import dung

ROOT = Path(__file__).resolve().parents[1]
VOICES = ROOT / "output" / "bevui" / "giong"
SR = 44100
FPS = 30
VOICE = {"en": ("en-US-AriaNeural", "-6%", "+12Hz"), "vi": ("vi-VN-HoaiMyNeural", "-12%", "+0Hz")}
FORMAT = "song-ngu"


def _voice_path(text, lang):
    key = hashlib.sha1(f"{VOICE[lang]}|{text}".encode()).hexdigest()[:20]
    return VOICES / f"{lang}-{key}.wav"


def _spoken(text, lang):
    text = text.strip()
    return text if text[-1] in ".!?" else text + ("!" if lang == "en" else ".")


async def _fetch(jobs):
    import edge_tts

    gate = asyncio.Semaphore(6)

    async def one(text, lang):
        dest = _voice_path(text, lang)
        mp3 = dest.with_suffix(".mp3")
        voice, rate, pitch = VOICE[lang]
        async with gate:
            for attempt in range(6):
                try:
                    await edge_tts.Communicate(_spoken(text, lang), voice, rate=rate, pitch=pitch).save(str(mp3))
                    if mp3.stat().st_size > 500:
                        break
                except Exception:
                    pass
                await asyncio.sleep(2 * (attempt + 1))
            else:
                raise RuntimeError(f"Không đọc được câu: {text}")
        trim = "silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.03"
        subprocess.run([dung.ffmpeg(), "-y", "-i", str(mp3), "-af", f"{trim},areverse,{trim},areverse",
                        "-ac", "1", "-ar", str(SR), str(dest)], check=True, capture_output=True)
        mp3.unlink()

    await asyncio.gather(*(one(t, l) for t, l in jobs))


def prepare(scenes):
    VOICES.mkdir(parents=True, exist_ok=True)
    jobs = {(text, lang) for sc in scenes for pair in sc["pairs"] for text, lang in zip(pair, ("en", "vi"))}
    jobs = [j for j in jobs if not _voice_path(*j).exists()]
    if jobs:
        asyncio.run(_fetch(jobs))


def load(text, lang):
    with wave.open(str(_voice_path(text, lang))) as f:
        a = np.frombuffer(f.readframes(f.getnframes()), np.int16).astype(np.float32) / 32768
    rms = float(np.sqrt(np.mean(a ** 2))) or 1
    return a * min(4.0, 0.16 / rms)


# ---------- nhạc và hiệu ứng tự tạo ----------

def _t(sec):
    return np.arange(int(sec * SR)) / SR


def _note(freq, sec, decay=6.0):
    t = _t(sec)
    env = np.exp(-t * decay) * np.minimum(1, t / 0.005)
    return (np.sin(2 * np.pi * freq * t) + 0.3 * np.sin(4 * np.pi * freq * t) * np.exp(-t * 12)) * env


def _hz(m):
    return 440 * 2 ** ((m - 69) / 12)


def sfx(name):
    if name == "pop":
        t = _t(0.12)
        return 0.35 * np.sin(2 * np.pi * (300 + 5000 * t) * t) * np.exp(-t * 30)
    if name == "tick":
        return 0.25 * _note(1200, 0.1, 40)
    if name == "chime":
        out = np.zeros(int(0.9 * SR))
        for i, m in enumerate((84, 88, 91, 96)):
            n = _note(_hz(m), 0.6, 7)
            o = int(i * 0.07 * SR)
            out[o:o + len(n)] += 0.13 * n
        return out
    if name == "shake":
        out = np.zeros(int(0.8 * SR))
        rng = np.random.default_rng(1)
        for i in range(6):
            n = rng.standard_normal(int(0.05 * SR)) * np.exp(-_t(0.05) * 80)
            o = int(i * 0.12 * SR)
            out[o:o + len(n)] += 0.08 * n
        return out
    raise KeyError(name)


def music(sec, seed=0):
    beat = 60 / 112
    shift = (0, 2, -3, 5, -1, 3, 0)[seed % 7]
    chords = [tuple(m + shift for m in c) for c in ((60, 64, 67), (57, 60, 64), (53, 57, 60), (55, 59, 62))]
    tunes = ((0, 1, 2, 1, 0, 2, 1, 2), (2, 1, 0, 1, 2, 2, 1, 0), (0, 2, 1, 2, 0, 1, 2, 0))
    tune = tunes[seed % 3]
    bar = np.zeros(int(16 * beat * SR) + SR)
    for c, ch in enumerate(chords):
        for i in range(8):
            o = int((c * 4 + i / 2) * beat * SR)
            n = _note(_hz(ch[tune[i]] + 12), 0.5, 9) * 0.5
            bar[o:o + len(n)] += n
            if i % 2 == 0:
                b = _note(_hz(ch[0] - 12), 0.6, 5) * 0.6
                bar[o:o + len(b)] += b
    loop = int(16 * beat * SR)
    bar[:SR] += bar[loop:loop + SR]
    bar = bar[:loop]
    out = np.tile(bar, int(sec * SR / loop) + 1)[:int(sec * SR)]
    fade = min(len(out), SR)
    out[-fade:] *= np.linspace(1, 0, fade)
    return out * 0.055


# ---------- dòng thời gian ----------

REVEAL = {"shadow": 1.3, "box": 0.8, "zoom": 1.6, "hide": 1.3, "grow": 1.3}


def timeline(ep, scenes, gap=0.55):
    """Trả về các cảnh có mốc thời gian và danh sách âm thanh."""
    plan, sounds, clock = [], [], 0.0
    for sc in scenes:
        kind = sc["kind"]
        style = ep["style"]
        reveal = REVEAL.get(style, 0.0) if kind == "item" else 0.0
        if reveal:
            sounds.append((clock, sfx("shake")))
        t = reveal + (0.05 if kind == "hook" else 0.2)
        if kind in ("item", "answer", "outro"):
            sounds.append((clock + reveal, sfx("chime" if kind != "item" or reveal else "pop")))
        pairs = []
        for n, (en, vi) in enumerate(sc["pairs"]):
            if kind == "item" and style == "riddle" and n == 1:
                sounds.append((clock + t, sfx("tick")))
                reveal = t + 0.7
                sounds.append((clock + reveal, sfx("chime")))
                t = reveal + 0.15
            a, b = load(en, "en"), load(vi, "vi")
            e0 = t
            e1 = e0 + len(a) / SR
            v0 = e1 + 0.3
            v1 = v0 + len(b) / SR
            sounds += [(clock + e0, a), (clock + v0, b)]
            pairs.append({"en": en, "vi": vi, "e0": e0, "e1": e1, "v0": v0, "v1": v1})
            t = v1 + gap
        wait = None
        if kind == "quiz":
            wait = t - gap + 0.2
            sounds += [(clock + wait + i * 0.6, sfx("tick")) for i in range(3)]
            t = wait + 1.8
        if kind == "outro":
            t += 0.6
        frames = math.ceil(t * FPS)
        plan.append({"scene": sc, "start": clock, "frames": frames, "reveal": reveal, "pairs": pairs, "wait": wait})
        clock += frames / FPS
    return plan, sounds, clock


def _seg(p, t):
    seg = {"pair": None, "lang": "en", "t_pair": 0, "t_vi": None, "reveal": p["reveal"], "wait": p["wait"]}
    mouth = 0
    for i, q in enumerate(p["pairs"]):
        if t >= q["e0"] or (i == 0 and (t >= p["reveal"] or p["pairs"][0]["e0"] < p["reveal"])):
            seg.update(pair=i, t_pair=max(0.12 if p["scene"]["kind"] == "hook" else 0, t - q["e0"] + 0.1))
            seg["t_vi"] = t - q["v0"] if t >= q["v0"] else None
            seg["lang"] = "vi" if t >= q["v0"] else "en"
            if q["e0"] <= t < q["e1"] or q["v0"] <= t < q["v1"]:
                mouth = (1, 2, 1, 0)[int(t * 10) % 4]
    return seg, mouth


def render(ep, plan, sounds, total, dest, work, layout="tall"):
    work.mkdir(parents=True, exist_ok=True)
    audio = music(total, ep["chapter"]) * (1.6 if ep["style"] == "music" else 1.0)
    for at, s in sounds:
        o = int(at * SR)
        n = min(len(s), len(audio) - o)
        if n > 0:
            audio[o:o + n] += s[:n]
    peak = np.max(np.abs(audio))
    if peak > 0.95:
        audio *= 0.95 / peak
    wav = work / "audio.wav"
    with wave.open(str(wav), "w") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(SR)
        f.writeframes((audio * 32767).astype(np.int16).tobytes())
    w, h = canh.LAYOUTS[layout]["size"]
    proc = subprocess.Popen(
        [dung.ffmpeg(), "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}",
         "-r", str(FPS), "-i", "-", "-i", str(wav), "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
         "-pix_fmt", "yuv420p", "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-ar", str(SR), "-ac", "2",
         "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", str(dest)],
        stdin=subprocess.PIPE)
    for p in plan:
        for i in range(p["frames"]):
            t = i / FPS
            seg, mouth = _seg(p, t)
            img = canh.frame(ep, p["scene"], seg, t, p["start"] + t, layout, mouth)
            if i == 0 and p["start"] == 0:
                img.save(work / "first.png")
            proc.stdin.write(img.tobytes())
    proc.stdin.close()
    if proc.wait():
        raise RuntimeError(f"Không ghép được {dest}")
    wav.unlink()


def beats_of(plan):
    out = []
    for p in plan:
        for q in p["pairs"]:
            out.append({"speech": q["en"], "lang": "en", "at": round(p["start"] + q["e0"], 2)})
            out.append({"speech": q["vi"], "lang": "vi", "at": round(p["start"] + q["v0"], 2)})
    return out


def build_short(args):
    folder, key, name = args
    ep = chu_de.by_key(key)
    for old in (folder / name).glob("*"):
        if old.is_file():
            old.unlink()
    scenes = chu_de.script(ep)
    prepare(scenes)
    plan, sounds, total = timeline(ep, scenes)
    if total < 42:  # giãn nhịp nghỉ để bé kịp nhắc lại
        n = sum(len(p["pairs"]) for p in plan)
        plan, sounds, total = timeline(ep, scenes, 0.55 + min(0.8, (43 - total) / n))
    render(ep, plan, sounds, total, folder / f"{name}.mp4", folder / name)
    meta = {
        "file": f"{name}.mp4", "title": chu_de.title_for(ep), "description": chu_de.description_for(ep),
        "word": ep["word"], "tags": chu_de.tags_for(ep), "playlist": chu_de.playlist_for(ep),
        "category": "Giáo dục", "video_language": "Tiếng Anh", "title_language": "Tiếng Việt",
        "made_for_kids": True, "format": FORMAT, "motion": "canh-chuyen-dong", "voice": "en-vi",
        "action": "nhan-vat", "scenes": len(plan), "beats": beats_of(plan),
    }
    (folder / f"{name}.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    return meta


def build_shorts(folder, eps):
    prepare([sc for ep in eps for sc in chu_de.script(ep)])
    with Pool(2) as pool:
        return pool.map(build_short, [(folder, ep["word"], f"short-{i}") for i, ep in enumerate(eps, 1)])


def _long_part(args):
    work, i, key, quiz = args
    ep = chu_de.by_key(key)
    plan, sounds, total = timeline(ep, chu_de.script(ep, quiz), 0.8)
    dest = work / f"part-{i:02d}.mp4"
    render(ep, plan, sounds, total, dest, work / f"p{i:02d}", "wide")
    return dest, total, beats_of(plan)


def build_long(folder, eps):
    work = folder / "dai"
    work.mkdir(parents=True, exist_ok=True)
    for old in work.glob("*"):
        if old.is_file():
            old.unlink()
    prepare([sc for ep in eps for sc in chu_de.script(ep)])
    # Ước lượng để chọn số tập: khoảng 6–9 phút.
    est = [timeline(ep, chu_de.script(ep, False), 0.8)[2] for ep in eps]
    chosen, acc = [], 0.0
    for ep, sec in zip(eps, est):
        if acc > 480 and len(chosen) % 2 == 0:
            break
        chosen.append(ep)
        acc += sec
    quiz = acc < 300
    with Pool(4) as pool:
        parts = pool.map(_long_part, [(work, i, ep["word"], quiz) for i, ep in enumerate(chosen)])
    clips = [p[0] for p in parts]
    total = sum(p[1] for p in parts)
    final = folder / "dai-tuan.mp4"
    dung.concat(clips, final)
    canh.thumbnail(chosen).save(folder / "thumbnail-dai.png")
    chapters, at, beats = [], 0.0, []
    for ep, (_, sec, b) in zip(chosen, parts):
        chapters.append(f"{int(at // 60)}:{int(at % 60):02d} {ep['word']} - {ep['meaning']}")
        beats += [dict(x, at=round(x["at"] + at, 2)) for x in b]
        at += sec
    names = ", ".join(ep["word"] for ep in chosen)
    title = f"Học tiếng Anh cho bé song ngữ: {chosen[0]['chapter_name']} đến {chosen[-1]['chapter_name']}"
    if len(title) > 100:
        title = f"Học tiếng Anh cho bé song ngữ: {len(chosen)} chủ đề vui | Bé Vui English"
    meta = {
        "file": final.name, "title": title,
        "description": (f"Học tiếng Anh cho bé song ngữ Anh - Việt. {len(chosen)} chủ đề: {names}.\n"
                        "Mỗi câu tiếng Anh có câu tiếng Việt ngay sau.\n\n" + "\n".join(chapters) +
                        "\n\nBé Vui English — video dài Chủ nhật cùng Thỏ thầy.\n"
                        "Ba mẹ xem cùng bé. Video dành cho trẻ em.\n\n#BeVuiEnglish #HocTiengAnhChoBe #TiengAnhSongNgu"),
        "words": [ep["word"] for ep in chosen], "made_for_kids": True, "format": FORMAT,
        "motion": "canh-chuyen-dong", "voice": "en-vi", "beats": beats,
    }
    (folder / "dai-tuan.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    return meta
