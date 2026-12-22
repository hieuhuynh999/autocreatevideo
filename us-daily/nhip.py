"""Nhịp máy nhà: ghi 5 phút trước giờ làm. Cloud kiểm tra ngay sau đó.

Không in token. File trạng thái nằm trên nhánh trang-thai, không chứa secret.
Máy nhà ghi nhịp lúc 17:55, 19:55, Chủ nhật 20:55, và khi job bắt đầu.
Cloud kiểm tra lúc 17:58, 19:58, Chủ nhật 20:58. Không thấy máy nhà thì chạy luôn.

    python us-daily/nhip.py ghi
    python us-daily/nhip.py xem
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPO = "hieuhuynh999/autocreatevideo"
BRANCH = "trang-thai"
FILE = "nhip-nha.json"
CLAIM_FILE = "ca-lam.json"
ONLINE_FOR = timedelta(minutes=12)
SLOTS = {"dang", "kenh", "tuan"}
VN = timezone(timedelta(hours=7))
GH = Path(r"C:\Users\henry.hieu\AppData\Local\gh-cli\bin\gh.exe")


def _token() -> str:
    for name in ("GH_TOKEN", "GITHUB_TOKEN"):
        value = os.environ.get(name, "").strip()
        if value:
            return value
    env_path = ROOT / ".env"
    if env_path.exists():
        for line in env_path.read_text(encoding="utf-8").splitlines():
            if line.startswith("GH_TOKEN="):
                value = line.split("=", 1)[1].strip().strip('"').strip("'")
                if value:
                    return value
    if GH.exists():
        proc = subprocess.run([str(GH), "auth", "token"], capture_output=True, text=True)
        if proc.returncode == 0:
            return proc.stdout.strip()
    return ""


def _request(method: str, url: str, payload: dict | None = None) -> tuple[int, dict]:
    data = None if payload is None else json.dumps(payload).encode()
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "american-data-daily",
    }
    token = _token()
    if token:
        headers["Authorization"] = f"Bearer {token}"
    if data is not None:
        headers["Content-Type"] = "application/json"
    request = urllib.request.Request(url, data=data, method=method, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            raw = response.read().decode()
            return response.status, json.loads(raw) if raw else {}
    except urllib.error.HTTPError as exc:
        raw = exc.read().decode() if exc.fp else ""
        try:
            body = json.loads(raw) if raw else {}
        except json.JSONDecodeError:
            body = {}
        return exc.code, body


def _ensure_branch() -> None:
    code, _ = _request("GET", f"https://api.github.com/repos/{REPO}/git/ref/heads/{BRANCH}")
    if code == 200:
        return
    code, head = _request("GET", f"https://api.github.com/repos/{REPO}/git/ref/heads/us-daily")
    if code != 200:
        code, head = _request("GET", f"https://api.github.com/repos/{REPO}/git/ref/heads/main")
    sha = ((head.get("object") or {}).get("sha")) if code == 200 else ""
    if not sha:
        raise RuntimeError("Không tạo được nhánh trạng thái.")
    code, _ = _request(
        "POST",
        f"https://api.github.com/repos/{REPO}/git/refs",
        {"ref": f"refs/heads/{BRANCH}", "sha": sha},
    )
    if code not in {200, 201}:
        raise RuntimeError("GitHub từ chối tạo nhánh trạng thái.")


def _read_file(name: str) -> tuple[dict, str]:
    code, payload = _request(
        "GET",
        f"https://api.github.com/repos/{REPO}/contents/{name}?ref={BRANCH}",
    )
    if code != 200:
        return {}, ""
    import base64

    raw = base64.b64decode(payload.get("content") or "").decode()
    data = json.loads(raw) if raw else {}
    return data if isinstance(data, dict) else {}, str(payload.get("sha") or "")


def _write_file(name: str, body: dict, message: str, sha: str = "") -> None:
    import base64

    _ensure_branch()
    payload = {
        "message": message,
        "content": base64.b64encode((json.dumps(body, ensure_ascii=False) + "\n").encode()).decode(),
        "branch": BRANCH,
    }
    if sha:
        payload["sha"] = sha
    put_code, _ = _request(
        "PUT",
        f"https://api.github.com/repos/{REPO}/contents/{name}",
        payload,
    )
    if put_code not in {200, 201}:
        raise RuntimeError(f"Không ghi được {name} ({put_code}, token={'có' if _token() else 'không'}).")


def read() -> dict:
    data, _ = _read_file(FILE)
    return data


def online(now: datetime | None = None) -> bool:
    data = read()
    stamp = data.get("at") or ""
    if not stamp:
        return False
    when = datetime.fromisoformat(stamp)
    if when.tzinfo is None:
        when = when.replace(tzinfo=VN)
    current = now or datetime.now(timezone.utc)
    return current - when.astimezone(timezone.utc) <= ONLINE_FOR


def write() -> dict:
    body = {
        "host": "nha",
        "at": datetime.now(VN).isoformat(timespec="seconds"),
        "online": True,
    }
    _, sha = _read_file(FILE)
    _write_file(FILE, body, "Cap nhat nhip may nha", sha)
    local = ROOT / "output" / "us-daily" / "nhip-nha.json"
    local.parent.mkdir(parents=True, exist_ok=True)
    local.write_text(json.dumps(body, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return body


def _today() -> str:
    return datetime.now(VN).strftime("%Y-%m-%d")


def read_claim() -> dict:
    data, _ = _read_file(CLAIM_FILE)
    if data.get("day") != _today():
        return {"day": _today()}
    return data


def claimed_by(slot: str) -> str:
    if slot not in SLOTS:
        raise ValueError(f"Ca không hợp lệ: {slot}")
    host = ((read_claim().get(slot) or {}).get("host") or "").strip()
    return host


def claim(slot: str, host: str) -> bool:
    """Giữ ca trong ngày. True nếu host này được chạy."""
    if slot not in SLOTS:
        raise ValueError(f"Ca không hợp lệ: {slot}")
    if host not in {"nha", "cloud"}:
        raise ValueError(f"Máy không hợp lệ: {host}")
    for _ in range(3):
        data, sha = _read_file(CLAIM_FILE)
        today = _today()
        if data.get("day") != today:
            data = {"day": today}
        current = ((data.get(slot) or {}).get("host") or "").strip()
        if current and current != host:
            return False
        if current == host:
            return True
        data[slot] = {"host": host, "at": datetime.now(VN).isoformat(timespec="seconds")}
        try:
            _write_file(CLAIM_FILE, data, f"Giu ca {slot} cho {host}", sha)
            return True
        except RuntimeError:
            continue
    owner = claimed_by(slot)
    if owner == host:
        return True
    if owner:
        return False
    raise RuntimeError(f"Không giữ được ca {slot}.")


def start(slot: str, host: str) -> bool:
    """Giữ ca và đánh dấu đã bắt đầu. False nếu máy khác giữ hoặc ca đã chạy hôm nay.

    Lượt cron dự phòng dựa vào dấu này để không đăng trùng video.
    """
    if slot not in SLOTS:
        raise ValueError(f"Ca không hợp lệ: {slot}")
    if host not in {"nha", "cloud"}:
        raise ValueError(f"Máy không hợp lệ: {host}")
    for _ in range(3):
        data, sha = _read_file(CLAIM_FILE)
        today = _today()
        if data.get("day") != today:
            data = {"day": today}
        entry = dict(data.get(slot) or {})
        current = (entry.get("host") or "").strip()
        if current and current != host:
            return False
        if entry.get("started"):
            return False
        now = datetime.now(VN).isoformat(timespec="seconds")
        data[slot] = {"host": host, "at": entry.get("at") or now, "started": now}
        try:
            _write_file(CLAIM_FILE, data, f"Bat dau ca {slot} tren {host}", sha)
            return True
        except RuntimeError:
            continue
    raise RuntimeError(f"Không đánh dấu được ca {slot}.")


def started(slot: str) -> bool:
    """True nếu ca hôm nay đã bắt đầu, hoặc máy nhà đang giữ ca."""
    if slot not in SLOTS:
        raise ValueError(f"Ca không hợp lệ: {slot}")
    entry = read_claim().get(slot) or {}
    return bool(entry.get("started")) or (entry.get("host") or "").strip() == "nha"


def _log(line: str) -> None:
    path = ROOT / "output" / "us-daily" / "nhip-task.log"
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(line + "\n")


def main() -> int:
    cmd = sys.argv[1] if len(sys.argv) > 1 else "xem"
    if cmd == "ghi":
        body = write()
        line = f"Wrote home heartbeat at {body['at']}."
        _log(line)
        print(line)
        return 0
    data = read()
    is_online = online()
    print("Home PC online." if is_online else "Home PC offline.")
    if data.get("at"):
        print(f"Last heartbeat: {data['at']}")
    return 0 if data else 1


if __name__ == "__main__":
    raise SystemExit(main())
