"""Tiến trình con chạy VieNeu-TTS. Thoát ngay sau khi đọc xong để trả lại RAM."""

from __future__ import annotations

import json
import sys

import numpy as np


def peak_mb():
    try:
        if sys.platform == "win32":
            import ctypes
            from ctypes import wintypes

            class Counters(ctypes.Structure):
                _fields_ = [("cb", wintypes.DWORD), ("faults", wintypes.DWORD)] + [
                    (n, ctypes.c_size_t) for n in ("peak", "ws", "a", "b", "c", "d", "e", "f")]

            counters = Counters()
            counters.cb = ctypes.sizeof(counters)
            ctypes.windll.kernel32.GetCurrentProcess.restype = wintypes.HANDLE
            handle = wintypes.HANDLE(ctypes.windll.kernel32.GetCurrentProcess())
            ok = ctypes.windll.psapi.GetProcessMemoryInfo(handle, ctypes.byref(counters), counters.cb)
            return round(counters.peak / 2**20, 1) if ok else None
        import resource

        return round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024, 1)
    except Exception:
        return None


def syllables(text: str) -> int:
    from vieneu.v3turbo import normalize_to_chunks_v3_with_gaps

    chunks, _ = normalize_to_chunks_v3_with_gaps(text, max_chars=256)
    return sum(len(c.split()) for c in chunks)


def trim(audio, rate):
    """Bỏ khoảng lặng hai đầu."""
    win = rate // 50
    count = len(audio) // win
    if not count:
        return audio[:0]
    level = np.sqrt((audio[:count * win].reshape(count, win) ** 2).mean(axis=1))
    loud = np.flatnonzero(level > 0.01)
    if not len(loud):
        return audio[:0]
    return audio[max(0, loud[0] - 3) * win:(loud[-1] + 6) * win]


def problem(audio, rate, words: int) -> str:
    if not len(audio) or not np.isfinite(audio).all():
        return "âm thanh trống"
    per_word = len(audio) / rate / max(words, 1)
    if per_word > 0.5:
        return "đọc quá dài, có thể bị lặp hoặc thừa lời"
    if per_word < 0.12:
        return "đọc quá ngắn, có thể bị mất chữ"
    win = rate // 10
    count = len(audio) // win
    quiet = np.sqrt((audio[:count * win].reshape(count, win) ** 2).mean(axis=1)) < 0.005
    run = 0
    for q in quiet:
        run = run + 1 if q else 0
        if run > 15:
            return "có khoảng lặng bất thường"
    return ""


def main(request_path: str) -> int:
    import soundfile as sf
    from vieneu import Vieneu

    with open(request_path, encoding="utf-8") as handle:
        req = json.load(handle)
    result = {"error": "", "kind": "", "takes": []}
    engine = Vieneu(backend="onnx", threads=req["threads"])
    if req["voice"] not in {voice_id for _, voice_id in engine.list_preset_voices()}:
        result.update(error=f"VieNeu không có giọng '{req['voice']}'", kind="setup")
    else:
        rate = engine.sample_rate
        for text, out in zip(req["lines"], req["outputs"]):
            words = syllables(text)
            for take in range(1, req["takes"] + 1):
                audio = trim(np.asarray(engine.infer(text, voice=req["voice"], temperature=0.6), dtype=np.float32), rate)
                issue = problem(audio, rate, words)
                if not issue:
                    break
            if issue:
                result.update(error=f"giọng đọc không đạt sau {take} lần ({issue}): {text}", kind="speech")
                break
            sf.write(out, audio, rate, subtype="PCM_16")
            result["takes"].append(take)
    result["peak_memory_mb"] = peak_mb()
    with open(req["result"], "w", encoding="utf-8") as handle:
        json.dump(result, handle, ensure_ascii=False)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1]))
