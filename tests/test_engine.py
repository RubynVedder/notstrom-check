import json
import pathlib
import sys
import threading
import unittest
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from notstromcheck.engine import assess, normalize  # noqa: E402
from notstromcheck.report import build_report  # noqa: E402

BASE = dict(site="home", source="inverter", cont_w=3200, peak_w=3500, capacity=12, feed="switch",
            location="outdoor", stock="72", last_test="recent",
            consumers=[{"id": "freezer", "w": 150}, {"id": "router"}, {"id": "light"}])


def cfg(**kw):
    c = json.loads(json.dumps(BASE))
    c.update(kw)
    return c


def sevs(r):
    return {f["sev"] for f in r["findings"]}


class Ampel(unittest.TestCase):
    def test_green_baseline(self):
        r = assess(cfg())
        self.assertEqual(r["ampel"], "gruen", r["findings"])

    def test_socket_backfeed_red(self):
        self.assertEqual(assess(cfg(feed="socket"))["ampel"], "rot")

    def test_indoor_generator_red(self):
        self.assertEqual(assess(cfg(location="indoor"))["ampel"], "rot")

    def test_indoor_powerstation_ok(self):
        self.assertEqual(assess(cfg(source="powerstation", capacity=20000, location="indoor"))["ampel"], "gruen")

    def test_continuous_over_80pct_red(self):
        r = assess(cfg(consumers=[{"id": "kettle", "w": 2700}]))
        self.assertEqual(r["ampel"], "rot")

    def test_inrush_exceeds_peak_red(self):
        r = assess(cfg(cont_w=1000, peak_w=1200, consumers=[{"id": "freezer", "w": 300}]))
        self.assertEqual(r["ampel"], "rot")
        self.assertTrue(any("Anlaufstrom" in f["de"] for f in r["findings"]))

    def test_simultaneous_start_yellow(self):
        r = assess(cfg(consumers=[{"id": "freezer", "w": 300, "qty": 3}, {"id": "router"}]))
        self.assertEqual(r["ampel"], "gelb")
        self.assertTrue(any("Staffel" in f["de"] for f in r["findings"]))

    def test_three_phase_on_single_red(self):
        r = assess(cfg(cont_w=20000, peak_w=40000, consumers=[{"id": "coldroom"}]))
        self.assertEqual(r["ampel"], "rot")
        r2 = assess(cfg(cont_w=20000, peak_w=40000, three_phase_source=True, consumers=[{"id": "coldroom"}]))
        self.assertNotIn("rot", sevs(r2))

    def test_conventional_with_electronics_red(self):
        self.assertEqual(assess(cfg(source="conventional"))["ampel"], "rot")

    def test_heating_portable_yellow(self):
        r = assess(cfg(consumers=[{"id": "heating"}]))
        self.assertEqual(r["ampel"], "gelb")
        self.assertTrue(any("Erdungsbrücke" in f["de"] for f in r["findings"]))

    def test_old_test_yellow(self):
        self.assertEqual(assess(cfg(last_test="old"))["ampel"], "gelb")

    def test_low_fuel_stock_yellow(self):
        self.assertEqual(assess(cfg(stock="lt8"))["ampel"], "gelb")

    def test_no_source_care_red(self):
        self.assertEqual(assess(cfg(site="care", source="none"))["ampel"], "rot")

    def test_medical_short_runtime_red(self):
        r = assess(cfg(site="care", source="powerstation", capacity=1000, consumers=[{"id": "oxygen"}]))
        self.assertEqual(r["ampel"], "rot")

    def test_core_runtime_after_shedding(self):
        r = assess(cfg(consumers=[{"id": "freezer", "w": 150}, {"id": "kettle"}]))
        self.assertGreater(r["core_total_h"], r["total_h"])

    def test_softstart_reduces_inrush(self):
        c = cfg(cont_w=3000, peak_w=3500, consumers=[{"id": "freezer", "w": 400, "qty": 2}, {"id": "router"}, {"id": "pos"}, {"id": "light"}])
        self.assertEqual(assess(c)["ampel"], "gelb")
        c["softstart"] = True
        self.assertEqual(assess(c)["ampel"], "gruen")

    def test_no_grey(self):
        for c in [{}, {"source": "xyz", "consumers": "kaputt"}, cfg(consumers=[])]:
            try:
                r = assess(c)
            except Exception as ex:  # noqa: BLE001
                self.fail(f"Absturz bei {c}: {ex}")
            self.assertIn(r["ampel"], ("rot", "gelb", "gruen"))


class Rechnung(unittest.TestCase):
    def test_powerstation_runtime(self):
        r = assess(cfg(source="powerstation", capacity=1000, consumers=[{"id": "router", "w": 100}]))
        self.assertAlmostEqual(r["runtime_h"], 8.5, places=1)

    def test_generator_runtime_idle_share(self):
        # 3200 W -> 1,6 l/h Volllast; 240 W Last = 7,5 % -> 1,6*(0,3+0,7*0,075)=0,564 l/h; 12 l -> 21,3 h
        r = assess(cfg())
        self.assertAlmostEqual(r["runtime_h"], 21.3, delta=0.2)
        self.assertAlmostEqual(r["total_h"], 21.3 + 72, delta=0.2)

    def test_staggered_peak(self):
        r = assess(cfg(consumers=[{"id": "freezer", "w": 200}, {"id": "router", "w": 50}]))
        self.assertEqual(r["staggered_peak_w"], 250 + 200 * 4)
        self.assertEqual(r["simultaneous_peak_w"], 1000 + 50)

    def test_plan_sheds_kettle_and_keeps_medical_first(self):
        c = cfg(cont_w=2000, peak_w=4000, consumers=[{"id": "kettle"}, {"id": "cpap"}, {"id": "freezer"}])
        r = assess(c)
        self.assertEqual(r["start_order"][0]["id"], "cpap")
        self.assertIn("kettle", [i["id"] for i in r["shed"]])

    def test_garbage_input(self):
        c = normalize({"cont_w": "abc", "peak_w": -5, "consumers": [{"id": "x", "w": "nan"}, {"w": 50, "kind": "evil"}]})
        self.assertEqual(c["cont_w"], 0)
        self.assertEqual(len(c["consumers"]), 1)
        self.assertEqual(c["consumers"][0]["kind"], "electronic")


class Bericht(unittest.TestCase):
    def test_report_both_languages_and_escaping(self):
        c = cfg(business="<script>x</script>", consumers=[{"id": "custom", "name": "<b>Ofen</b>", "w": 500, "kind": "motor"}])
        for lang, word in (("de", "Notfallkarte"), ("en", "Emergency card")):
            h = build_report(assess(c), lang, c["business"])
            self.assertIn(word, h)
            self.assertNotIn("<script>x", h)
            self.assertNotIn("<b>Ofen", h)
            self.assertIn("Elektrofach" if lang == "de" else "electrician", h)

    def test_no_external_urls(self):
        ui = (ROOT / "notstromcheck" / "ui.html").read_text(encoding="utf-8")
        h = build_report(assess(cfg()), "de")
        for txt in (ui, h):
            self.assertNotRegex(txt, r"(src|href)=[\"']https?://")
            self.assertNotIn("fetch(\"http", txt)

    def test_examples(self):
        for f in (ROOT / "beispiele").glob("*.json"):
            r = assess(json.loads(f.read_text(encoding="utf-8")))
            self.assertIn(r["ampel"], ("rot", "gelb", "gruen"))
        self.assertEqual(assess(json.loads((ROOT / "beispiele" / "haushalt_gruen.json").read_text()))["ampel"], "gruen")


class Server(unittest.TestCase):
    def test_api_roundtrip_and_host_check(self):
        from http.server import ThreadingHTTPServer
        import os
        import tempfile
        os.environ["NOTSTROMCHECK_REPORTS"] = tempfile.mkdtemp()
        import importlib
        import notstromcheck.webui as w
        importlib.reload(w)
        srv = ThreadingHTTPServer(("127.0.0.1", 0), w.make_handler())
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        base = f"http://127.0.0.1:{srv.server_address[1]}"
        try:
            self.assertIn(b"Notstrom-Check", urllib.request.urlopen(base + "/").read())
            req = urllib.request.Request(base + "/api/report", json.dumps({"cfg": cfg(), "lang": "en"}).encode(),
                                         {"Content-Type": "application/json"})
            r = json.loads(urllib.request.urlopen(req).read())
            self.assertEqual(r["result"]["ampel"], "gruen")
            self.assertTrue(pathlib.Path(r["file"]).exists())
            bad = urllib.request.Request(base + "/api/assess", b"{}", {"Host": "evil.example"})
            with self.assertRaises(urllib.error.HTTPError) as ctx:
                urllib.request.urlopen(bad)
            self.assertEqual(ctx.exception.code, 403)
        finally:
            srv.shutdown()


if __name__ == "__main__":
    unittest.main()


def test_biggest_inrush_names_right_device():
    # Kühltruhe 250 W ×5 → Zusatz 1000 W; Pflegebett 600 W ×2.5 (eigene Angabe) → Zusatz 900 W, aber w·f 1500.
    # Früher nannte die Meldung das Pflegebett (w·f größer), gerechnet wurde mit der Truhe.
    r = assess({"source": "inverter", "cont_w": 1100, "peak_w": 1800, "location": "outdoor",
                "consumers": [{"id": "freezer"}, {"id": "carebed", "w": 600, "factor": 2.5}]})
    msg = next(f["de"] for f in r["findings"] if "Anlaufstrom" in f["de"])
    assert "Kühltruhe" in msg and "Pflegebett" not in msg
