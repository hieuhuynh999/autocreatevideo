"""Bản demo offline: dữ liệu giả lập, đồng hồ giả lập, thư mục riêng."""

from __future__ import annotations

import os
import shutil
from datetime import datetime
from pathlib import Path

from .config import KIT_ROOT, load_settings, read_json, setup_logging, sha256_file, write_json, write_text
from .pipeline import Pipeline, single_instance
from . import tts
from .render import ENCODE, check_disk, run

FIXTURES = KIT_ROOT / "fixtures"
DEMO_DAY = "2026-12-31"


def demo_settings(home: Path | None = None, voice: bool = False):
    s = load_settings(KIT_ROOT / "settings.toml", home or KIT_ROOT / ("demo-voice" if voice else "demo-run"), demo=True)
    s["tts"]["enabled"] = voice
    s["live"]["host_available"] = True  # chỉ để minh họa kế hoạch LIVE
    return s


def make_clip(dest: Path, seed: int, seconds: float = 8, size: str = "360x360"):
    dest.parent.mkdir(parents=True, exist_ok=True)
    part = dest.with_name(dest.stem + ".part.mp4")
    source = "testsrc2" if seed % 2 == 0 else "testsrc"
    run(["-y", "-f", "lavfi", "-i", f"{source}=size={size}:rate=24:duration={seconds}",
         "-vf", f"hue=h={(seed * 47) % 360}:s=0.8", *ENCODE, part])
    os.replace(part, dest)


def prepare(s) -> None:
    inputs = s.path("inputs")
    if (inputs / "manifest.json").exists():
        return  # giữ nguyên dữ liệu để lần chạy sau không tạo job mới
    check_disk(inputs, s)
    catalog = read_json(FIXTURES / "demo_catalog.json")
    write_text(inputs / "evidence" / "demo.txt", "Chứng cứ giả lập cho bản demo.\n")
    assets, seed = [], 0
    for product in catalog["products"]:
        product["updated_at"] = f"{DEMO_DAY}T00:00:00+07:00"
        for clip in product["clips"]:
            path = inputs / clip["path"]
            make_clip(path, seed, 12 if s["tts"]["enabled"] else 8)
            seed += 1
            if product.get("rights_approved"):
                continue  # cố ý thiếu manifest để minh họa việc chặn cờ tự khai
            assets.append({
                "path": clip["path"], "kind": "video", "sha256": sha256_file(path), "sku": product["sku"],
                "color": clip["color"], "owner": "Demo", "approved_by": "Demo", "tiktok_commercial": True,
                "edit_allowed": True, "expires_at": "2099-01-01T00:00:00+07:00", "evidence": "evidence/demo.txt",
                "model_scope": "none", "audio_scope": "none",
            })
    write_json(inputs / "catalog.json", catalog)
    shutil.copyfile(FIXTURES / "demo_metrics.csv", inputs / "metrics.csv")
    write_json(inputs / "manifest.json", {"demo": True, "assets": assets})


def run_demo(s=None, echo=print) -> bool:
    s = s or demo_settings()
    with single_instance(s.path("database").with_suffix(".lock")):
        setup_logging(s.path("logs"))
        echo(f"DEMO offline, ngày giả lập {DEMO_DAY}, thư mục {s.home}")
        if s["tts"]["enabled"] and not tts.installed():
            raise tts.TTSUnavailable("chưa cài VieNeu. Chạy: pip install -r requirements-tts.txt")
        prepare(s)
        pipe = Pipeline(s, datetime.fromisoformat(f"{DEMO_DAY}T00:00:00+07:00"))
        try:
            before = len(pipe.store.jobs())
            ok = True
            for clock in sorted({i["time"] for i in s.schedule}):
                pipe.now = pipe.at(clock)
                ok = pipe.run_due(echo) and ok
            jobs = pipe.store.jobs()
            echo(f"Job mới: {len(jobs) - before}. Tổng job: {len(jobs)}.")
            for job in jobs:
                output = pipe.store.output(job["id"])
                info = ""
                if output:
                    m = output["data"]["render"]
                    info = f" | render {m['render_seconds']}s, {m['bytes'] / 2**20:.2f} MB, RAM đỉnh {m['peak_memory_mb']} MB"
                    if "tts" in job["plan"]:
                        t = job["plan"]["tts"]
                        info += f" | giọng {t['voice']} {t['seconds']}s, RAM {t['peak_memory_mb']} MB"
                where = pipe.out / f"slot-{job['slot']}" / "video.mp4"
                echo(f"  slot-{job['slot']} {job['state']} {job['plan']['title']}{info} | {job['reason'] or where}")
            echo(f"Báo cáo: {pipe.out / 'report.html'}")
            return ok
        finally:
            pipe.close()
