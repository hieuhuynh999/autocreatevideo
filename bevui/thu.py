"""Đọc và gửi mail báo cáo. Mật khẩu chỉ lấy từ .env, không in ra."""

from __future__ import annotations

import os
import smtplib
import ssl
import time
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


def send_mail(body: str, subject: str) -> str:
    password = secret("MAIL_APP_PASSWORD").replace(" ", "")
    sender = secret("MAIL_FROM") or kenh.MAIL_TO
    if not password:
        return "Chưa gửi mail: file .env chưa có MAIL_APP_PASSWORD."
    message = EmailMessage()
    message["Subject"] = subject
    message["From"] = sender
    message["To"] = kenh.MAIL_TO
    message.set_content(body)
    context = ssl.create_default_context()
    last = None
    for attempt in range(4):
        try:
            if attempt % 2 == 0:
                smtp = smtplib.SMTP_SSL("smtp.gmail.com", 465, context=context, timeout=60)
            else:
                smtp = smtplib.SMTP("smtp.gmail.com", 587, timeout=60)
                smtp.starttls(context=context)
            with smtp:
                smtp.login(sender, password)
                smtp.send_message(message)
            return f"Đã gửi mail tới {kenh.MAIL_TO}"
        except (smtplib.SMTPException, OSError) as exc:
            last = exc
            time.sleep(8 * (attempt + 1))
    raise last
