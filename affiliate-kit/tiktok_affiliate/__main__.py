"""CLI: python -m tiktok_affiliate <lệnh>"""

from __future__ import annotations

import argparse
import sqlite3
import sys
from datetime import datetime
from pathlib import Path

from .config import Blocked, LowDisk, Transient, load_settings, setup_logging, sha256_file


def doctor(s) -> bool:
    checks = [("Python >= 3.11", sys.version_info >= (3, 11), sys.version.split()[0]),
              ("SQLite", True, sqlite3.sqlite_version),
              ("Múi giờ", True, str(s.tz))]
    try:
        import PIL

        from . import render
        checks.append(("Pillow", True, PIL.__version__))
        _, out, _ = render.run(["-encoders"], timeout=60)
        checks.append(("FFmpeg libx264", b"libx264" in out, render.ffmpeg()))
        free, need = render.free_gb(s.home), s["limits"]["min_free_disk_gb"]
        checks.append(("Ổ đĩa trống", free >= need, f"{free:.1f} GB (cần {need} GB)"))
        checks.append(("Font tiếng Việt", True, render.font_path("bold", s["video"]["font"])))
    except (ImportError, RuntimeError, OSError, Blocked, Transient) as exc:
        checks.append(("Thư viện/font", False, str(exc)))
    from . import tts
    cfg = tts.config(s)
    if cfg["enabled"]:
        checks.append(("Giọng đọc VieNeu", tts.installed(), cfg["voice"] if tts.installed() else "chạy pip install -r requirements-tts.txt"))
    checks.append(("Lịch", True, f"{len(s.schedule)} mốc, {len(s.slots)} slot video/ngày"))
    for name, ok, info in checks:
        print(f"[{'OK' if ok else 'LỖI'}] {name}: {info}")
    for name in ("catalog.json", "manifest.json"):
        if not (s.path("inputs") / name).exists():
            print(f"[LƯU Ý] Chưa có {s.path('inputs') / name}; chỉ cần khi chạy dữ liệu thật.")
    return all(ok for _, ok, _ in checks)


MANUAL = {"plan": ("sync-products", "sync-videos", "select", "script"), "render": ("render", "qc"),
          "report": ("report",), "live-plan": ("live-plan",)}


def main(argv=None) -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(prog="tiktok_affiliate", description="Bộ công cụ offline cho video TikTok Affiliate")
    parser.add_argument("--settings", type=Path, help="file TOML khác")
    parser.add_argument("--home", type=Path, help="thư mục làm việc khác")
    sub = parser.add_subparsers(dest="command", required=True)
    for name, text in (("doctor", "kiểm tra môi trường"), ("demo", "chạy bản demo"),
                       ("plan", "đồng bộ, chọn hàng và tạo kịch bản"), ("render", "render và kiểm tra chất lượng"),
                       ("run-daily", "chạy các bước đã tới giờ hôm nay"), ("report", "xuất báo cáo"),
                       ("live-plan", "soạn nội dung LIVE")):
        cmd = sub.add_parser(name, help=text)
        if name == "demo":
            cmd.add_argument("--voice", action="store_true", help="demo có giọng đọc AI")
            cmd.add_argument("--offline", action="store_true", help="dùng hình thử, không tải clip")
    sub.add_parser("tts-setup", help="tải mô hình giọng đọc và tạo câu nghe thử")
    sub.add_parser("hash", help="tính SHA256 để điền manifest").add_argument("file", type=Path)
    args = parser.parse_args(argv)
    try:
        if args.command == "hash":
            print(sha256_file(args.file))
            return 0
        s = load_settings(args.settings, args.home)
        if args.command == "doctor":
            return 0 if doctor(s) else 1
        from .demo import demo_settings, run_demo
        from .pipeline import Busy, Pipeline, single_instance
        from .tts import TTSUnavailable, setup
        try:
            if args.command == "tts-setup":
                print("Đang chuẩn bị mô hình giọng đọc (lần đầu cần mạng)...")
                print(f"Đã sẵn sàng. Câu nghe thử: {setup(s)}")
                return 0
            if args.command == "demo":
                return 0 if run_demo(demo_settings(args.home, args.voice), footage=not args.offline) else 1
            if s.home in (demo_settings().home, demo_settings(voice=True).home):
                print("Không chạy lệnh thật trong thư mục demo.", file=sys.stderr)
                return 1
            with single_instance(s.path("database").with_suffix(".lock")):
                setup_logging(s.path("logs"))
                pipe = Pipeline(s, datetime.now(s.tz))
                try:
                    ok = pipe.run_due() if args.command == "run-daily" else pipe.run_manual(MANUAL[args.command])
                finally:
                    pipe.close()
            return 0 if ok else 1
        except TTSUnavailable as exc:
            print(f"Lỗi: {exc}", file=sys.stderr)
            return 1
        except Busy as exc:
            print(f"Bỏ qua: {exc}")
            return 0
    except (OSError, ValueError, KeyError, ImportError, Blocked, LowDisk, Transient) as exc:
        print(f"Lỗi: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
