"""Xuất gói chờ duyệt ra thư mục. Không có đường đăng lên TikTok."""

from __future__ import annotations

import os
import shutil
from html import escape
from pathlib import Path

from .config import Blocked, sha256_file, write_json, write_text
from .select_products import finite, freshness_problems

STATUS = "READY_FOR_REVIEW"


def recheck_offer(planned: dict, current: dict | None, settings, now) -> None:
    if current is None:
        raise Blocked("sản phẩm không còn trong feed")
    if current.get("sku") != planned["sku"]:
        raise Blocked("SKU trong feed đã đổi")
    stale = freshness_problems(current, settings, now)
    if stale:
        raise Blocked(stale[0])
    if not finite(current.get("stock")) or current["stock"] < settings["selection"]["min_stock"]:
        raise Blocked("tồn kho không còn đủ")
    price = current.get("price_vnd")
    if not finite(price) or abs(price - planned["price_vnd"]) / planned["price_vnd"] > settings["limits"]["max_price_change"]:
        raise Blocked("giá thay đổi quá mức cho phép")


def _copy(src: Path, dst: Path):
    part = dst.with_name(dst.name + ".part")
    shutil.copyfile(src, part)
    os.replace(part, dst)


class ExportPublisher:
    def __init__(self, settings):
        self.settings = settings

    def publish(self, job: dict, video: Path, sha: str, qc: dict, current: dict, slot_time: str) -> Path:
        if not qc.get("passed"):
            raise Blocked("video chưa qua QC")
        plan = job["plan"]
        folder = self.settings.path("output") / job["local_day"] / f"slot-{job['slot']}"
        folder.mkdir(parents=True, exist_ok=True)
        _copy(video, folder / "video.mp4")
        if sha256_file(folder / "video.mp4") != sha:
            (folder / "video.mp4").unlink()
            raise Blocked("file video khác bản đã qua QC")
        preview = video.with_name("preview.jpg")
        if preview.exists():
            _copy(preview, folder / "preview.jpg")
        prefix = "[DEMO - KHÔNG ĐĂNG] " if self.settings.demo else ""
        body = "\n".join(s["text"] for s in plan["scenes"])
        product = {k: current.get(k) for k in ("product_id", "sku", "name", "price_vnd", "stock", "commission_rate", "updated_at")}
        url = current.get("product_url")
        if isinstance(url, str) and url.startswith("https://") and " " not in url:
            product["product_url"] = url
        write_text(folder / "caption.txt",
                   f"{prefix}{plan['title']}: {current['name']}\n{body}\n"
                   "Video có gắn liên kết tiếp thị liên kết, mình có thể nhận hoa hồng.\n"
                   + ("Giọng đọc trong video do AI tạo.\n" if plan.get("tts") else "")
                   + (f"Sản phẩm: {product['product_url']}\n" if product.get("product_url") else "")
                   + "#thoitrangnam\n")
        if plan.get("tts"):
            write_text(folder / "luu-y-khi-dang.txt", plan["tts"]["disclosure"] + "\n")
        url = current.get("product_url")
        if isinstance(url, str) and url.startswith("https://") and " " not in url:
            product["product_url"] = url
        write_json(folder / "product.json", {
            "status": STATUS, "demo": self.settings.demo, "channel": self.settings.channel,
            "slot": job["slot"], "slot_time": slot_time, "angle": plan["angle"], **product,
            "scenes": plan["scenes"], "ai_voice": plan.get("tts"),
        })
        write_json(folder / "qc.json", qc)
        return folder


def _e(value) -> str:
    return escape("chưa có" if value is None else str(value), quote=True)


def _n(value) -> str:
    return "chưa có" if value is None else f"{value:,.0f}"


def _table(head, rows) -> str:
    th = "".join(f"<th>{_e(h)}</th>" for h in head)
    body = "".join("<tr>" + "".join(f"<td>{cell}</td>" for cell in row) + "</tr>" for row in rows)
    return f"<table><tr>{th}</tr>{body}</table>"


def write_report(path: Path, report: dict) -> None:
    jobs = []
    for j in report["jobs"]:
        link = f'<a href="slot-{int(j["slot"])}/video.mp4">Xem video</a>' if j["state"] == STATUS else ""
        jobs.append([_e(j["slot"]), _e(j["time"]), _e(j["product"]), _e(j["angle"]), _e(j["state"]),
                     _e(j["render_seconds"] if j["render_seconds"] is not None else "-"), _e(j["reason"]), link])
    money = report["revenue"]
    parts = [
        "<!doctype html><html lang='vi'><meta charset='utf-8'>",
        "<meta http-equiv='Content-Security-Policy' content=\"default-src 'none'; style-src 'unsafe-inline'\">",
        f"<title>Báo cáo {_e(report['date'])}</title>",
        "<style>body{font-family:Segoe UI,Arial,sans-serif;max-width:1100px;margin:24px auto;padding:0 16px;color:#1d2330}"
        "table{border-collapse:collapse;width:100%}td,th{border:1px solid #ccd;padding:6px 8px;text-align:left}"
        "th{background:#eef}.demo{background:#c62828;color:#fff;padding:8px 12px}</style>",
        "<p class='demo'>BẢN DEMO: dữ liệu và video giả lập, không đăng.</p>" if report["demo"] else "",
        f"<h1>Báo cáo {_e(report['channel'])} ngày {_e(report['date'])}</h1>",
        "<p>READY_FOR_REVIEW nghĩa là chờ bạn duyệt và tự đăng. Hệ thống không đăng lên TikTok.</p>",
        "<h2>Lịch trong ngày</h2>",
        _table(["Giờ", "Việc", "Trạng thái", "Chi tiết"],
               [[_e(s["time"]), _e(s["label"]), _e(s["status"]), _e(s["summary"])] for s in report["steps"]]),
        "<h2>Video</h2>",
        _table(["Slot", "Giờ", "Sản phẩm", "Góc nội dung", "Trạng thái", "Render (giây)", "Lý do", ""], jobs),
        f"<p>{_e(report['disclaimer'])}</p>",
        "<h2>Sản phẩm bị loại</h2>",
        _table(["Mã", "Lý do"], [[_e(r["product_id"]), _e("; ".join(r["reasons"]))] for r in report["rejected"]]),
        f"<h2>LIVE</h2><p>{_e(report['live'])}</p>",
        f"<h2>Doanh thu</h2><p>Tổng hoa hồng đã quyết toán (đ): {_n(money['total_settled_commission_vnd'])}</p>",
        _table(["SKU", "Lượt xem", "Lượt bấm", "Hoa hồng (đ)", "Hoa hồng / 1.000 lượt xem"],
               [[_e(i["sku"]), _n(i["views"]), _n(i["clicks"]), _n(i["settled_commission_vnd"]),
                 _n(i["commission_per_1000_views"])] for i in money["items"]]),
        "<h2>Gợi ý tối ưu</h2><ul>" + "".join(f"<li>{_e(a)}</li>" for a in report["advice"]) + "</ul>",
        f"<p>{_e(money['note'])}</p></html>",
    ]
    write_text(path, "\n".join(parts))
