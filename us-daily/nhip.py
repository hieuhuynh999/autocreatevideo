"""Nhịp máy nhà: ghi khi máy online, cloud đọc để biết có nên chạy thay.

Không in token. File trạng thái nằm trên nhánh trang-thai, không chứa secret.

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
ONLINE_FOR = timedelta(minutes=12)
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


def read() -> dict:
    code, payload = _request(
        "GET",
        f"https://api.github.com/repos/{REPO}/contents/{FILE}?ref={BRANCH}",
    )
    if code != 200:
        return {}
    import base64

    raw = base64.b64decode(payload.get("content") or "").decode()
    return json.loads(raw) if raw else {}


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
    _ensure_branch()
    body = {
        "host": "nha",
        "at": datetime.now(VN).isoformat(timespec="seconds"),
        "online": True,
    }
    code, current = _request(
        "GET",
        f"https://api.github.com/repos/{REPO}/contents/{FILE}?ref={BRANCH}",
    )
    import base64

    payload = {
        "message": "Cap nhat nhip may nha",
        "content": base64.b64encode((json.dumps(body, ensure_ascii=False) + "\n").encode()).decode(),
        "branch": BRANCH,
    }
    if code == 200 and current.get("sha"):
        payload["sha"] = current["sha"]
    put_code, _ = _request(
        "PUT",
        f"https://api.github.com/repos/{REPO}/contents/{FILE}",
        payload,
    )
    if put_code not in {200, 201}:
        raise RuntimeError(f"Không ghi được nhịp máy nhà ({put_code}, token={'có' if _token() else 'không'}).")
    local = ROOT / "output" / "us-daily" / "nhip-nha.json"
    local.parent.mkdir(parents=True, exist_ok=True)
    local.write_text(json.dumps(body, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return body


def main() -> int:
    cmd = sys.argv[1] if len(sys.argv) > 1 else "xem"
    if cmd == "ghi":
        body = write()
        print(f"Wrote home heartbeat at {body['at']}.")
        return 0
    data = read()
    is_online = online()
    print("Home PC online." if is_online else "Home PC offline.")
    if data.get("at"):
        print(f"Last heartbeat: {data['at']}")
    return 0 if data else 1


if __name__ == "__main__":
    raise SystemExit(main())
