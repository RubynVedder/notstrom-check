"""Rechenkern: Leistung, Anlaufstrom, Laufzeit, Ampel (ROT / GELB / GRÜN).

Alle Werte sind Orientierungswerte. Ersetzt keine Prüfung durch eine Elektrofachkraft.
"""
from __future__ import annotations

import math

# ---------------------------------------------------------------- Kataloge
SITES = {
    "home": ("Privathaushalt", "Private household"),
    "office": ("Praxis / Büro", "Practice / office"),
    "food": ("Kleiner Lebensmittelbetrieb (Bäckerei, Metzgerei, Markt, Gastro)",
             "Small food business (bakery, butcher, shop, restaurant)"),
    "care": ("Pflege / Medizinisch", "Care / medical"),
}

SOURCES = {
    "none": ("Keine vorhanden (nur Planung)", "None yet (planning only)"),
    "powerstation": ("Tragbare Powerstation (Akku)", "Portable power station (battery)"),
    "inverter": ("Tragbarer Inverter-Generator (Benzin/Gas)", "Portable inverter generator (petrol/gas)"),
    "conventional": ("Baustrom-/Synchron-Generator ohne AVR", "Conventional/synchronous generator without AVR"),
    "fixed": ("Fest installierter Notstromerzeuger / PV mit Ersatzstrom", "Fixed standby generator / PV with backup mode"),
}

FEEDS = {
    "cable": ("Direkt per Verlängerungskabel an Einzelgeräte", "Extension cable directly to single devices"),
    "switch": ("Manueller Notstrom-Umschalter 1-0-2 am Sicherungskasten (Elektriker)", "Manual 1-0-2 transfer switch at the panel (electrician)"),
    "ats": ("Automatische Netzumschaltbox (ATS)", "Automatic transfer switch (ATS)"),
    "socket": ("Einspeisung über normale Steckdose mit Doppelstecker", "Back-feeding through a wall socket (male-to-male cable)"),
}

LOCATIONS = {
    "outdoor": ("Im Freien, mind. 3 m von Fenstern/Türen", "Outdoors, at least 3 m from windows/doors"),
    "shelter": ("Offener Unterstand / Carport", "Open shelter / carport"),
    "indoor": ("Garage, Keller, Scheune oder anderer geschlossener Raum", "Garage, cellar, barn or other enclosed room"),
}

STOCK = {  # Vorrat vor Ort in Stunden
    "0": (0, "Kein Vorrat", "No reserve"),
    "lt8": (4, "Unter 8 Stunden", "Less than 8 hours"),
    "24": (24, "Etwa 24 Stunden", "About 24 hours"),
    "72": (72, "72 Stunden und mehr", "72 hours or more"),
}

TESTS = {
    "never": ("Nie getestet", "Never tested"),
    "old": ("Vor über 12 Monaten", "More than 12 months ago"),
    "recent": ("In den letzten 6 Monaten unter Last getestet", "Load-tested within the last 6 months"),
}

# kind: motor | heating | electronic | medical | resistive | three_phase
# factor = Anlaufstrom-Faktor (Spitze / Dauer)
CATALOG = {
    "freezer": dict(de="Kühltruhe / Gewerbekühlschrank", en="Chest freezer / commercial fridge", w=250, factor=5, kind="motor", prio=1),
    "heating": dict(de="Heizungspumpe / Gas- oder Ölheizung", en="Heating pump / gas or oil boiler", w=180, factor=3, kind="heating", prio=2),
    "coldroom": dict(de="Tiefkühlraum / Verbundanlage (Drehstrom)", en="Walk-in freezer / rack system (3-phase)", w=3000, factor=5, kind="three_phase", prio=1),
    "router": dict(de="WLAN-Router / Telefon", en="Wi-Fi router / phone", w=30, factor=1, kind="electronic", prio=2),
    "pos": dict(de="Kassensystem / PC", en="Till / PC", w=100, factor=1, kind="electronic", prio=3),
    "oxygen": dict(de="Sauerstoffkonzentrator", en="Oxygen concentrator", w=350, factor=2, kind="medical", prio=0),
    "cpap": dict(de="CPAP-Gerät", en="CPAP device", w=60, factor=1, kind="medical", prio=0),
    "carebed": dict(de="Pflegebett", en="Care bed", w=150, factor=3, kind="medical", prio=0),
    "light": dict(de="Beleuchtung (LED)", en="Lighting (LED)", w=60, factor=1, kind="resistive", prio=3),
    "kettle": dict(de="Wasserkocher", en="Kettle", w=2000, factor=1, kind="resistive", prio=5),
    "coffee": dict(de="Kaffeemaschine", en="Coffee machine", w=1200, factor=1, kind="resistive", prio=5),
    "sump": dict(de="Tauch-/Hebepumpe (Keller)", en="Sump pump (cellar)", w=400, factor=4, kind="motor", prio=1),
}

KIND_FACTOR = {"motor": 5, "heating": 3, "electronic": 1, "medical": 2, "resistive": 1, "three_phase": 5}
KIND_LABEL = {
    "motor": ("Motor/Kompressor", "Motor/compressor"),
    "heating": ("Heizung", "Heating"),
    "electronic": ("Elektronik", "Electronics"),
    "medical": ("Medizingerät", "Medical device"),
    "resistive": ("Heizstab/ohmsch", "Resistive/heater"),
    "three_phase": ("Drehstrom 400 V", "3-phase 400 V"),
}

QUESTIONS = [
    {"id": "site", "options": SITES},
    {"id": "source", "options": SOURCES},
    {"id": "feed", "options": FEEDS},
    {"id": "location", "options": LOCATIONS},
    {"id": "stock", "options": {k: v[1:] for k, v in STOCK.items()}},
    {"id": "last_test", "options": TESTS},
]

# Benzin ca. 0,5 l/kWh bei Nennlast; Leerlaufanteil 30 % (wie KRITIS-CRS)
FUEL_L_PER_KWH = 0.5
IDLE_SHARE = 0.3
BATTERY_EFF = 0.85
RESERVE = 0.8  # max. 80 % Dauerlast


def _num(x, default=0.0):
    try:
        v = float(x)
        return v if math.isfinite(v) and v >= 0 else default
    except (TypeError, ValueError):
        return default


def normalize(cfg: dict) -> dict:
    """Eingaben säubern, Standardwerte setzen."""
    c = dict(cfg) if isinstance(cfg, dict) else {}
    c["site"] = c.get("site") if c.get("site") in SITES else "home"
    c["source"] = c.get("source") if c.get("source") in SOURCES else "none"
    c["feed"] = c.get("feed") if c.get("feed") in FEEDS else "cable"
    c["location"] = c.get("location") if c.get("location") in LOCATIONS else "outdoor"
    c["stock"] = c.get("stock") if c.get("stock") in STOCK else "0"
    c["last_test"] = c.get("last_test") if c.get("last_test") in TESTS else "never"
    c["cont_w"] = _num(c.get("cont_w"))
    c["peak_w"] = max(_num(c.get("peak_w")), c["cont_w"])
    c["capacity"] = _num(c.get("capacity"))
    c["three_phase_source"] = bool(c.get("three_phase_source"))
    c["softstart"] = bool(c.get("softstart"))
    items = []
    raw = c.get("consumers")
    for it in raw if isinstance(raw, list) else []:
        if not isinstance(it, dict):
            continue
        base = CATALOG.get(it.get("id"), {})
        kind = it.get("kind") if it.get("kind") in KIND_FACTOR else base.get("kind", "electronic")
        w = _num(it.get("w"), base.get("w", 0))
        qty = max(1, int(_num(it.get("qty"), 1)))
        if w <= 0:
            continue
        items.append({
            "id": it.get("id") or "custom",
            "de": str(it.get("name") or base.get("de") or "Verbraucher")[:80],
            "en": str(it.get("name") or base.get("en") or "Device")[:80],
            "w": w, "qty": qty, "kind": kind,
            "factor": _factor(it, base, kind, c["softstart"]),
            "prio": int(_num(it.get("prio"), base.get("prio", 3))),
        })
    c["consumers"] = items
    return c


def _factor(it, base, kind, softstart):
    f = _num(it.get("factor"), base.get("factor", KIND_FACTOR[kind])) or 1
    # Sanftanlauf (Softstarter) begrenzt den Anlaufstrom von Motoren/Kompressoren auf ca. das 2-Fache
    return min(f, 2.0) if softstart and kind in ("motor", "heating", "three_phase") else max(1.0, f)


def _f(findings, sev, de, en):
    findings.append({"sev": sev, "de": de, "en": en})


def assess(cfg: dict) -> dict:
    c = normalize(cfg)
    src, items = c["source"], c["consumers"]
    findings: list[dict] = []
    has_gen = src in ("inverter", "conventional", "fixed")
    portable = src in ("powerstation", "inverter", "conventional")

    cont = sum(i["w"] * i["qty"] for i in items)
    motors = [i for i in items if i["factor"] > 1]
    # größter Einzelanlauf: Zusatzleistung w·(f−1) über dem Dauerbetrieb. Dasselbe Maß wählt das
    # Gerät, das in der Meldung genannt wird (früher w·f – konnte ein anderes Gerät nennen).
    biggest = max(motors, key=lambda i: i["w"] * (i["factor"] - 1), default=None)
    surge = biggest["w"] * (biggest["factor"] - 1) if biggest else 0
    staggered_peak = cont + surge  # alles läuft, größter Motor startet zuletzt
    simultaneous_peak = sum(i["w"] * i["qty"] * i["factor"] for i in items)  # Netzrückkehr: alle gleichzeitig

    # ---------- ROT
    if c["feed"] == "socket":
        _f(findings, "rot",
           "Einspeisung über Steckdose mit Stecker-auf-Stecker-Kabel („Selbstmörderkabel“): Lebensgefahr an offenen Steckerstiften und Rückspeisung ins öffentliche Netz – gefährdet Monteure. Sofort beenden.",
           "Back-feeding through a wall socket with a male-to-male cable: lethal exposed pins and back-feed into the grid – endangers line workers. Stop immediately.")
    if has_gen and c["location"] == "indoor":
        _f(findings, "rot",
           "Generator in geschlossenem Raum (Garage/Keller/Scheune): Kohlenmonoxid ist geruchlos und tödlich. Nur im Freien betreiben, mind. 3 m Abstand zu Fenstern und Türen.",
           "Generator in an enclosed room (garage/cellar/barn): carbon monoxide is odourless and deadly. Run outdoors only, at least 3 m from windows and doors.")
    if src == "none":
        sev = "rot" if any(i["kind"] == "medical" for i in items) or c["site"] in ("care", "food") else "gelb"
        _f(findings, sev,
           "Keine Notstromquelle vorhanden – bei Stromausfall fällt alles sofort aus.",
           "No backup power source – everything fails as soon as the grid goes down.")
    if src != "none" and c["cont_w"] <= 0:
        _f(findings, "gelb", "Dauerleistung der Notstromquelle fehlt – bitte Typenschild ablesen.",
           "Continuous rating of the backup source is missing – please check the rating plate.")
    if src != "none" and c["cont_w"] > 0:
        if cont > RESERVE * c["cont_w"]:
            _f(findings, "rot",
               f"Dauerlast {cont:.0f} W liegt über 80 % der Dauerleistung ({c['cont_w']:.0f} W). Die Quelle läuft heiß oder schaltet ab.",
               f"Continuous load {cont:.0f} W exceeds 80 % of the continuous rating ({c['cont_w']:.0f} W). The source overheats or trips.")
        if staggered_peak > c["peak_w"]:
            n = (biggest or {}).get("de", "Motor")
            ne = (biggest or {}).get("en", "motor")
            _f(findings, "rot",
               f"Anlaufstrom: Beim Start von „{n}“ braucht es kurz ca. {staggered_peak:.0f} W, die Quelle schafft nur {c['peak_w']:.0f} W Spitze. Sie schaltet sofort ab.",
               f"Inrush current: starting “{ne}” briefly needs about {staggered_peak:.0f} W, the source only delivers {c['peak_w']:.0f} W peak. It trips immediately.")
        elif simultaneous_peak > c["peak_w"]:
            _f(findings, "gelb",
               f"Alle Geräte gleichzeitig brauchen beim Anlauf ca. {simultaneous_peak:.0f} W – mehr als die Spitze ({c['peak_w']:.0f} W). Nur nacheinander einschalten (Staffel-Start, je 1 Minute Abstand).",
               f"All devices at once need about {simultaneous_peak:.0f} W at start-up – more than the peak ({c['peak_w']:.0f} W). Switch on one after another (staggered start, 1 minute apart).")
        elif staggered_peak > RESERVE * c["peak_w"]:
            _f(findings, "gelb",
               "Weniger als 20 % Reserve beim Anlauf des größten Motors. Bei Kälte, in der Höhe oder bei einem schlecht gewarteten Aggregat kann es knapp werden.",
               "Less than 20 % reserve when the biggest motor starts. In cold weather, at altitude or with a poorly maintained unit it may fail.")
    if not c["three_phase_source"] and any(i["kind"] == "three_phase" for i in items):
        _f(findings, "rot",
           "Drehstrom-Verbraucher (400 V) an einer einphasigen Quelle (230 V): läuft nicht und kann den Motor beschädigen.",
           "3-phase load (400 V) on a single-phase source (230 V): will not run and can damage the motor.")
    sensitive = [i for i in items if i["kind"] in ("electronic", "medical", "heating")]
    if src == "conventional" and sensitive:
        _f(findings, "rot",
           "Empfindliche Elektronik/Heizungssteuerung an ungeregeltem Generator ohne AVR und ohne reine Sinuswelle: Spannungsspitzen können Steuerplatinen und Medizingeräte zerstören.",
           "Sensitive electronics/boiler control on an unregulated generator without AVR or pure sine wave: voltage spikes can destroy control boards and medical devices.")

    # ---------- GELB
    if portable and any(i["kind"] == "heating" for i in items) and c["feed"] != "socket":
        _f(findings, "gelb",
           "Heizung an mobilem Generator/Powerstation: Diese Geräte haben oft kein geerdetes Netz (IT-Netz). Viele Gas-/Ölheizungen erkennen dann keine Flamme und gehen auf Störung. Elektriker: Erdungsbrücke N–PE im Inselbetrieb bzw. Trenntrafo prüfen lassen.",
           "Boiler on a portable generator/power station: these often supply an ungrounded (IT) system. Many gas/oil boilers then fail to detect the flame and lock out. Have an electrician check an N–PE bond in island mode or an isolation transformer.")

    runtime_h = _runtime(c, cont)
    stock_h = STOCK[c["stock"]][0]
    total_h = None if runtime_h is None else runtime_h + (stock_h if has_gen else 0)
    order, shed = plan(c)
    core_w = sum(i["w"] * i["qty"] for i in order)
    core_rt = _runtime(c, core_w) if shed else runtime_h
    core_total = None if core_rt is None else core_rt + (stock_h if has_gen else 0)

    medical = [i for i in items if i["kind"] == "medical"]
    if medical and src != "none" and (core_total is None or core_total < 8):
        _f(findings, "rot",
           f"Lebenswichtige Medizingeräte, aber Notstrom reicht nur ca. {fmt_h(core_total, 'de')} – unter 8 Stunden: Ersatzakkus, zweite Quelle oder Absprache mit Pflegedienst/Versorger nötig.",
           f"Life-sustaining medical devices, but backup lasts only about {fmt_h(core_total, 'en')} – below 8 hours: spare batteries, a second source or arrangements with the care service/supplier needed.")
    if src != "none":
        if core_total is not None and core_total < 8 and not medical:
            _f(findings, "gelb",
               f"Reichweite (nach Lastabwurf) nur ca. {fmt_h(core_total, 'de')} – unter 8 Stunden. Ein Blackout dauert oft länger.",
               f"Runtime (after load shedding) only about {fmt_h(core_total, 'en')} – less than 8 hours. A blackout often lasts longer.")
        if has_gen and stock_h < 24:
            _f(findings, "gelb",
               "Treibstoff-Vorrat unter 24 Stunden. Tankstellen pumpen ohne Strom nicht.",
               "Fuel reserve below 24 hours. Petrol stations cannot pump without power.")
        if c["last_test"] != "recent":
            _f(findings, "gelb",
               "Kein Lasttest in den letzten 6 Monaten. Nur ein Probelauf mit echten Verbrauchern zeigt, ob es im Ernstfall klappt.",
               "No load test in the last 6 months. Only a trial run with the real devices shows whether it works in an emergency.")
    if any(i["kind"] == "resistive" and i["w"] >= 1000 for i in items):
        _f(findings, "gelb",
           "Heizgeräte wie Wasserkocher oder Kaffeemaschine fressen Tank/Akku leer. Im Notbetrieb abwerfen.",
           "Heaters such as kettles or coffee machines drain fuel/battery fast. Shed them in emergency mode.")

    findings.sort(key=lambda f: {"rot": 0, "gelb": 1}.get(f["sev"], 2))
    sev = {f["sev"] for f in findings}
    ampel = "rot" if "rot" in sev else "gelb" if "gelb" in sev else "gruen"
    if ampel == "gruen":
        _f(findings, "info",
           "Saubere Netztrennung, genug Reserve inkl. Anlaufstrom, sicherer Standort, Vorrat und Lasttest – einsatzbereit. Test alle 6 Monate wiederholen.",
           "Clean grid isolation, enough reserve incl. inrush, safe location, fuel reserve and load test – ready. Repeat the test every 6 months.")

    return {
        "ampel": ampel, "findings": findings, "cfg": c,
        "cont_w": round(cont), "staggered_peak_w": round(staggered_peak),
        "simultaneous_peak_w": round(simultaneous_peak),
        "reserve_pct": None if not c["cont_w"] else round(100 * (1 - cont / c["cont_w"])),
        "runtime_h": None if runtime_h is None else round(runtime_h, 4),
        "total_h": None if total_h is None else round(total_h, 4),
        "core_w": round(core_w), "core_total_h": None if core_total is None else round(core_total, 4),
        "start_order": order, "shed": shed, "measures": measures(c, findings),
    }


def _runtime(c: dict, load_w: float):
    """Stunden aus Tank/Akku bei gegebener Last (ohne Vorrat)."""
    src = c["source"]
    if load_w <= 0 or c["capacity"] <= 0:
        return None
    if src == "powerstation":
        return c["capacity"] * BATTERY_EFF / load_w
    if src in ("inverter", "conventional", "fixed") and c["cont_w"] > 0:
        f = min(1.0, load_w / c["cont_w"])
        lph = c["cont_w"] / 1000 * FUEL_L_PER_KWH * (IDLE_SHARE + (1 - IDLE_SHARE) * f)
        return c["capacity"] / lph
    return None


def plan(c: dict):
    """Einschalt-Reihenfolge (Prioritäten, große Motoren zuerst) und Abwurf-Liste."""
    items = sorted(c["consumers"], key=lambda i: (i["prio"], -i["w"] * i["factor"]))
    budget = RESERVE * c["cont_w"] if c["cont_w"] else 0
    peak = c["peak_w"]
    keep, shed, load = [], [], 0.0
    for i in items:
        w = i["w"] * i["qty"]
        ok = (i["kind"] != "three_phase" or c["three_phase_source"]) and i["prio"] < 5
        ok = ok and load + w <= budget and load + w + i["w"] * (i["factor"] - 1) <= peak
        if ok:
            keep.append(i)
            load += w
        else:
            shed.append(i)
    return keep, shed


COSTS = [  # (Bedingung, sev-Reihenfolge, de, en, Kosten)
    ("socket", 0, "Doppelstecker-Kabel sofort entsorgen; Elektriker: Netzeinspeisedose + manueller 1-0-2-Umschalter",
     "Dispose of the male-to-male cable now; electrician: inlet box + manual 1-0-2 transfer switch", "400–1.200 €"),
    ("indoor", 0, "Generator nach draußen (Abstand 3 m), CO-Melder im Haus", "Move generator outdoors (3 m distance), CO alarm indoors", "25–60 € (CO-Melder)"),
    ("overload", 1, "Lastabwurf-Plan umsetzen; ggf. größere Quelle bzw. Sanftanlauf (Softstarter) für den Kompressor",
     "Apply the load-shedding plan; if needed a larger source or a soft starter for the compressor", "0 € / 80–250 €"),
    ("3phase", 1, "Drehstrom-Anlagen nur mit dreiphasigem Aggregat; Fachbetrieb einbinden", "3-phase systems need a 3-phase generator; involve a contractor", "2.500–8.000 €"),
    ("noavr", 1, "Inverter-Generator mit reiner Sinuswelle oder Aggregat mit AVR", "Inverter generator with pure sine wave or a set with AVR", "700–2.000 €"),
    ("heating", 2, "Elektriker: Erdungsbrücke N–PE für Inselbetrieb / Trenntrafo für die Heizung", "Electrician: N–PE bond for island mode / isolation transformer for the boiler", "80–300 €"),
    ("fuel", 2, "Treibstoff-Vorrat auf 24–72 h (zugelassene Kanister, Rotation alle 6 Monate, Stabilisator)",
     "Fuel reserve for 24–72 h (approved cans, rotate every 6 months, stabiliser)", "30–120 €"),
    ("test", 2, "Probelauf unter echter Last, Ergebnis notieren (halbjährlich)", "Trial run under real load, record the result (every 6 months)", "0 €"),
    ("none", 1, "Notstromquelle passend zur Verbraucherliste beschaffen", "Buy a backup source matching the device list", "600–3.000 €"),
    ("always", 3, "Notfallkarte laminieren und an Sicherungskasten/Generator hängen", "Laminate the emergency card and hang it at the panel/generator", "0–5 €"),
    ("cable", 3, "Mittelfristig: manueller 1-0-2-Umschalter vom Elektriker (statt Kabelsalat)", "Mid-term: manual 1-0-2 transfer switch by an electrician (instead of cable clutter)", "400–1.200 €"),
]


def measures(c: dict, findings: list[dict]) -> list[dict]:
    txt = " ".join(f["de"] for f in findings)
    flags = {
        "socket": c["feed"] == "socket",
        "indoor": "Kohlenmonoxid" in txt,
        "overload": ("Anlaufstrom" in txt or "80 %" in txt or "Staffel" in txt) and not c["softstart"],
        "3phase": "Drehstrom-Verbraucher" in txt,
        "noavr": "ohne AVR" in txt,
        "heating": "Erdungsbrücke" in txt,
        "fuel": "Vorrat unter 24" in txt or "unter 8 Stunden" in txt,
        "test": "Kein Lasttest" in txt,
        "none": c["source"] == "none",
        "always": True,
        "cable": c["feed"] == "cable",
    }
    out = [{"prio": p, "de": de, "en": en, "cost": cost, "free": cost.startswith("0")}
           for key, p, de, en, cost in COSTS if flags.get(key)]
    return sorted(out, key=lambda m: (not m["free"], m["prio"]))


def fmt_h(h, lang="de"):
    if h is None:
        return "–"
    hh, mm = int(h), int(round((h - int(h)) * 60))
    if mm == 60:
        hh, mm = hh + 1, 0
    return f"{hh} Std. {mm} Min." if lang == "de" else f"{hh} h {mm} min"
