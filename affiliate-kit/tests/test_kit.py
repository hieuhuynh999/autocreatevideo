import array
import copy
import json
import math
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
import wave
from datetime import datetime, timedelta
from pathlib import Path
from unittest import mock

from tiktok_affiliate import analytics, live_plan, qc, render, script, tts
from tiktok_affiliate.catalog import load_catalog
from tiktok_affiliate.config import KIT_ROOT, Blocked, Transient, load_settings, read_json, setup_logging, sha256_file, write_json
from tiktok_affiliate.demo import FIXTURES, demo_settings, make_clip, run_demo
from tiktok_affiliate.pipeline import Busy, Pipeline, single_instance
from tiktok_affiliate.publish import ExportPublisher
from tiktok_affiliate.rights import Manifest, safe_path, usable_clips
from tiktok_affiliate.select_products import evaluate, rank
from tiktok_affiliate.storage import Store

NOW = datetime.fromisoformat("2026-12-31T03:00:00+07:00")
quiet = lambda *_: None


def product(i=0):
    p = copy.deepcopy(read_json(FIXTURES / "demo_catalog.json")["products"][i])
    p["updated_at"] = "2026-12-31T00:30:00+07:00"
    return p


def clips_for(p, seconds=12.0):
    return [{"path": c["path"], "color": c["color"], "sha256": c["path"], "evidence": "e.txt", "duration": seconds}
            for c in p["clips"]]


def settings(home=None):
    s = load_settings(KIT_ROOT / "settings.toml", home)
    s["limits"]["min_free_disk_gb"] = 0
    return s


class Tmp(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="kit thử "))
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.s = settings(self.tmp)


class SelectionTest(Tmp):
    def test_schedule_matches_user(self):
        self.assertEqual([i["time"] for i in self.s.schedule],
                         "00:00 01:00 02:00 03:00 04:00 05:00 06:30 08:00 11:30 17:30 19:00 20:00 23:00".split())
        self.s["limits"]["max_videos_per_day"] = 1
        self.assertEqual([i["time"] for i in self.s.slots], ["20:00"])

    def test_rank_and_reject(self):
        chosen, rejected = rank([product(i) for i in (2, 5, 0)], self.s, NOW)
        self.assertEqual([c["product_id"] for c in chosen], ["DEMO-1", "DEMO-3"])
        self.assertEqual(rejected[0]["product_id"], "DEMO-6")

    def test_invalid_values(self):
        for key, value in (("price_vnd", float("nan")), ("stock", float("inf")), ("rating", None), ("stock", True),
                           ("stock", 10**400), ("product_id", "../x"), ("sku", ""), ("updated_at", "2026-12-31T00:00:00"),
                           ("updated_at", "2026-12-29T00:00:00+07:00"), ("updated_at", "2027-01-05T00:00:00+07:00")):
            with self.subTest(key=key, value=value):
                self.assertIsNone(evaluate({**product(), key: value}, self.s, NOW)["score"])

    def test_latest_and_conflict(self):
        old = {**product(), "updated_at": "2026-12-30T23:00:00+07:00", "stock": 0}
        self.assertEqual(len(rank([old, product(), product()], self.s, NOW)[0]), 1)
        chosen, rejected = rank([product(), {**product(), "stock": 50}], self.s, NOW)
        self.assertFalse(chosen)
        self.assertIn("xung đột", rejected[0]["reasons"][0])

    def test_example_is_blocked(self):
        out = subprocess.run([sys.executable, "-m", "tiktok_affiliate.select_products", "catalog.example.json"],
                             cwd=KIT_ROOT, capture_output=True, encoding="utf-8", check=True)
        self.assertEqual(json.loads(out.stdout)["accepted"], [])

    def test_nan_json_rejected(self):
        (self.tmp / "c.json").write_text('{"products":[{"stock":NaN}]}')
        with self.assertRaises(Blocked):
            load_catalog(self.tmp / "c.json")


def entry(root, rel, p, color, **kw):
    return {"path": rel, "sha256": sha256_file(root / rel), "sku": p["sku"], "color": color, "owner": "Shop",
            "approved_by": "Chủ kênh", "tiktok_commercial": True, "edit_allowed": True,
            "expires_at": "2027-06-01T00:00:00+07:00", "evidence": "e.txt", "model_scope": "none",
            "audio_scope": "denied", **kw}


class RightsTest(Tmp):
    def setUp(self):
        super().setUp()
        (self.tmp / "a.mp4").write_bytes(b"abc")
        (self.tmp / "e.txt").write_text("ok")
        self.p = product()

    def check(self, **kw):
        return Manifest(self.tmp, [entry(self.tmp, "a.mp4", self.p, "xanh nhạt") | kw]).check(
            "a.mp4", self.p["sku"], NOW, "Xanh  nhạt")

    def test_valid(self):
        self.assertEqual(self.check()["owner"], "Shop")

    def test_blocked(self):
        for kw in ({"sku": "X"}, {"color": "đỏ"}, {"owner": ""}, {"approved_by": ""}, {"tiktok_commercial": "true"},
                   {"edit_allowed": False}, {"expires_at": "2026-12-30T00:00:00+07:00"}, {"evidence": "no.txt"},
                   {"evidence": "../e.txt"}, {"model_scope": "denied"}, {"audio_scope": None}, {"sha256": "0" * 64}):
            with self.subTest(kw=kw), self.assertRaises(Blocked):
                self.check(**kw)

    def test_traversal(self):
        for bad in ("../a.mp4", "..\\a.mp4", "/etc/passwd", "C:\\x.mp4", "C:x.mp4", "\\\\srv\\x", "a.mp4:s", ""):
            with self.subTest(bad=bad), self.assertRaises(Blocked):
                safe_path(self.tmp, bad)

    def test_self_claim_and_demo_mix(self):
        p = product(4)
        clips, problems = usable_clips(p, Manifest(self.tmp, []), NOW)
        self.assertEqual((clips, len(problems)), ([], 2))
        write_json(self.tmp / "m.json", {"demo": True, "assets": []})
        self.assertTrue(Manifest.load(self.tmp / "m.json", self.tmp).error)


class ScriptTest(Tmp):
    none = (set(), set(), set())

    def test_angles_have_evidence(self):
        for i, angle in ((0, "outfit"), (1, "size"), (2, "color")):
            p = product(i)
            plan = script.make_plan(p, clips_for(p), self.s, self.none, render.fits)
            self.assertEqual(plan["angle"], angle)
            self.assertTrue(all(s["evidence"] for s in plan["scenes"]))
            script.verify_plan(plan, p)
            p["facts"]["source"] = "khác"
            with self.assertRaises(Blocked):
                script.verify_plan(plan, p)

    def test_outfit_line_needs_a_clip_that_shows_it(self):
        p = product()
        clips = clips_for(p)
        for clip in clips:
            clip["shows"] = ["mũ"]
        with self.assertRaises(Blocked):
            script.make_plan(p, clips, self.s, self.none)
        clips[0]["shows"] = ["quần jean xanh đậm"]
        clips[1]["shows"] = ["quần kaki be"]
        plan = script.make_plan(p, clips, self.s, self.none)
        by_hash = {c["sha256"]: c["shows"] for c in clips}
        for scene in plan["scenes"]:
            if "quần kaki be" in scene["text"]:
                self.assertIn("quần kaki be", by_hash[scene["sha256"]])
            if "quần jean xanh đậm" in scene["text"]:
                self.assertIn("quần jean xanh đậm", by_hash[scene["sha256"]])

    def test_no_size_without_chart_and_no_invented_material(self):
        p = product()
        del p["facts"]["material"]
        self.assertEqual(script.build(p, clips_for(p), "size", 4), [])
        self.assertFalse(any("Chất liệu" in line["text"] for _, line in script.build(p, clips_for(p), "outfit", 4)))

    def test_reuse_and_short(self):
        p = product()
        plan = script.make_plan(p, clips_for(p), self.s, self.none)
        for used in (({("DEMO-1", "outfit")}, set(), set()), (set(), {plan["clip_set"]}, set())):
            with self.assertRaises(Blocked):
                script.make_plan(p, clips_for(p), self.s, used)
        for seconds in (2, 5):
            with self.assertRaises(Blocked):
                script.make_plan(p, clips_for(p, seconds), self.s, self.none)

    def test_allocate_never_loops(self):
        frames = script.allocate([4, 30, 6], self.s["video"])
        self.assertEqual(sum(frames), 22 * 24)
        self.assertTrue(all(f <= s * 24 for f, s in zip(frames, [4, 30, 6])))


class LayoutTest(Tmp):
    def test_vietnamese_inside_safe_zone(self):
        items = render.overlay("Chọn size theo bảng", "Áo sơ mi trắng ngà, chất đũi mềm: ắ ằ ẳ ẵ ặ ỗ ữ ự ỹ",
                               self.tmp / "o.png", True)
        self.assertEqual(qc.layout_problems(items), [])
        self.assertTrue(qc.layout_problems([{"text": "x", "box": [0, 900, 700, 950]}]))
        self.assertFalse(render.fits("rất dài " * 60))
        self.assertFalse(render.fits("W" * 80))

    def test_all_overlay_variants(self):
        rows = [{"size": "XXL", "chest_cm": 112.5, "length_cm": 74}] * 2
        for kw in ({"cta": True}, {"rows": rows, "cta": True}, {"product": "Áo sơ mi", "cta": True}):
            text = "" if "product" in kw else "Gợi ý phối áo sơ mi trắng ngà cùng quần âu đen cho ngày đi làm"
            self.assertEqual(qc.layout_problems(render.overlay("Phân biệt màu", text, self.tmp / "o.png", True, **kw)), [])

    def test_framing_and_chunks(self):
        self.assertIn("crop=720:1280", render.framing_filter((1080, 1920), "auto", None))
        self.assertIn("boxblur", render.framing_filter((1920, 1080), "auto", None))
        self.assertIn("iw*0.300", render.framing_filter((1920, 1080), "auto", 0.3))
        self.assertIn("boxblur", render.framing_filter((1080, 1920), "fit", None))
        text = "Chào bạn. Hôm nay mình gợi ý cho bạn một cách phối áo sơ mi cùng với quần kaki."
        chunks = render.split_caption(text)
        self.assertEqual(" ".join(chunks).replace(".", ""), text.replace(".", ""))
        self.assertTrue(all(len(c) <= 50 for c in chunks))


class StoreTest(Tmp):
    plan = {"angle": "outfit", "clip_set": "k", "scenes": []}

    def test_unique_and_atomic_claim(self):
        db = self.tmp / "a.db"
        store = Store(db, "c")
        self.addCleanup(store.close)
        self.assertTrue(store.add_job("d", 1, "p", "h", self.plan))
        self.assertFalse(store.add_job("d", 1, "q", "h", self.plan))
        store.move(1, "PLANNED", "SCRIPTED")
        wins = []

        def worker():
            other = Store(db, "c")
            wins.append(other.claim(1, NOW, 30, 3))
            other.close()

        threads = [threading.Thread(target=worker) for _ in range(6)]
        [t.start() for t in threads]
        [t.join() for t in threads]
        self.assertEqual(sum(bool(w) for w in wins), 1)

    def test_lock_and_redaction(self):
        with single_instance(self.tmp / "x.lock"), self.assertRaises(Busy):
            with single_instance(self.tmp / "x.lock"):
                pass
        logger = setup_logging(self.tmp)
        logger.info("token=abc123")
        for h in list(logger.handlers):
            h.close()
            logger.removeHandler(h)
        self.assertNotIn("abc123", (self.tmp / "run.log").read_text())


class AnalyticsLiveTest(Tmp):
    def test_metrics(self):
        rows = [dict(zip(analytics.COLUMNS, r)) for r in analytics.read_csv(FIXTURES / "demo_metrics.csv")]
        out = analytics.summarize(rows, {"DEMO-1": "S1"}, 5000)
        items = {i["sku"]: i for i in out["items"]}
        self.assertEqual(items["S1"]["commission_per_1000_views"], 23625.0)
        self.assertEqual(items["DEMO-2"]["commission_per_1000_views"], 0)
        self.assertIsNone(items["DEMO-3"]["settled_commission_vnd"])
        zero = [{"product_id": "z", "views": 0, "clicks": 0, "settled_commission_vnd": 0}]
        self.assertIsNone(analytics.summarize(zero, {}, 10)["items"][0]["commission_per_1000_views"])
        bad = self.tmp / "b.csv"
        bad.write_text(",".join(analytics.COLUMNS) + "\n2026-12-30,A,-1,0,0\n")
        with self.assertRaises(Blocked):
            analytics.read_csv(bad)

    def test_live(self):
        self.assertEqual(live_plan.build([product(1)], self.s, NOW)["status"], "SKIPPED")
        self.s["live"]["host_available"] = True
        plan = live_plan.build([product(1), {**product(), "stock": 0}], self.s, NOW)
        self.assertEqual([i["sku"] for i in plan["items"]], ["SKU-DEMO-2"])
        self.assertFalse(plan["auto_live"])
        self.assertIn("Size M", live_plan.to_text(plan))


def fake_worker(seconds=4.0):
    def worker(lines, outputs, work, cfg, online=False):
        pcm = array.array("h", (int(8000 * math.sin(i / 10)) for i in range(int(24000 * seconds)))).tobytes()
        for out in outputs:
            with wave.open(str(out), "wb") as w:
                w.setnchannels(1)
                w.setsampwidth(2)
                w.setframerate(24000)
                w.writeframes(pcm)
        return {"takes": [1] * len(lines), "peak_memory_mb": None}
    return worker


class TTSTest(Tmp):
    def test_default_off_single_voice(self):
        self.assertEqual((tts.config(self.s)["enabled"], tts.config(self.s)["voice"]), (False, "Adam"))
        self.assertFalse(tts.config(type("S", (), {"raw": {}})())["enabled"])

    def test_spoken(self):
        self.assertEqual(tts.spoken("Size XL, ngực 104.5, dài 70 cm."), "Size ích eo, ngực 104,5, dài 70 xăng ti mét.")
        self.assertEqual(tts.spoken("Size 2XL [cười]"), "Size hai ích eo cười")
        self.assertEqual(tts.spoken("Size 30"), "Size 30")

    def test_speech_matches_scenes(self):
        for i in range(3):
            p = product(i)
            plan = script.make_plan(p, clips_for(p), self.s, (set(), set(), set()))
            lines = script.speech_lines(plan, p)
            self.assertEqual(len(lines), len(plan["scenes"]))
            self.assertIn(p["name"], lines[0])

    def test_retime(self):
        video = self.s["video"]
        frames, speed = tts.retime([9, 2, 3], [12, 12, 12], video)
        self.assertEqual((sum(frames), speed), (20 * 24, 1.0))
        self.assertGreaterEqual(frames[0] / 24, 9.6)
        frames, speed = tts.retime([8], [8], video | {"min_seconds": 5, "target_seconds": 6})
        self.assertGreater(speed, 1.0)
        with self.assertRaises(Blocked):
            tts.retime([20, 3], [12, 12], video)

    def test_track_fits_rounded_duration(self):
        p = product()
        plan = script.make_plan(p, clips_for(p), self.s, (set(), set(), set()))
        lines = script.speech_lines(plan, p)
        dest = self.tmp / "v.wav"
        with mock.patch.object(tts, "_worker", side_effect=fake_worker(6.75)):
            timed = tts.narrate(plan, lines, [12.0] * len(lines), dest, self.s)
        total = sum(s["frames"] for s in timed["scenes"]) / 24
        self.assertGreater(total, 20)
        self.assertLessEqual(render.probe(dest)["duration"], total)

    def test_missing_library(self):
        with mock.patch.object(tts, "installed", return_value=False), self.assertRaises(tts.TTSUnavailable):
            tts.setup(self.s)


class PipelineTest(Tmp):
    @classmethod
    def setUpClass(cls):
        cls.src = Path(tempfile.mkdtemp())
        for i in range(2):
            make_clip(cls.src / f"{i}.mp4", i, 11, "160x120")
        render.run(["-y", "-f", "lavfi", "-i", "color=black:size=160x120:rate=24:duration=11", *render.ENCODE, cls.src / "dark.mp4"])
        render.run(["-y", "-f", "lavfi", "-i", "sine=frequency=440:duration=5", "-af", "volume=0.5", cls.src / "v.wav"])

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.src, True)

    def setUp(self):
        super().setUp()
        self.inp = self.s.path("inputs")
        self.inp.mkdir()
        (self.inp / "e.txt").write_text("ok")
        self.p = product()
        self.p["clips"] = []
        self.assets = []
        for i in range(2):
            self.add_clip(f"{i}.mp4")
        self.save()
        self.pipe = Pipeline(self.s, NOW)
        self.addCleanup(self.pipe.close)

    def add_clip(self, name):
        shutil.copy(self.src / name, self.inp / name)
        self.p["clips"].append({"path": name, "color": "xanh nhạt"})
        self.assets.append(entry(self.inp, name, self.p, "xanh nhạt"))

    def save(self):
        write_json(self.inp / "catalog.json", {"products": [self.p]})
        write_json(self.inp / "manifest.json", {"assets": self.assets})

    def plan(self):
        self.pipe.run_manual(("sync-products", "sync-videos", "select", "script"), quiet)
        return self.job()

    def job(self):
        return self.pipe.store.jobs()[0]

    def test_full_flow_with_voice(self):
        shutil.copy(self.src / "v.wav", self.inp / "v.wav")
        self.p["name"] = "Áo <b>sơ mi</b>"
        self.p["voices"] = {"outfit": "v.wav"}
        self.assets.append(entry(self.inp, "v.wav", self.p, "", kind="voice", audio_scope="allowed", angle="outfit"))
        self.save()
        job = self.plan()
        self.assertEqual((job["state"], job["slot"]), ("SCRIPTED", 4))
        self.pipe.now = self.pipe.at("06:30")
        self.assertTrue(self.pipe.run_due(quiet))
        self.assertEqual(self.job()["state"], "QC_PASSED")
        self.pipe.now = self.pipe.at("20:05")
        self.pipe.run_due(quiet)
        self.pipe.now = self.pipe.at("23:00")
        self.pipe.run_due(quiet)
        self.assertEqual(self.job()["state"], "READY_FOR_REVIEW")
        folder = self.pipe.out / "slot-4"
        for name in ("video.mp4", "caption.txt", "product.json", "qc.json", "preview.jpg"):
            self.assertTrue((folder / name).is_file(), name)
        info = render.probe(folder / "video.mp4")
        self.assertEqual((info["size"], info["audio"]), ((720, 1280), True))
        html = (self.pipe.out / "report.html").read_text(encoding="utf-8")
        self.assertIn("&lt;b&gt;", html)
        self.assertNotIn("<b>", html)
        with mock.patch.object(render, "render", side_effect=AssertionError("render lại")):
            self.pipe.run_due(quiet)
            self.pipe.run_manual(("select", "script", "render", "qc"), quiet)
        self.assertEqual(len(self.pipe.store.jobs()), 1)
        self.assertTrue((self.inp / "0.mp4").exists())

    def test_tts_flow(self):
        self.s["tts"]["enabled"] = True
        self.plan()
        with mock.patch.object(tts, "_worker", side_effect=tts.TTSUnavailable("thiếu")):
            self.assertEqual(self.pipe.render()[0], "ERROR")
        self.assertEqual((self.job()["state"], self.job()["attempts"]), ("SCRIPTED", 0))
        with mock.patch.object(tts, "_worker", side_effect=fake_worker()):
            self.pipe.run_manual(("render", "qc"), quiet)
        self.assertEqual(self.job()["state"], "QC_PASSED", self.job()["reason"])
        self.pipe.now = self.pipe.at("20:00")
        self.pipe.post({"slot": 4, "time": "20:00"})
        folder = self.pipe.out / "slot-4"
        self.assertTrue(render.probe(folder / "video.mp4")["audio"])
        self.assertIn("AI", (folder / "caption.txt").read_text(encoding="utf-8"))
        self.assertTrue((folder / "luu-y-khi-dang.txt").exists())
        self.assertEqual(read_json(folder / "product.json")["ai_voice"]["voice"], "Adam")

    def test_dark_clip_fails_qc(self):
        self.p["clips"], self.assets = [], []
        self.add_clip("dark.mp4")
        self.add_clip("0.mp4")
        self.save()
        self.plan()
        self.pipe.run_manual(("render", "qc"), quiet)
        self.assertEqual(self.job()["state"], "BLOCKED")
        self.assertIn("tối", self.job()["reason"])

    def test_rights_expire_before_render(self):
        self.assets[0]["expires_at"] = "2026-12-31T04:00:00+07:00"
        self.save()
        self.plan()
        self.pipe.now = self.pipe.at("05:00")
        self.pipe.render()
        self.assertEqual((self.job()["state"], self.job()["attempts"]), ("BLOCKED", 1))

    def test_price_change_blocks_export(self):
        job = self.plan()
        path = self.pipe.work(job)
        path.write_bytes(b"v")
        self.pipe.store.save_output(job["id"], str(path), sha256_file(path), {"render": {}, "qc": {"passed": True}})
        self.pipe.store.move(job["id"], "SCRIPTED", "QC_PASSED")
        self.p["price_vnd"] = 500000
        self.save()
        self.pipe.now = self.pipe.at("20:00")
        self.assertEqual(self.pipe.post({"slot": 4, "time": "20:00"})[0], "SKIPPED")
        self.assertIn("giá", self.job()["reason"])
        with self.assertRaises(Blocked):
            ExportPublisher(self.s).publish(job, path, "", {"passed": False}, self.p, "20:00")

    def test_retries_limited(self):
        self.plan()
        with mock.patch.object(render, "render", side_effect=Transient("x")) as fake:
            self.pipe.render()
        self.assertEqual(fake.call_count, 3)
        self.assertEqual(self.job()["state"], "FAILED")

    def test_low_disk(self):
        self.plan()
        self.s["limits"]["min_free_disk_gb"] = 10**9
        self.assertEqual(self.pipe.render()[0], "ERROR")
        self.assertEqual((self.job()["state"], self.job()["attempts"]), ("SCRIPTED", 0))

    def test_crash_recovery(self):
        job = self.plan()
        self.pipe.store.claim(job["id"], NOW, 30, 3)
        self.assertEqual(self.pipe.render()[0], "ERROR")
        self.pipe.now = NOW + timedelta(minutes=31)
        self.pipe.recover()
        self.assertEqual(self.job()["state"], "SCRIPTED")
        self.pipe.store.claim(job["id"], self.pipe.now, 30, 3)
        path = self.pipe.work(job)
        path.write_bytes(b"done")
        write_json(path.with_suffix(".json"), {"clip_set": job["clip_set"], "sha256": sha256_file(path)})
        self.pipe.now += timedelta(minutes=31)
        self.pipe.recover()
        self.assertEqual(self.job()["state"], "RENDERED")

    def test_missing_feed_then_arrives(self):
        (self.inp / "catalog.json").unlink()
        self.pipe.now = self.pipe.at("04:00")
        self.pipe.run_due(quiet)
        self.assertEqual(self.pipe.latest()["sync-products"]["status"], "SKIPPED")
        self.assertEqual(self.pipe.store.jobs(), [])
        self.save()
        self.pipe.run_due(quiet)
        self.assertEqual(self.job()["state"], "SCRIPTED")

    def test_stale_feed_untouched(self):
        before = (self.inp / "catalog.json").read_bytes()
        later = Pipeline(self.s, NOW + timedelta(days=3))
        self.addCleanup(later.close)
        self.assertEqual(later.sync_products()[0], "SKIPPED")
        self.assertEqual(before, (self.inp / "catalog.json").read_bytes())


class DemoTest(Tmp):
    def test_demo_twice(self):
        s = demo_settings(self.tmp)
        s["limits"].update(max_videos_per_day=1, min_free_disk_gb=0)
        lines = []
        manifest = s.path("inputs") / "manifest.json"
        write_json(manifest, {"demo": True, "assets": []})  # demo của phiên bản cũ được làm lại
        self.assertTrue(run_demo(s, lines.append))
        self.assertTrue(run_demo(s, lines.append))
        self.assertIn("Job mới: 1. Tổng job: 1.", lines)
        self.assertIn("Job mới: 0. Tổng job: 1.", lines)
        logger = setup_logging(self.tmp)
        for h in list(logger.handlers):
            h.close()
            logger.removeHandler(h)


if __name__ == "__main__":
    unittest.main()
