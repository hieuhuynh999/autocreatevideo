"""Dựng video dài song ngữ mỗi ngày và cắt Short từ đó. Mỗi câu tiếng Anh có câu tiếng Việt ngay sau."""

from __future__ import annotations

import asyncio
import hashlib
import json
import math
import shutil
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
LONG = "video-dai"
TARGET = 550  # giây, chừa dư trên mốc chín phút
MAX_EXTRA = 5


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


def timeline(ep, scenes, gap=0.55, offset=0.0):
    """Trả về các cảnh có mốc thời gian và danh sách âm thanh."""
    plan, sounds, clock = [], [], offset
    for sc in scenes:
        kind = sc["kind"]
        style = ep["style"]
        reveal = REVEAL.get(style, 0.0) if kind == "item" else 0.0
        if kind == "name":
            reveal = 2.4  # bé tự gọi tên trước khi nghe đáp án
            sounds += [(clock + 0.3 + i * 0.7, sfx("tick")) for i in range(3)]
        elif kind == "missing":
            reveal = 2.2  # cho bé nhìn và nhớ bốn hình
            sounds.append((clock + reveal, sfx("pop")))
        elif reveal:
            sounds.append((clock, sfx("shake")))
        t = reveal + (0.05 if kind == "hook" else 0.2)
        if kind in ("item", "answer", "outro", "echo", "found", "name", "verdict", "parade"):
            sounds.append((clock + reveal, sfx("chime" if kind not in ("item", "echo", "parade") or reveal else "pop")))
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
        if kind in ("quiz", "missing", "truth"):
            step = 0.6 if kind == "quiz" else 0.8
            wait = t - gap + 0.2
            sounds += [(clock + wait + i * step, sfx("tick")) for i in range(3)]
            t = wait + 3 * step
        if kind == "echo":
            wait = t - gap + 0.2
            t = wait + 1.6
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


def mix(chapter, style, sounds, total, wav):
    audio = music(total, chapter) * (1.6 if style == "music" else 1.0)
    for at, s in sounds:
        o = int(at * SR)
        n = min(len(s), len(audio) - o)
        if n > 0:
            audio[o:o + n] += s[:n]
    peak = np.max(np.abs(audio))
    if peak > 0.95:
        audio *= 0.95 / peak
    with wave.open(str(wav), "w") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(SR)
        f.writeframes((audio * 32767).astype(np.int16).tobytes())


def draw(args):
    """Vẽ phần hình của một nhóm cảnh. Âm thanh ghép sau."""
    ep, plan, dest, layout, first = args
    w, h = canh.LAYOUTS[layout]["size"]
    proc = subprocess.Popen(
        [dung.ffmpeg(), "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}",
         "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
         "-pix_fmt", "yuv420p", "-threads", "2", str(dest)],
        stdin=subprocess.PIPE)
    for p in plan:
        for i in range(p["frames"]):
            t = i / FPS
            seg, mouth = _seg(p, t)
            img = canh.frame(ep, p["scene"], seg, t, p["start"] + t, layout, mouth)
            if i == 0 and first:
                img.save(first)
                first = None
            proc.stdin.write(img.tobytes())
    proc.stdin.close()
    if proc.wait():
        raise RuntimeError(f"Không dựng được {dest}")
    return dest


UPLOAD_MAX = 47_000_000  # Chrome qua CDP không nhận file trên 50 MB


def fit_upload(dest):
    """Hạ dần chất lượng hình tới khi file đủ nhỏ để tải lên. Tiếng giữ nguyên."""
    for crf in (22, 25, 28, 31):
        if dest.stat().st_size <= UPLOAD_MAX:
            return
        tmp = dest.with_name("nen.mp4")
        _ff("-i", dest, "-map", "0:v", "-map", "0:a", "-c:v", "libx264", "-preset", "veryfast", "-crf", crf,
            "-pix_fmt", "yuv420p", "-c:a", "copy", "-movflags", "+faststart", tmp)
        tmp.replace(dest)


def _ff(*args):
    subprocess.run([dung.ffmpeg(), "-y", "-loglevel", "error", *map(str, args)], check=True)


def beats_of(plan, offset=0.0):
    out = []
    for p in plan:
        for q in p["pairs"]:
            out.append({"speech": q["en"], "lang": "en", "at": round(p["start"] - offset + q["e0"], 2)})
            out.append({"speech": q["vi"], "lang": "vi", "at": round(p["start"] - offset + q["v0"], 2)})
    return out


def day_plan(chapter):
    """Dòng thời gian chung của video dài. Short dùng lại đúng một đoạn trong đó."""
    cut = chu_de.cut_part(chapter)
    scenes = chu_de.script(cut)
    gap, sec = 0.55, timeline(cut, scenes)[2]
    if sec < 42:  # giãn nhịp nghỉ để bé kịp nhắc lại
        n = sum(len(s["pairs"]) for s in scenes)
        gap += min(0.8, (43 - sec) / n)
    for extra in range(MAX_EXTRA + 1):  # thêm lượt chơi tới khi đủ chín phút
        sections, sounds, clock = [], [], 0.0
        todo = chu_de.long_script(chapter, extra)
        prepare([sc for s in todo for sc in s["scenes"]])
        for s in todo:
            is_cut = s["ep"]["part"] == cut["part"]
            plan, snd, end = timeline(s["ep"], s["scenes"], gap if is_cut else 0.7, clock)
            sections.append(dict(s, plan=plan, start=clock, end=end, cut=is_cut, extra=extra))
            sounds += snd
            clock = end
        if clock >= TARGET:
            break
    return sections, sounds, clock


def _save(folder, name, meta):
    meta = {"file": f"{name}.mp4", **meta, "category": "Giáo dục", "video_language": "Tiếng Anh",
            "title_language": "Tiếng Việt", "made_for_kids": True, "format": FORMAT,
            "motion": "canh-chuyen-dong", "voice": "en-vi", "action": "nhan-vat"}
    (folder / f"{name}.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    return meta


def build_day(folder, chapter):
    """Dựng video dài của ngày, rồi cắt một đoạn của nó thành Short."""
    work, short_work = folder / "dai", folder / "short-1"
    for d in (work, short_work):
        shutil.rmtree(d, ignore_errors=True)
        d.mkdir(parents=True)
    for old in ("short-2.mp4", "short-2.json", "dai-tuan.mp4", "dai-tuan.json"):
        (folder / old).unlink(missing_ok=True)
    sections, sounds, total = day_plan(chapter)
    cut = next(s for s in sections if s["cut"])
    ep, parts = cut["ep"], chu_de.chapter_parts(chapter)

    # Chia nhỏ để dựng song song.
    tall = [(ep, cut["plan"][i:i + 2], short_work / f"c{i:02d}.mp4", "tall", short_work / "first.png" if i == 0 else None)
            for i in range(0, len(cut["plan"]), 2)]
    wide = [(s["ep"], s["plan"][i:i + 4], work / f"c{n}-{i:02d}.mp4", "wide", None)
            for n, s in enumerate(sections) for i in range(0, len(s["plan"]), 4)]
    with Pool(4) as pool:
        clips = pool.map(draw, tall + wide, chunksize=1)
    dung.concat(clips[len(tall):], work / "hinh.mp4")
    dung.concat(clips[:len(tall)], short_work / "hinh.mp4")

    wav = work / "audio.wav"
    mix(chapter, ep["style"], sounds, total, wav)
    final = folder / f"{LONG}.mp4"
    _ff("-i", work / "hinh.mp4", "-i", wav, "-map", "0:v", "-map", "1:a", "-c:v", "copy",
        "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-ar", SR, "-ac", 2, "-c:a", "aac", "-b:a", "160k",
        "-t", f"{total:.3f}", "-movflags", "+faststart", final)
    fit_upload(final)

    # Cắt tiếng trực tiếp từ video dài; hình là cùng đoạn đó xếp lại theo khung dọc.
    length = cut["end"] - cut["start"]
    _ff("-i", short_work / "hinh.mp4", "-ss", f"{cut['start']:.3f}", "-t", f"{length:.3f}", "-i", final,
        "-map", "0:v", "-map", "1:a", "-c:v", "copy",
        "-af", f"afade=t=in:d=0.05,afade=t=out:st={length - 0.4:.3f}:d=0.4", "-c:a", "aac", "-b:a", "160k",
        "-movflags", "+faststart", folder / "short-1.mp4")
    for f in [*clips, wav, work / "hinh.mp4", short_work / "hinh.mp4"]:
        f.unlink()

    canh.thumbnail(parts).save(folder / "thumbnail-dai.png")
    marks = [f"{int(s['start'] // 60)}:{int(s['start'] % 60):02d} {s['name']}" for s in sections]
    long_meta = _save(folder, LONG, {
        "title": chu_de.long_title(chapter), "description": chu_de.long_description(chapter, marks),
        "word": ep["chapter_en"], "chapter": chapter, "extra": sections[0]["extra"], "tags": chu_de.long_tags(chapter),
        "playlist": chu_de.playlist_for(parts[0]), "scenes": sum(len(s["plan"]) for s in sections),
        "beats": [b for s in sections for b in beats_of(s["plan"])],
    })
    short_meta = _save(folder, "short-1", {
        "title": chu_de.title_for(ep), "description": chu_de.description_for(ep),
        "word": ep["word"], "chapter": chapter, "tags": chu_de.tags_for(ep), "playlist": chu_de.playlist_for(ep),
        "cut_from": {"file": final.name, "start": round(cut["start"], 3), "end": round(cut["end"], 3)},
        "scenes": len(cut["plan"]), "beats": beats_of(cut["plan"], cut["start"]),
    })
    return [long_meta, short_meta]
