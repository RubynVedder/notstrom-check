# Notstrom-Check by Rubyn AI

🇬🇧 [English version](README.en.md)

**Kostenloser Check für Notstromaggregate und Powerstations – für Bäckereien, Metzgereien, Apotheken, Praxen, Pflege-WGs und Privathaushalte.**
Läuft komplett auf dem eigenen Computer: offline, ohne Konto, ohne Cloud, ohne Telemetrie, ohne Zusatzpakete. MIT-Lizenz.

![Notstrom-Check – Ergebnis](docs/ergebnis.png)

⬇️ **Download:** https://github.com/RubynVedder/notstrom-check/releases/latest (Windows: `Notstrom-Check.exe` · Linux/Mac: ZIP)
🎬 **Erklärvideo (DE/EN):** [https://youtu.be/tVi4T8KXhos](https://youtu.be/tVi4T8KXhos)

[![Notstrom-Check Erklärvideo](docs/thumb.png)](https://youtu.be/tVi4T8KXhos)

🌐 **Projektseite:** https://rubynvedder.github.io/notstrom-check/

> ⚠️ Simulations- und Orientierungswerkzeug. Ersetzt keine Prüfung durch eine Elektrofachkraft.

Schwester-Werkzeug zu [Kühl-Check](https://github.com/RubynVedder/kuehl-check) und Fortsetzung von Szenario 2 aus [KRITIS-CRS](https://github.com/RubynVedder/kritis-crs) (*Blackout & Notstrom-Überlast*).

## Welches Problem es löst

Viele kaufen ein Notstromaggregat oder eine Powerstation – und testen es nie unter echter Last. Im Ernstfall passiert dann typischerweise eines davon:

- **Anlaufstrom:** Der Kühlkompressor zieht beim Start kurz das 4- bis 6-Fache – der Generator schaltet sofort ab.
- **Heizung streikt:** Mobile Generatoren liefern oft ein ungeerdetes Netz (IT-Netz). Die Gas-/Ölheizung erkennt keine Flamme und geht auf Störung.
- **„Selbstmörderkabel“:** Einspeisen über eine Steckdose mit Stecker-auf-Stecker-Kabel – Lebensgefahr und Rückspeisung ins öffentliche Netz.
- **Kohlenmonoxid:** Generator in Garage, Keller oder Scheune.

## Was Notstrom-Check macht

1. **Sechs einfache Fragen** (Einsatzort, Notstromquelle mit Dauer-/Spitzenleistung und Tank/Akku, Einspeise-Art, Vorrat & Aufstellort, letzter Lasttest) und eine **Verbraucherliste** mit typischen Werten (Kühltruhe, Heizungspumpe, Drehstrom-Kühlraum, Router/Kasse, Sauerstoffkonzentrator, CPAP, Pflegebett, Wasserkocher …) plus eigene Geräte.
2. **Rechnung:** Dauerlast, Anlaufspitze gestaffelt und „alles gleichzeitig“, Leistungsreserve, Laufzeit aus Tank (mit Leerlaufanteil) bzw. Akku – einmal mit allen Geräten und einmal **im Notbetrieb nach Lastabwurf**.
3. **Ampel – ohne Grau:**
   - **ROT:** Steckdosen-Einspeisung, Generator in geschlossenem Raum, Dauerlast > 80 %, Anlaufspitze > Generator-Spitze, Drehstrom an 1-phasiger Quelle, Elektronik an Generator ohne AVR/Sinus, lebenswichtige Medizingeräte mit unter 8 h Reichweite.
   - **GELB:** nur mit Staffel-Start, Reichweite < 8 h, Vorrat < 24 h, kein Lasttest in 6 Monaten, Heizung braucht Erdungsbrücke, Stromfresser.
   - **GRÜN:** saubere Netztrennung, ≥ 20 % Reserve inkl. Anlauf, sicherer Standort, Vorrat, dokumentierter Lasttest.
4. **1-Klick-Druckpaket** (DE oder EN, im Browser als PDF speicherbar):
   1. Ampel-Bericht & Laufzeit-Prognose
   2. **Notfallkarte** für Sicherungskasten/Generator (A4, zum Laminieren): Einschalt-Reihenfolge, Abwurf-Liste, CO-Regeln
   3. Maßnahmenplan mit groben Kostenspannen (kostenlose Sofortmaßnahmen zuerst)
   4. Anforderungsbrief an den Elektrofachbetrieb
   5. **Lasttest-Protokoll** zum Ausfüllen (halbjährlich)
5. **Export/Import** der Angaben als JSON-Datei.

![Notfallkarte](docs/notfallkarte.png)

## Start

- **Windows:** `Notstrom-Check.exe` aus den Releases starten.
- **Linux/Mac/Windows mit Python 3.9+:** ZIP entpacken, `./start.sh` bzw. `start.bat` – oder `python3 run.py`.
- Ohne Oberfläche: `python3 run.py --cli --config beispiele/baeckerei.json --lang de`

Die Oberfläche läuft nur auf `127.0.0.1`. Berichte landen in `~/Notstrom-Check-Berichte`.

## KRITIS-CRS-Szenario

In `kritis/` liegen zwei Dateien für den Import in [KRITIS-CRS](https://rubynvedder.github.io/kritis-crs/) (Ebenen Energie, Steuerung/Schutz, Prozess):

- `szenario_notstrom_check.json` – **Zustand 1:** Blackout → Generator läuft → Kühlkompressor schaltet bei t+3 Min. zu → Anlaufstrom-Überlast (4,2 kW > 3,5 kW) → Generator aus. Die Kühlware hält noch 4 h auf Puffer.
- `szenario_notstrom_check_stabil.json` – **Zustand 2:** Umschalter 1-0-2, Wasserkocher abgeworfen, Kompressor als erstes großes Gerät, Nachtanken aus Vorrat → Notbetrieb stabil über 12 h.

Beide Dateien wurden mit dem KRITIS-CRS-Rechenkern geprüft. Neu erzeugen: `python3 kritis/build_szenario.py`.

## Annahmen (Richtwerte)

| Wert | Annahme |
|---|---|
| Dauerlast | max. 80 % der Dauerleistung |
| Anlaufstrom | Kompressor/Motor 4–6×, Heizungspumpe ~3×, Elektronik 1× |
| Benzinverbrauch | ca. 0,5 l/kWh bei Nennlast, Leerlaufanteil 30 % |
| Powerstation | 85 % nutzbar (Wechselrichter-Verluste) |

## Selbsttest

`python3 selftest.py` – 26 Prüfungen (Ampel-Regeln, Rechnung, Bericht DE/EN, Escaping, keine externen Adressen, lokaler Server).

---
Ideen, Konzeptionen und Umsetzungen in Zusammenarbeit mit Richel Vedder.

MIT-Lizenz · © 2026 Rubyn AI / R&R Solutions
