"""Druckfertiges Paket (HTML, im Browser als PDF speicherbar), DE/EN."""
from __future__ import annotations

import datetime
import html

from . import VERSION
from .engine import FEEDS, KIND_LABEL, LOCATIONS, SITES, SOURCES, STOCK, TESTS, fmt_h

T = {
    "title": ("Notstrom-Check – Bericht", "Backup Power Check – Report"),
    "disclaimer": ("Simulations- und Orientierungswerkzeug. Anlaufströme sind Pauschalwerte je Gerätetyp (Motor/Kompressor ×5, Heizung ×3, Medizin ×2); Inverter-Geräte und Sanftanlauf liegen oft deutlich darunter – Typenschild oder Messung gehen vor. Ersetzt keine Prüfung durch eine Elektrofachkraft.",
                   "Simulation and orientation tool. Inrush currents are flat values per device type (motor/compressor ×5, heating ×3, medical ×2); inverter devices and soft starters are often much lower – rating plate or measurement take precedence. Does not replace an inspection by a qualified electrician."),
    "ampel": {"rot": ("ROT – fällt im Ernstfall aus oder Lebensgefahr", "RED – fails in an emergency or danger to life"),
              "gelb": ("GELB – läuft nur mit Lastabwurf und Regeln", "YELLOW – works only with load shedding and rules"),
              "gruen": ("GRÜN – einsatzbereit", "GREEN – ready")},
    "s1": ("1. Ampel-Bericht & Laufzeit", "1. Traffic-light report & runtime"),
    "s2": ("2. Notfallkarte", "2. Emergency card"),
    "s3": ("3. Maßnahmenplan", "3. Action plan"),
    "s4": ("4. Brief an den Elektrofachbetrieb", "4. Letter to the electrical contractor"),
    "s5": ("5. Lasttest-Protokoll", "5. Load test record"),
}


def _t(key, lang):
    return T[key][0 if lang == "de" else 1]


def _o(table, key, lang):
    return table[key][0 if lang == "de" else 1]


def _e(s):
    return html.escape(str(s))


CSS = """
body{font-family:system-ui,Segoe UI,Arial,sans-serif;font-size:15px;color:#111;max-width:860px;margin:24px auto;padding:0 16px;line-height:1.45}
h1{font-size:26px;margin:0}h2{font-size:21px;border-bottom:2px solid #111;padding-bottom:4px;margin-top:28px}
.amp{padding:14px 18px;border-radius:10px;font-weight:700;font-size:20px;color:#fff;margin:14px 0}
.rot{background:#b3261e}.gelb{background:#e0a100;color:#111}.gruen{background:#1e7d32}
.f{padding:8px 12px;border-left:6px solid #888;margin:6px 0;background:#f5f5f5}
.f.rot{border-color:#b3261e;background:#fdecea;color:#111}.f.gelb{border-color:#e0a100;background:#fff8e1;color:#111}.f.info{border-color:#1e7d32;background:#e8f5e9;color:#111}
table{border-collapse:collapse;width:100%;margin:8px 0}td,th{border:1px solid #999;padding:6px 8px;text-align:left;vertical-align:top}th{background:#eee}
.card{border:4px solid #111;padding:18px 22px;font-size:20px}.card h3{font-size:24px;margin:10px 0 6px}
.card ol li{margin:6px 0}.co{background:#b3261e;color:#fff;padding:12px 16px;font-size:22px;font-weight:700;border-radius:8px}
.kpi{display:flex;gap:12px;flex-wrap:wrap}.kpi div{flex:1;min-width:150px;border:1px solid #999;border-radius:8px;padding:10px}.kpi b{font-size:22px;display:block}
.small{font-size:12px;color:#444}.brand{display:flex;justify-content:space-between;align-items:baseline}
.page{page-break-before:always}.line{border-bottom:1px solid #555;height:26px}
@media print{body{margin:0;max-width:none}.noprint{display:none}}
"""


def build_report(res: dict, lang: str = "de", business: str = "") -> str:
    lang = "en" if lang == "en" else "de"
    c = res["cfg"]
    L = lambda de, en: de if lang == "de" else en  # noqa: E731
    now = datetime.datetime.now()
    date = now.strftime("%d.%m.%Y") if lang == "de" else now.strftime("%Y-%m-%d")
    biz = _e(business) or L("Ihr Standort", "Your site")
    p = []
    a = p.append
    a(f"<!DOCTYPE html><html lang='{lang}'><head><meta charset='utf-8'><title>{_t('title', lang)}</title><style>{CSS}</style></head><body>")
    a(f"<div class='brand'><h1>{_t('title', lang)}</h1><span class='small'>Notstrom-Check {VERSION} · by Rubyn AI · MIT</span></div>")
    a(f"<p>{biz} · {date}</p><p class='small'><b>{_t('disclaimer', lang)}</b></p>")
    a("<p class='noprint'><button onclick='print()' style='font-size:18px;padding:8px 16px'>" + L("Drucken / als PDF speichern", "Print / save as PDF") + "</button></p>")

    # 1 Bericht
    a(f"<h2>{_t('s1', lang)}</h2>")
    a(f"<div class='amp {res['ampel']}'>{_e(T['ampel'][res['ampel']][0 if lang == 'de' else 1])}</div>")
    tot = res["total_h"]
    a("<div class='kpi'>")
    a(f"<div>{L('Dauerlast', 'Continuous load')}<b>{res['cont_w']} W</b>{L('von', 'of')} {c['cont_w']:.0f} W</div>")
    a(f"<div>{L('Anlaufspitze (gestaffelt)', 'Start-up peak (staggered)')}<b>{res['staggered_peak_w']} W</b>{L('Spitze Quelle', 'source peak')} {c['peak_w']:.0f} W</div>")
    a(f"<div>{L('Alles gleichzeitig', 'All at once')}<b>{res['simultaneous_peak_w']} W</b></div>")
    a(f"<div>{L('Reichweite inkl. Vorrat', 'Runtime incl. reserve')}<b>{fmt_h(tot, lang)}</b>{L('Tank/Akku allein', 'tank/battery only')}: {fmt_h(res['runtime_h'], lang)}</div>")
    a(f"<div>{L('Notbetrieb nach Lastabwurf', 'Emergency mode after shedding')}<b>{fmt_h(res['core_total_h'], lang)}</b>{res['core_w']} W</div>")
    a("</div>")
    for f in res["findings"]:
        a(f"<div class='f {f['sev']}'>{_e(f[lang])}</div>")
    a(f"<p><b>{L('Ihre Angaben', 'Your input')}:</b> {_e(_o(SITES, c['site'], lang))} · {_e(_o(SOURCES, c['source'], lang))} · "
      f"{_e(_o(FEEDS, c['feed'], lang))} · {_e(_o(LOCATIONS, c['location'], lang))} · {L('Vorrat', 'Reserve')}: {_e(STOCK[c['stock']][1 if lang == 'de' else 2])} · "
      f"{L('Lasttest', 'Load test')}: {_e(_o(TESTS, c['last_test'], lang))}"
      f"{L(' · Sanftanlauf an Kompressoren', ' · soft starter on compressors') if c['softstart'] else ''}</p>")
    a(f"<table><tr><th>{L('Verbraucher', 'Device')}</th><th>{L('Art', 'Type')}</th><th>W</th><th>{L('Anzahl', 'Qty')}</th><th>{L('Anlauf ca.', 'Start approx.')}</th></tr>")
    for i in c["consumers"]:
        a(f"<tr><td>{_e(i[lang])}</td><td>{_e(KIND_LABEL[i['kind']][0 if lang == 'de' else 1])}</td><td>{i['w']:.0f}</td><td>{i['qty']}</td><td>{i['w'] * i['factor']:.0f} W</td></tr>")
    a("</table>")
    hogs = [i for i in c["consumers"] if i["kind"] == "resistive" and i["w"] >= 1000]
    if hogs:
        a("<p><b>" + L("Versteckte Stromfresser", "Hidden power hogs") + ":</b> " + ", ".join(_e(i[lang]) for i in hogs) + "</p>")

    # 2 Notfallkarte
    a(f"<div class='page'></div><h2>{_t('s2', lang)}</h2><div class='card'>")
    a(f"<div class='co'>⚠ {L('GENERATOR NUR IM FREIEN – KOHLENMONOXID IST TÖDLICH', 'GENERATOR OUTDOORS ONLY – CARBON MONOXIDE KILLS')}</div>")
    a(f"<h3>{L('Einschalt-Reihenfolge', 'Switch-on order')}</h3><ol>")
    a(f"<li>{L('Alle Verbraucher ausschalten / ausstecken.', 'Switch off / unplug all devices.')}</li>")
    if c["feed"] in ("switch", "ats"):
        a(f"<li>{L('Umschalter auf 0 (AUS), dann Generator starten.', 'Transfer switch to 0 (OFF), then start the generator.')}</li>")
    else:
        a(f"<li>{L('Generator draußen starten.', 'Start the generator outdoors.')}</li>")
    a(f"<li>{L('2 Minuten warmlaufen lassen.', 'Let it warm up for 2 minutes.')}</li>")
    if c["feed"] in ("switch", "ats"):
        a(f"<li>{L('Umschalter auf 2 (NOTSTROM).', 'Transfer switch to 2 (GENERATOR).')}</li>")
    for i in res["start_order"]:
        qty = f"{i['qty']}× " if i["qty"] > 1 else ""
        each = L(" (einzeln nacheinander)", " (one at a time)") if i["qty"] > 1 and i["factor"] > 1 else ""
        a(f"<li>{qty}{_e(i[lang])}{each} {L('einschalten – 1 Minute warten', 'on – wait 1 minute')}</li>")
    a("</ol>")
    a(f"<h3>{L('Sofort abwerfen / aus lassen', 'Shed immediately / keep off')}</h3><ul>")
    for i in res["shed"] or []:
        a(f"<li>{_e(i[lang])}</li>")
    if not res["shed"]:
        a(f"<li>{L('Nichts – trotzdem keine neuen Geräte zuschalten.', 'Nothing – but do not add other devices.')}</li>")
    a("</ul>")
    a(f"<h3>{L('Sicherheitsregeln', 'Safety rules')}</h3><ul>")
    a(f"<li>{L('Nie über eine Steckdose ins Hausnetz einspeisen.', 'Never back-feed through a wall socket.')}</li>")
    a(f"<li>{L('Nur bei abgestelltem, kaltem Motor tanken.', 'Refuel only with the engine off and cool.')}</li>")
    a(f"<li>{L('Kopfschmerz, Schwindel, Übelkeit = CO! Sofort raus an die frische Luft, 112.', 'Headache, dizziness, nausea = CO! Get to fresh air, call emergency services.')}</li>")
    if c["feed"] in ("switch", "ats"):
        a(f"<li>{L('Strom zurück: erst Verbraucher aus, dann Umschalter auf 1 (NETZ), dann Generator aus.', 'Power back: devices off, switch to 1 (GRID), then generator off.')}</li>")
    else:
        a(f"<li>{L('Strom zurück: Verbraucher aus, vom Generator abstecken, wieder in die Wandsteckdose, dann Generator aus.', 'Power back: devices off, unplug from the generator, back into the wall socket, then generator off.')}</li>")
    a("</ul></div>")

    # 3 Maßnahmen
    a(f"<div class='page'></div><h2>{_t('s3', lang)}</h2><table><tr><th>#</th><th>{L('Maßnahme', 'Action')}</th><th>{L('Kosten ca.', 'Cost approx.')}</th></tr>")
    for n, m in enumerate(res["measures"], 1):
        tag = L("sofort, kostenlos", "now, free") if m["free"] else L("Nachrüstung", "upgrade")
        a(f"<tr><td>{n}</td><td>{_e(m[lang])}<br><span class='small'>{tag}</span></td><td>{_e(m['cost'])}</td></tr>")
    a(f"</table><p class='small'>{L('Kostenspannen: grobe Richtwerte 2026 inkl. Montage, regional verschieden.', 'Cost ranges: rough 2026 guide values incl. installation, vary by region.')}</p>")

    # 4 Brief
    a(f"<div class='page'></div><h2>{_t('s4', lang)}</h2>")
    a(f"<p>{biz}<br>{date}</p><p><b>{L('Betreff: Prüfung und Nachrüstung Notstrom-Einspeisung', 'Subject: Inspection and upgrade of backup power connection')}</b></p>")
    a(f"<p>{L('Sehr geehrte Damen und Herren,', 'Dear Sir or Madam,')}</p>")
    a(f"<p>{L('wir betreiben bzw. planen folgende Notstromquelle', 'we operate or plan the following backup source')}: {_e(_o(SOURCES, c['source'], lang))}, "
      f"{c['cont_w']:.0f} W {L('Dauer', 'continuous')} / {c['peak_w']:.0f} W {L('Spitze', 'peak')}. "
      f"{L('Derzeitige Einspeisung', 'Current connection')}: {_e(_o(FEEDS, c['feed'], lang))}. {L('Wir bitten um Angebot und Prüfung zu:', 'Please inspect and quote for:')}</p><ol>")
    a(f"<li>{L('Allpolige Netztrennung: manueller Notstrom-Umschalter (1-0-2) bzw. Netzumschaltung mit Einspeisedose, Rückspeisung ins Netz ausgeschlossen.', 'All-pole grid isolation: manual 1-0-2 transfer switch or transfer unit with inlet box, no back-feed to the grid.')}</li>")
    a(f"<li>{L('Erdung im Inselbetrieb: N–PE-Brücke / TN-S-Bildung bzw. Trenntrafo, damit Heizungssteuerung und FI-Schutz funktionieren.', 'Earthing in island mode: N–PE bond / TN-S formation or isolation transformer so boiler control and RCD protection work.')}</li>")
    a(f"<li>{L('Kennzeichnung der Notstrom-Stromkreise im Verteiler.', 'Labelling of backup circuits in the distribution board.')}</li>")
    if any(i["kind"] == "three_phase" for i in c["consumers"]):
        a(f"<li>{L('Drehstrom-Verbraucher: Konzept für dreiphasige Notversorgung.', '3-phase loads: concept for 3-phase backup supply.')}</li>")
    if any(i["factor"] >= 4 for i in c["consumers"]):
        a(f"<li>{L('Anlaufstrom der Kompressoren: Sanftanlauf (Softstarter) prüfen.', 'Compressor inrush: check soft starters.')}</li>")
    a(f"<li>{L('Gemeinsamer Probelauf unter Last mit Protokoll.', 'Joint load test with record.')}</li></ol>")
    a(f"<p>{L('Unsere Verbraucherliste liegt bei.', 'Our device list is attached.')}</p><p>{L('Mit freundlichen Grüßen', 'Kind regards')}</p><br><p>__________________________</p>")

    # 5 Protokoll
    a(f"<div class='page'></div><h2>{_t('s5', lang)}</h2>")
    a(f"<p>{L('Halbjährlich ausfüllen. Generator draußen, echte Verbraucher in der Reihenfolge der Notfallkarte zuschalten, 60 Minuten laufen lassen.', 'Fill in every 6 months. Generator outdoors, switch on the real devices in the emergency-card order, run for 60 minutes.')}</p>")
    a(f"<table><tr><th>{L('Datum', 'Date')}</th><th>{L('Dauer', 'Duration')}</th><th>{L('Alle Geräte liefen?', 'All devices ran?')}</th><th>{L('Abschaltung/Fehler', 'Trip/fault')}</th><th>{L('Treibstoff verbraucht', 'Fuel used')}</th><th>{L('Unterschrift', 'Signature')}</th></tr>")
    for _ in range(8):
        a("<tr>" + "<td class='line'></td>" * 6 + "</tr>")
    a("</table>")
    a(f"<p class='small'>Notstrom-Check by Rubyn AI · {_t('disclaimer', lang)}<br>"
      f"{L('Ideen, Konzeptionen und Umsetzungen in Zusammenarbeit mit Richel Vedder.', 'Ideas, concepts and implementations in collaboration with Richel Vedder.')}</p>")
    a("</body></html>")
    return "".join(p)
