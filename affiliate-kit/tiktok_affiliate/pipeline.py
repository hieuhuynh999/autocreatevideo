"""Điều phối các bước trong một ngày. Mỗi lần chỉ một tiến trình chạy."""

from __future__ import annotations

import logging
import os
from contextlib import contextmanager
from datetime import datetime, time, timedelta
from pathlib import Path

from . import analytics, live_plan, qc, render, script, tts
from .catalog import load_catalog
from .config import Blocked, LowDisk, Transient, digest, read_json, sha256_file, write_json, write_text
from .publish import STATUS, ExportPublisher, recheck_offer, write_report
from .rights import Manifest, safe_path, usable_clips
from .select_products import freshness_problems, latest_records, rank
from .storage import Store

log = logging.getLogger("tiktok_affiliate")
PRODUCTION = ("sync-products", "sync-videos", "select", "script", "render", "qc")


class Busy(Exception):
    pass


@contextmanager
def single_instance(path: Path):
    """Khóa của hệ điều hành, tự nhả khi tiến trình chết."""
    path.parent.mkdir(parents=True, exist_ok=True)
    handle = open(path, "a+b")
    try:
        try:
            if os.name == "nt":
                import msvcrt

                handle.seek(0)
                msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl

                fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            raise Busy("một tiến trình khác đang chạy") from None
        yield
    finally:
        handle.close()


def step_key(item: dict) -> str:
    return f"post-{item['slot']}" if item["task"] == "post" else item["task"]


class Pipeline:
    def __init__(self, settings, now: datetime):
        self.s = settings
        self.now = now.astimezone(settings.tz)
        self.day = self.now.date().isoformat()
        self.inputs = settings.path("inputs")
        self.out = settings.path("output") / self.day
        self.store = Store(settings.path("database"), settings.channel)
        self.max_attempts = 1 + settings["limits"]["max_retries"]

    def close(self):
        self.store.close()

    # ---- helpers
    def at(self, clock: str) -> datetime:
        return datetime.combine(self.now.date(), time.fromisoformat(clock), self.s.tz)

    def manifest(self) -> Manifest:
        return Manifest.load(self.inputs / "manifest.json", self.inputs, self.s.demo)

    def work(self, job) -> Path:
        return self.s.path("database").parent / "work" / job["local_day"] / f"slot-{job['slot']}" / "video.mp4"

    def fresh(self) -> list[dict]:
        kept, _ = latest_records(load_catalog(self.inputs / "catalog.json"))
        self.store.replace_products(kept)
        return kept

    def verify(self, job) -> tuple[dict, list[Path], Path | None]:
        """Kiểm tra lại giá, tồn, dữ kiện và quyền ngay lúc dùng."""
        plan = job["plan"]
        current = {r["product_id"]: r for r in self.fresh()}.get(job["product_id"])
        recheck_offer(plan["product"], current, self.s, self.now)
        facts = current.get("facts")
        if not isinstance(facts, dict) or facts.get("verified") is not True:
            raise Blocked("thông tin sản phẩm không còn được xác minh")
        manifest = self.manifest()
        sources = []
        for scene in plan["scenes"]:
            entry = manifest.check(scene["path"], current["sku"], self.now, scene["color"])
            if entry["sha256"] != scene["sha256"]:
                raise Blocked("clip đã bị thay sau khi lập kế hoạch")
            sources.append(safe_path(self.inputs, scene["path"]))
        script.verify_plan(plan, current)
        voice = None
        if plan.get("voice"):
            entry = manifest.check(plan["voice"]["path"], current["sku"], self.now, kind="voice")
            if entry["sha256"] != plan["voice"]["sha256"]:
                raise Blocked("file giọng đọc đã bị thay")
            voice = safe_path(self.inputs, entry["path"])
        return current, sources, voice

    # ---- steps
    def revenue(self):
        path = self.inputs / "metrics.csv"
        if not path.exists():
            return "SKIPPED", {"summary": "Chưa có metrics.csv"}
        rows = analytics.read_csv(path)
        self.store.save_metrics(rows)
        if not self.store.products():
            try:
                self.fresh()
            except Blocked:
                pass
        summary = self._money()
        write_json(self.out / "revenue.json", summary)
        return "DONE", {"summary": f"Nhập {len(rows)} dòng số liệu"}

    def _money(self):
        skus = {j["product_id"]: j["plan"]["product"]["sku"] for j in self.store.jobs()}
        skus.update({r["product_id"]: r.get("sku") for r in self.store.products()})
        return analytics.summarize(self.store.metrics(), skus, self.s["analytics"]["min_views_for_advice"])

    def sync_products(self):
        try:
            raw = load_catalog(self.inputs / "catalog.json")
        except Blocked as exc:
            return "SKIPPED", {"summary": str(exc), "retry": True}
        kept, rejected = latest_records(raw)
        self.store.replace_products(kept)
        fresh = [r for r in kept if not freshness_problems(r, self.s, self.now)]
        if not fresh:
            return "SKIPPED", {"summary": "Không có dữ liệu sản phẩm mới", "retry": True, "rejected": rejected}
        return "DONE", {"summary": f"{len(fresh)}/{len(kept)} sản phẩm có dữ liệu mới", "rejected": rejected}

    def sync_videos(self):
        manifest = self.manifest()
        if manifest.error:
            return "SKIPPED", {"summary": manifest.error, "retry": True}
        ok, problems = 0, []
        for record in self.store.products():
            clips, bad = usable_clips(record, manifest, self.now)
            problems += bad
            for clip in clips:
                if self._duration(clip) is None:
                    problems.append(f"{clip['path']}: không đọc được video")
                else:
                    ok += 1
        return "DONE", {"summary": f"{ok} clip hợp lệ, {len(problems)} clip bị chặn", "problems": problems}

    def _duration(self, clip):
        known = self.store.asset_duration(clip["sha256"])
        if known:
            return known
        info = render.probe(safe_path(self.inputs, clip["path"]))
        if not info["duration"] or not info["size"]:
            return None
        self.store.save_asset(clip, info["duration"])
        return info["duration"]

    def select(self):
        grace = timedelta(minutes=self.s["limits"]["post_grace_minutes"])
        taken = {j["slot"] for j in self.store.jobs(self.day)}
        free = [i["slot"] for i in self.s.slots if i["slot"] not in taken and self.now <= self.at(i["time"]) + grace]
        if self.s["live"]["host_available"] is not True:
            free.reverse()  # không có người trực LIVE thì lấp khung tối trước
        if not free:
            return "SKIPPED", {"summary": "Không còn slot trống trong ngày"}
        try:
            raw = load_catalog(self.inputs / "catalog.json")
        except Blocked as exc:
            return "SKIPPED", {"summary": str(exc), "retry": True}
        render.font_path("bold", self.s["video"]["font"])
        chosen, rejected = rank(raw, self.s, self.now)
        manifest = self.manifest()
        used = self.store.used()
        today = {j["product_id"] for j in self.store.jobs(self.day)}
        made = 0
        for item in chosen:
            if made == len(free):
                break
            record = item["record"]
            if record["product_id"] in today:
                continue
            clips, problems = usable_clips(record, manifest, self.now)
            try:
                if len(clips) < self.s["video"]["min_clips"]:
                    raise Blocked("; ".join(problems) or "không đủ clip")
                clips = [{**c, "duration": d} for c in clips if (d := self._duration(c))]
                plan = script.make_plan(record, clips, self.s, used, lambda t: render.fits(t, self.s["video"]["font"]))
                plan["score"] = item["score"]
                voice = self._voice(record, plan, manifest)
                if voice:
                    plan["voice"] = voice
            except Blocked as exc:
                rejected.append({"product_id": record["product_id"], "score": None, "reasons": [str(exc)]})
                continue
            if self.store.add_job(self.day, free[made], record["product_id"], digest(plan), plan):
                made += 1
                used = self.store.used()
        return ("DONE" if made else "SKIPPED"), {
            "summary": f"Chọn {made}/{len(free)} slot, loại {len(rejected)} sản phẩm", "rejected": rejected}

    def _voice(self, record, plan, manifest):
        voices = record.get("voices")
        relative = voices.get(plan["angle"]) if isinstance(voices, dict) else None
        if not relative:
            return None
        entry = manifest.check(relative, record["sku"], self.now, kind="voice")
        if entry.get("angle") != plan["angle"]:
            raise Blocked("giọng đọc không khớp góc nội dung trong manifest")
        return {"path": relative, "sha256": entry["sha256"]}

    def script(self):
        done = 0
        for job in self.store.jobs(self.day):
            if job["state"] != "PLANNED":
                continue
            try:
                self.verify(job)
            except Blocked as exc:
                self.store.move(job["id"], "PLANNED", "BLOCKED", str(exc))
                continue
            write_json(self.work(job).with_name("script.json"), job["plan"])
            done += self.store.move(job["id"], "PLANNED", "SCRIPTED")
        return ("DONE" if done else "SKIPPED"), {"summary": f"{done} kịch bản sẵn sàng"}

    def recover(self):
        for job in self.store.expired(self.now):
            path = self.work(job)
            try:
                meta = read_json(path.with_suffix(".json"))
                intact = meta.get("clip_set") == job["clip_set"] and sha256_file(path) == meta.get("sha256")
            except (OSError, ValueError, AttributeError):
                intact = False
            if intact:
                self.store.save_output(job["id"], str(path), meta["sha256"], {"render": meta})
                if meta.get("timed_plan"):
                    self.store.set_plan(job["id"], meta["timed_plan"])
                self.store.finish(job["id"], job["lease_id"], "RENDERED")
            else:
                state = "SCRIPTED" if job["attempts"] < self.max_attempts else "FAILED"
                self.store.finish(job["id"], job["lease_id"], state, "lần render trước bị gián đoạn")

    def render(self):
        self.recover()
        done = 0
        for job in self.store.jobs(self.day):
            while self.store.job(job["id"])["state"] == "SCRIPTED":
                try:
                    render.check_disk(self.work(job).parent, self.s)
                except LowDisk as exc:
                    return "ERROR", {"summary": str(exc)}
                token = self.store.claim(job["id"], self.now, self.s["limits"]["lease_minutes"], self.max_attempts)
                if not token:
                    self.store.move(job["id"], "SCRIPTED", "FAILED", "hết số lần thử")
                    break
                path = self.work(job)
                try:
                    current, sources, voice = self.verify(job)
                    plan = job["plan"]
                    if voice is None and tts.config(self.s)["enabled"] is True:
                        lengths = [self.store.asset_duration(sc["sha256"]) for sc in plan["scenes"]]
                        voice = path.with_name("voice.wav")
                        plan = tts.narrate(plan, script.speech_lines(plan, current), lengths, voice, self.s)
                    meta = render.render(plan, sources, path, self.s, voice)
                except tts.TTSUnavailable as exc:
                    self.store.finish(job["id"], token, "SCRIPTED", str(exc), refund=True)
                    return "ERROR", {"summary": str(exc)}
                except Blocked as exc:
                    self.store.finish(job["id"], token, "BLOCKED", str(exc))
                except LowDisk as exc:
                    self.store.finish(job["id"], token, "SCRIPTED", str(exc), refund=True)
                    return "ERROR", {"summary": str(exc)}
                except Transient as exc:
                    log.warning("job %s lỗi tạm thời: %s", job["id"], exc)
                    again = self.store.job(job["id"])["attempts"] < self.max_attempts
                    self.store.finish(job["id"], token, "SCRIPTED" if again else "FAILED", str(exc))
                else:
                    self.store.save_output(job["id"], str(path), meta["sha256"], {"render": meta})
                    if "tts" in plan:
                        self.store.set_plan(job["id"], plan)
                    done += self.store.finish(job["id"], token, "RENDERED")
        waiting = [j for j in self.store.jobs(self.day) if j["state"] in ("SCRIPTED", "RENDERING")]
        if waiting:
            return "ERROR", {"summary": f"Còn {len(waiting)} job đang chờ lease hết hạn"}
        return ("DONE" if done else "SKIPPED"), {"summary": f"Render {done} video"}

    def qc(self):
        passed = failed = 0
        for job in self.store.jobs(self.day):
            if job["state"] != "RENDERED":
                continue
            output = self.store.output(job["id"])
            result = qc.check(Path(output["path"]), job["plan"], output["data"]["render"], self.s, lambda: self.verify(job))
            self.store.save_output(job["id"], output["path"], output["sha256"], {**output["data"], "qc": result})
            if result["passed"]:
                passed += self.store.move(job["id"], "RENDERED", "QC_PASSED")
            else:
                failed += self.store.move(job["id"], "RENDERED", "BLOCKED", "; ".join(result["problems"]))
        return ("DONE" if passed else "SKIPPED"), {"summary": f"{passed} video đạt, {failed} video không đạt"}

    def post(self, item):
        if item["slot"] not in {i["slot"] for i in self.s.slots}:
            return "SKIPPED", {"summary": "Slot tắt theo max_videos_per_day"}
        job = next((j for j in self.store.jobs(self.day) if j["slot"] == item["slot"]), None)
        if job is None:
            return "SKIPPED", {"summary": "Không có video cho slot này"}
        if job["state"] == STATUS:
            return "DONE", {"summary": f"slot-{job['slot']} đã xuất trước đó"}
        if job["state"] != "QC_PASSED":
            return "SKIPPED", {"summary": f"Job ở trạng thái {job['state']}"}
        if self.now > self.at(item["time"]) + timedelta(minutes=self.s["limits"]["post_grace_minutes"]):
            self.store.move(job["id"], "QC_PASSED", "SKIPPED", "quá giờ của khung đăng")
            return "SKIPPED", {"summary": "Quá giờ của khung đăng"}
        output = self.store.output(job["id"])
        try:
            current, _, _ = self.verify(job)
            folder = ExportPublisher(self.s).publish(
                job, Path(output["path"]), output["sha256"], output["data"]["qc"], current, item["time"])
        except Blocked as exc:
            self.store.move(job["id"], "QC_PASSED", "BLOCKED", str(exc))
            return "SKIPPED", {"summary": f"Bị chặn: {exc}"}
        self.store.move(job["id"], "QC_PASSED", STATUS)
        return "DONE", {"summary": f"{STATUS}: {folder.name}"}

    def live_plan(self):
        try:
            records = self.fresh()
        except Blocked:
            records = []
        plan = live_plan.build(records, self.s, self.now)
        write_json(self.out / "live-plan.json", plan)
        write_text(self.out / "live-plan.txt", live_plan.to_text(plan))
        if plan["status"] == "SKIPPED":
            return "SKIPPED", {"summary": plan["reason"]}
        return "DONE", {"summary": f"{len(plan['items'])} SKU cho người dẫn LIVE"}

    def report(self):
        try:
            self.revenue()
            note = []
        except Blocked as exc:
            note = [f"Không nhập được số liệu mới: {exc}"]
        result = {"summary": "Đã ghi report.html"}
        self.store.event(self.day, self.now, "report", "DONE", result)
        self.write_report(note)
        return "DONE", {**result, "logged": True}

    def latest(self) -> dict:
        return {e["step"]: e for e in self.store.events(self.day)}

    def write_report(self, notes=()):
        events = self.latest()
        times = {i["slot"]: i["time"] for i in self.s.schedule if i["task"] == "post"}
        steps = []
        for item in self.s.schedule:
            e = events.get(step_key(item))
            steps.append({"time": item["time"], "label": item.get("label", item["task"]),
                          "status": e["status"] if e else "CHƯA CHẠY", "summary": e["detail"]["summary"] if e else ""})
        jobs = []
        for j in self.store.jobs(self.day):
            output = self.store.output(j["id"])
            jobs.append({"slot": j["slot"], "time": times.get(j["slot"], ""), "product": j["plan"]["product"]["name"],
                         "angle": j["plan"]["title"], "state": j["state"], "reason": j["reason"],
                         "render_seconds": output["data"]["render"]["render_seconds"] if output else None})
        money = self._money()
        rejected = next((e["detail"]["rejected"] for e in reversed(self.store.events(self.day))
                         if e["step"] == "select" and "rejected" in e["detail"]), [])
        advice = [*notes, *money["advice"]]
        if any("tts" in j["plan"] for j in self.store.jobs(self.day)):
            advice.insert(0, tts.DISCLOSURE)
        empty = len(self.s.slots) - len(jobs)
        if empty > 0:
            advice.append(f"Còn {empty} slot trống. Cần thêm sản phẩm hoặc clip mới có quyền.")
        advice += [f"Slot {j['slot']} {j['state']}: {j['reason']}" for j in jobs if j["reason"]]
        data = {"date": self.day, "channel": self.s.channel, "demo": self.s.demo, "steps": steps, "jobs": jobs,
                "rejected": rejected, "revenue": money, "advice": advice, "disclaimer": qc.DISCLAIMER,
                "live": events.get("live-plan", {}).get("detail", {}).get("summary", "Chưa chạy")}
        write_json(self.out / "report.json", data)
        write_report(self.out / "report.html", data)

    # ---- driver
    def run_step(self, item) -> tuple[str, dict]:
        try:
            if item["task"] == "post":
                status, detail = self.post(item)
            else:
                status, detail = getattr(self, item["task"].replace("-", "_"))()
        except (Blocked, Transient, OSError) as exc:
            status, detail = "ERROR", {"summary": str(exc)}
        key = step_key(item)
        if not detail.pop("logged", False):
            last = self.latest().get(key)
            if not last or (last["status"], last["detail"]) != (status, detail):
                self.store.event(self.day, self.now, key, status, detail)
        log.info("%s %s %s %s", self.day, key, status, detail["summary"])
        return status, detail

    def _pending(self, task: str) -> bool:
        wanted = {"script": ("PLANNED",), "render": ("SCRIPTED", "RENDERING"), "qc": ("RENDERED",)}.get(task)
        return bool(wanted) and any(j["state"] in wanted for j in self.store.jobs(self.day))

    def run_due(self, echo=print) -> bool:
        """Chạy các bước đã tới giờ trong hôm nay. Không chạy bù ngày trước."""
        ok, halted = True, False
        for item in self.s.schedule:
            if self.at(item["time"]) > self.now:
                break
            task = item["task"]
            if halted and (task in PRODUCTION or task == "post"):
                continue
            last = self.latest().get(step_key(item))
            if last and last["status"] != "ERROR" and not last["detail"].get("retry") and not self._pending(task):
                continue
            status, detail = self.run_step(item)
            echo(f"{item['time']} {item.get('label', task)}: {status} - {detail['summary']}")
            ok = ok and status != "ERROR"
            if task in PRODUCTION and (status == "ERROR" or detail.get("retry")):
                halted = True
        return ok

    def run_manual(self, tasks, echo=print) -> bool:
        ok = True
        for task in tasks:
            item = next((i for i in self.s.schedule if i["task"] == task), {"task": task, "time": "--:--"})
            status, detail = self.run_step(item)
            echo(f"{item.get('label', task)}: {status} - {detail['summary']}")
            ok = ok and status != "ERROR"
            if status == "ERROR" or detail.get("retry"):
                break
        return ok
