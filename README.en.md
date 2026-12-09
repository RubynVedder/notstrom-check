# Backup Power Check by Rubyn AI

🇩🇪 [Deutsche Version](README.md)

**Free check for backup generators and power stations – for bakeries, butchers, pharmacies, practices, care homes and private households.**
Runs entirely on your own computer: offline, no account, no cloud, no telemetry, no extra packages. MIT licence.

![Backup Power Check – result](docs/result_en.png)

⬇️ **Download:** https://github.com/RubynVedder/notstrom-check/releases/latest (Windows: `Notstrom-Check.exe` · Linux/Mac: ZIP)
🎬 **Explainer video (DE/EN):** [https://youtu.be/tVi4T8KXhos](https://youtu.be/tVi4T8KXhos)

[![Backup Power Check explainer video](docs/thumb.png)](https://youtu.be/tVi4T8KXhos)

🌐 **Project page:** https://rubynvedder.github.io/notstrom-check/

> ⚠️ Simulation and orientation tool. Does not replace an inspection by a qualified electrician.

Sister tool of [Kühl-Check](https://github.com/RubynVedder/kuehl-check) and a follow-up to scenario 2 of [KRITIS-CRS](https://github.com/RubynVedder/kritis-crs) (*blackout & backup overload*).

## The problem

Many people buy a generator or power station – and never test it under real load. In an emergency, one of these usually happens:

- **Inrush current:** the fridge compressor briefly draws 4–6× its rating – the generator trips at once.
- **Boiler locks out:** portable generators often supply an ungrounded (IT) system, so gas/oil boilers fail to detect the flame.
- **“Suicide cord”:** back-feeding through a wall socket with a male-to-male cable – lethal, and it feeds back into the public grid.
- **Carbon monoxide:** generator in a garage, cellar or barn.

## What it does

1. **Six simple questions** plus a **device list** with typical values and custom devices.
2. **Calculation:** continuous load, staggered and simultaneous start-up peak, reserve, runtime from fuel (with idle share) or battery – for all devices and **in emergency mode after load shedding**.
3. **Traffic light – no grey:** RED / YELLOW / GREEN with clear reasons.
4. **One-click print pack** (German or English, save as PDF): report & runtime, laminated **emergency card** (switch-on order, shedding list, CO rules), action plan with cost ranges, letter to the electrician, **load test record**.
5. **Export/import** as a JSON file.

## Start

- **Windows:** run `Notstrom-Check.exe` from the releases.
- **Python 3.9+:** unzip, `./start.sh` or `start.bat` – or `python3 run.py`. CLI: `python3 run.py --cli --config beispiele/baeckerei.json --lang en`

The UI only listens on `127.0.0.1`.

## KRITIS-CRS scenario

`kritis/szenario_notstrom_check.json` (state 1: inrush overload trips the generator at t+3 min) and `kritis/szenario_notstrom_check_stabil.json` (state 2: load shedding + staggered start → stable for 12 h). Both verified with the KRITIS-CRS engine.

## Self-test

`python3 selftest.py` – 26 checks.

---
Ideas, concepts and implementations in collaboration with Richel Vedder.

MIT licence · © 2026 Rubyn AI / R&R Solutions
