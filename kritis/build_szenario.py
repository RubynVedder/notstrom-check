"""Erzeugt die KRITIS-CRS-Szenarien (Ebenen: Energie, Steuerung/Schutz, Prozess).

Vereinfachung: KRITIS-CRS rechnet mit Dauerlasten. Der Kühlkompressor steht deshalb mit seiner
Anlaufspitze (ca. 400 W x 5 = 2 kW) im Modell – genau diese Spitze löst die Überlast aus.
"""
import json
import pathlib

HERE = pathlib.Path(__file__).parent


def node(id, name, sector, **kw):
    n = dict(id=id, name=name, sector=sector, isCoreService=False, status="online", bufferMinutes=0,
             powerDrawKw=0, emergencyPowerDrawKw=0, manualFallbackPossible=False)
    n.update(kw)
    return n


NODES = [
    node("grid", "Netz-Einspeisung (230 V)", "energy", providesCapacityKw=30),
    node("generator", "Inverter-Generator 3 kW / 3,5 kW Spitze", "energy", providesCapacityKw=3.5,
         fuelOrRuntimeLimitMinutes=240, manualFallbackPossible=True,
         manualFallbackNote="Generator draußen neu starten, 2 Min. warmlaufen lassen, Verbraucher einzeln zuschalten.",
         description="6 l Tank, ca. 1,5 l/h bei Volllast"),
    node("switch", "Notstrom-Umschalter 1-0-2 (allpolig)", "it_ot", description="Trennt Hausnetz sicher vom öffentlichen Netz – keine Rückspeisung"),
    node("breaker", "Überlastschutz Generator", "it_ot", description="Schaltet bei Überlast ab – schützt Generator und Verbraucher"),
    node("pos", "Kasse & Router", "it_ot", powerDrawKw=0.13, emergencyPowerDrawKw=0.13),
    node("compressor", "Kühlkompressor (Anlaufspitze ca. 2 kW)", "water", powerDrawKw=0.4, emergencyPowerDrawKw=2.0,
         manualFallbackPossible=True, manualFallbackNote="Erst Wasserkocher/Heizgeräte abwerfen, dann Kompressor als ERSTES großes Gerät zuschalten."),
    node("kettle", "Wasserkocher / Kaffeemaschine", "water", powerDrawKw=2.0, emergencyPowerDrawKw=2.0,
         description="Ohmsche Last – frisst Tank leer, im Notbetrieb abwerfen"),
    node("light", "Beleuchtung Verkaufsraum", "water", powerDrawKw=0.06, emergencyPowerDrawKw=0.06),
    node("coldchain", "Kühlware (Truhen)", "water", bufferMinutes=240, description="Geschlossene Truhe hält ca. 4 Std. ohne Kühlung"),
    node("core", "Notbetrieb Laden: Ware sicher, Kasse läuft", "core_service", isCoreService=True),
]

eid = 0


def edge(s, t, label, **kw):
    global eid
    eid += 1
    e = dict(id=f"n{eid}", source=s, target=t, label=label, dependencyType="hard")
    e.update(kw)
    return e


EDGES = []
for t in ("compressor", "kettle", "light", "pos"):
    EDGES += [edge("grid", t, "Netzstrom", quorumGroup="power", quorumRequired=1, kind="power"),
              edge("generator", t, "Notstrom über Umschalter", quorumGroup="power", quorumRequired=1, kind="power")]
EDGES += [
    edge("switch", "generator", "allpolige Trennung", dependencyType="soft", kind="control"),
    edge("breaker", "generator", "Überlastschutz", dependencyType="soft", kind="control"),
    edge("compressor", "coldchain", "Kälteleistung", kind="process"),
    edge("coldchain", "core", "Ware gekühlt", kind="process"),
    edge("pos", "core", "Kasse / Zahlung", dependencyType="soft", kind="control"),
    edge("light", "core", "Licht", dependencyType="soft", kind="process"),
]


def scenario(name, desc, events):
    return dict(name=name, description=desc, nodes=NODES, edges=EDGES, events=events, horizonMinutes=720, stepMinutes=1)


ev = lambda i, m, n, a, note: dict(id=i, minute=m, nodeId=n, action=a, note=note)  # noqa: E731
BASE = [
    ev("b1", 0, "grid", "fail", "Blackout – Netz fällt aus, Generator wird gestartet"),
    ev("b2", 0, "compressor", "shed", "Kompressor steht noch (Thermostat aus)"),
]

z1 = scenario(
    "Notstrom-Check · Zustand 1: Anlaufstrom-Überlast",
    "Blackout, Generator startet, Wasserkocher läuft schon. Bei t+3 Min. schaltet der Kühlkompressor zu – "
    "Anlaufspitze + Wasserkocher > 3,5 kW: Der Generator schaltet ab, die Kühlkette läuft auf Puffer.",
    BASE + [ev("z1", 3, "compressor", "unshed", "Kompressor schaltet per Thermostat zu – Anlaufstrom")],
)
z2 = scenario(
    "Notstrom-Check · Zustand 2: Lastabwurf + Staffel-Start",
    "Blackout, sauberer Umschalter 1-0-2, Wasserkocher wird abgeworfen. Bei t+3 Min. startet der Kompressor "
    "als erstes großes Gerät – der Generator hält, Notbetrieb läuft stabil über Stunden.",
    BASE + [ev("z0", 0, "kettle", "shed", "Lastabwurf laut Notfallkarte: Wasserkocher aus"),
            ev("z1", 3, "compressor", "unshed", "Kompressor zuschalten (Staffel-Start)"),
            ev("z3", 240, "generator", "refuel", "Nachtanken aus Kanister-Reserve (Motor aus und kalt)"),
            ev("z4", 480, "generator", "refuel", "Zweites Nachtanken – Rotation aus 24-h-Vorrat")],
)
for fn, s in (("szenario_notstrom_check.json", z1), ("szenario_notstrom_check_stabil.json", z2)):
    (HERE / fn).write_text(json.dumps(s, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print("ok")
