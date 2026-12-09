#!/usr/bin/env python3
"""Notstrom-Check by Rubyn AI – Start.

  python run.py                          Oberfläche im Browser öffnen
  python run.py --cli --config X.json    Ohne Oberfläche: bewerten und Bericht schreiben
"""
import argparse
import json
import pathlib
import sys

BASE = pathlib.Path(getattr(sys, "_MEIPASS", pathlib.Path(__file__).resolve().parent))
sys.path.insert(0, str(BASE))
from notstromcheck import VERSION  # noqa: E402
from notstromcheck.engine import assess, fmt_h  # noqa: E402
from notstromcheck.report import build_report  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description=f"Notstrom-Check {VERSION} – Backup Power Check")
    ap.add_argument("--cli", action="store_true", help="ohne Browser-Oberfläche / without browser UI")
    ap.add_argument("--config", help="JSON-Konfiguration (Export aus der Oberfläche)")
    ap.add_argument("--lang", choices=["de", "en"], default="de")
    ap.add_argument("--out", help="Bericht-Datei (HTML)")
    ap.add_argument("--port", type=int, default=0)
    ap.add_argument("--no-browser", action="store_true")
    a = ap.parse_args()

    if not a.cli:
        from notstromcheck.webui import serve
        serve(a.port, not a.no_browser)
        return
    cfg = json.loads(pathlib.Path(a.config).read_text(encoding="utf-8")) if a.config else {}
    res = assess(cfg)
    out = pathlib.Path(a.out or "Notstrom-Check-Bericht.html")
    out.write_text(build_report(res, a.lang, cfg.get("business", "")), encoding="utf-8")
    name = {"rot": "ROT/RED", "gelb": "GELB/YELLOW", "gruen": "GRÜN/GREEN"}[res["ampel"]]
    print(f"Ampel: {name} · {res['cont_w']} W Dauerlast · Anlauf {res['staggered_peak_w']} W · Reichweite {fmt_h(res['total_h'], a.lang)}")
    for f in res["findings"]:
        print(f"  [{f['sev'].upper():5}] {f[a.lang]}")
    print(f"Bericht: {out.resolve()}")


if __name__ == "__main__":
    main()
