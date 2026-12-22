"""Chạy lịch kênh trên máy chủ cloud. Cloud là máy chính.

    python us-daily/chay_cloud.py dang
    python us-daily/chay_cloud.py kenh
    python us-daily/chay_cloud.py tuan
    python us-daily/chay_cloud.py cong
    python us-daily/chay_cloud.py thu

Lượt cron chỉ chạy khi ca hôm nay chưa bắt đầu. Thêm --tay khi bấm chạy tay để chạy lại.
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import nhip

ROOT = Path(__file__).resolve().parents[1]
PYTHON = sys.executable
SLOTS = {"dang": "dang", "kenh": "kenh", "tuan": "tuan"}


def _run(script: str, extra: list[str]) -> int:
    env = dict(os.environ, PYTHONUTF8="1", US_DAILY_HOST="cloud")
    proc = subprocess.run(
        [PYTHON, "-u", str(ROOT / "us-daily" / script), *extra],
        cwd=ROOT,
        env=env,
    )
    return proc.returncode


def _dry_run() -> int:
    sys.path.insert(0, str(ROOT / "us-daily"))
    import youtube_api

    if not youtube_api.ready():
        print("YouTube API chưa sẵn sàng trên cloud.")
        return 1
    try:
        youtube_api.access_token()
        print("YouTube token OK.")
    except Exception as exc:
        print(f"YouTube token lỗi ({exc.__class__.__name__}).")
        return 1
    try:
        nhip.read()
        print("Đọc nhánh trạng thái OK.")
    except Exception as exc:
        print(f"Đọc nhánh trạng thái lỗi ({exc.__class__.__name__}).")
        return 1
    print("Cloud dựng video thử, không đăng.")
    return _run("job.py", ["--now"])


def main() -> int:
    mode = sys.argv[1] if len(sys.argv) > 1 else "dang"
    force = "--force" in sys.argv[2:]
    manual = "--tay" in sys.argv[2:]
    if mode == "cong":
        print("Cloud là máy chính. Cloud sẽ chạy lịch kênh.")
        try:
            nhip.read()
            print("Đọc nhánh trạng thái OK.")
            if not nhip.claim("dang", "cloud"):
                print("Ca đăng hôm nay đã có máy khác nhận.")
                return 1
            print("Giữ ca cloud OK.")
        except Exception as exc:
            print(f"Kiểm tra trạng thái lỗi ({exc.__class__.__name__}).")
            return 1
        return 0
    if mode == "thu":
        return _dry_run()
    if mode == "chot":
        try:
            if nhip.started("dang"):
                print("Ca đăng hôm nay đã chạy. Không cần đăng bù.")
                return 0
            if not nhip.start("dang", "cloud"):
                print("Máy nhà đang giữ ca đăng. Cloud bỏ qua.")
                return 0
        except Exception as exc:
            print(f"Không kiểm tra được ca đăng ({exc.__class__.__name__}).")
            return 1
        print("Cả ngày chưa đăng được. Cloud đăng bù.")
        return _run("job.py", ["--now", "--dang"])
    slot = SLOTS.get(mode)
    if not slot:
        print("usage: python us-daily/chay_cloud.py dang|kenh|tuan|chot|cong")
        return 1
    owner = ""
    try:
        owner = nhip.claimed_by(slot)
    except Exception as exc:
        print(f"Không đọc được ca làm ({exc.__class__.__name__}).")
    if owner == "nha" and not force:
        print("Máy nhà đã nhận ca này. Cloud bỏ qua.")
        return 0
    try:
        if force:
            claimed = True
        elif manual:
            claimed = nhip.claim(slot, "cloud")
        else:
            claimed = nhip.start(slot, "cloud")
    except Exception as exc:
        print(f"Không giữ được ca làm ({exc.__class__.__name__}).")
        return 1
    if not claimed:
        print("Ca này đã có máy khác nhận hoặc đã chạy hôm nay. Cloud bỏ qua.")
        return 0
    print("Cloud chạy ca kênh.")
    if mode == "dang":
        return _run("job.py", ["--now", "--dang"])
    code = 0
    if not manual and not force:
        code = _catch_up_dang()
    if mode == "kenh":
        return code | _run("chay_kenh.py", ["--mail-ket-qua"])
    return code | _run("chay_tuan.py", ["--mail-ket-qua"])


def _catch_up_dang() -> int:
    """Ca kênh hoặc ca tuần chạy mà ca đăng hôm nay chưa chạy thì đăng bù trước."""
    try:
        if nhip.started("dang"):
            return 0
        if not nhip.start("dang", "cloud"):
            return 0
    except Exception as exc:
        print(f"Không kiểm tra được ca đăng ({exc.__class__.__name__}).")
        return 1
    print("Ca đăng hôm nay chưa chạy. Cloud đăng bù.")
    return _run("job.py", ["--now", "--dang"])


if __name__ == "__main__":
    raise SystemExit(main())
