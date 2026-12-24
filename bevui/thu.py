"""Đọc và gửi mail báo cáo. Mật khẩu chỉ lấy từ .env, không in ra."""

from __future__ import annotations

import ipaddress
import json
import os
import smtplib
import socket
import ssl
import time
import urllib.request
from email.message import EmailMessage
from pathlib import Path

import kenh

ROOT = Path(__file__).resolve().parents[1]


def secret(name: str) -> str:
    value = os.environ.get(name, "").strip()
    if value:
        return value
    path = ROOT / ".env"
    if not path.exists():
        return ""
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith(name + "="):
            return line.split("=", 1)[1].strip().strip('"').strip("'")
    return ""


def _smtp_ip() -> str:
    """Máy này có lúc phân giải smtp.gmail.com thành địa chỉ giả 198.18.x.x."""
    host = "smtp.gmail.com"
    try:
        found = socket.getaddrinfo(host, 465, socket.AF_INET)[0][4][0]
        if not ipaddress.ip_address(found) in ipaddress.ip_network("198.18.0.0/15"):
            return found
    except OSError:
        pass
    request = urllib.request.Request(
        "https://dns.google/resolve?name=smtp.gmail.com&type=A",
        headers={"Accept": "application/dns-json"},
    )
    with urllib.request.urlopen(request, timeout=20) as response:
        payload = json.loads(response.read().decode())
    for answer in payload.get("Answer") or []:
        if answer.get("type") == 1 and answer.get("data"):
            return answer["data"]
    raise OSError("Không phân giải được smtp.gmail.com")


class _SMTPSSL(smtplib.SMTP_SSL):
    def __init__(self, ip: str, context: ssl.SSLContext):
        self._ip = ip
        super().__init__("smtp.gmail.com", 465, context=context, timeout=60)

    def _get_socket(self, host, port, timeout):
        raw = socket.create_connection((self._ip, port), timeout)
        return self.context.wrap_socket(raw, server_hostname="smtp.gmail.com")


class _SMTP(smtplib.SMTP):
    def __init__(self, ip: str):
        self._ip = ip
        super().__init__("smtp.gmail.com", 587, timeout=60)

    def _get_socket(self, host, port, timeout):
        return socket.create_connection((self._ip, port), timeout)


def send_mail(body: str, subject: str) -> str:
    password = secret("MAIL_APP_PASSWORD").replace(" ", "")
    sender = secret("MAIL_FROM") or kenh.MAIL_TO
    if not password:
        raise RuntimeError("Chưa gửi mail: file .env chưa có MAIL_APP_PASSWORD.")
    message = EmailMessage()
    message["Subject"] = subject
    message["From"] = sender
    message["To"] = kenh.MAIL_TO
    message.set_content(body)
    context = ssl.create_default_context()
    last = None
    ip = _smtp_ip()
    for attempt in range(4):
        try:
            if attempt % 2 == 0:
                smtp = _SMTPSSL(ip, context)
            else:
                smtp = _SMTP(ip)
                smtp.starttls(context=context)
            with smtp:
                smtp.login(sender, password)
                smtp.send_message(message)
            return f"Đã gửi mail tới {kenh.MAIL_TO}"
        except (smtplib.SMTPException, OSError) as exc:
            last = exc
            time.sleep(8 * (attempt + 1))
    raise last
