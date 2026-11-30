"""Turns the Wokwi run logs into the replay timeline (timeline.json).

Input:  firmware/wokwi/day_am.log, day_pm.log (made by the day_am / day_pm Wokwi scenarios: real firmware).
Output: tools/replay/timeline.json: the beats of the video, in the order the firmware did them, with the
        firmware's own numbers (readings, feed portion, spin time, alert values, skip reason).
Video time is compressed (a whole day in ~30 s); the feeder spin keeps its real duration.
Run: python tools/replay/parse_log.py
"""
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
LOGS = os.path.join(ROOT, "firmware", "wokwi")

READ = re.compile(r"\[reading\] pH ([\d.]+) \(([\d.]+) V\) \| temp ([\d.]+) C \| turbidity (\d+) NTU \(([\d.]+) V\) \| pump (\w+)")
FEED = re.compile(r"\[feeder\] portion (\d): spin (\d+) ms")
EVENT = re.compile(r"\[event\] (\w+) ?([^\[\n]*)")
ALERT = re.compile(r"\[ALERT\] (\w+)=([\d.]+) too (\w+)")
SAFE = {"ph": (6.8, 7.6), "tempC": (22.0, 28.0), "turbidityNTU": (None, 50.0)}   # firmware defaults (model.h)


def lines(name):
    with open(os.path.join(LOGS, name), encoding="utf-8", errors="replace") as f:
        # the firmware sometimes prints two messages on one line; split them apart again
        return [p for ln in f for p in re.split(r"(?=\[(?:reading|event|ALERT|feeder|pump|time)\])", ln) if p.strip()]


def first(regex, ls, after=0):
    for i in range(after, len(ls)):
        m = regex.search(ls[i])
        if m:
            return i, m
    raise ValueError(f"not in log: {regex.pattern}")


def reading(m):
    return {"ph": float(m[1]), "temp": float(m[3]), "ntu": int(m[4]), "pump": m[6].upper() == "ON"}


am, pm = lines("day_am.log"), lines("day_pm.log")
i, m = first(READ, am)
r0 = reading(m)
i, f = first(FEED, am, i)
portion, spin_ms = int(f[1]), int(f[2])
i, e = first(EVENT, am, i)
assert e[1] == "fed", e[0]
fed_reason = e[2].strip()
i, _ = first(re.compile(r"\[event\] pump_on"), am, i)
j, a_t = first(ALERT, am, i)
_, m = first(READ, am, i)
r_pump = reading(m)
k, m = first(re.compile(r"temp 29"), am, i)
r_hot = reading(READ.search(am[k]))
_, _ = first(re.compile(r"\[event\] pump_off"), am, j)
r_cloudy = None
for ln in pm:
    mm = READ.search(ln)
    if mm and int(mm[4]) > 50:
        r_cloudy = reading(mm)
        break
_, a_n = first(re.compile(r"\[ALERT\] turbidityNTU=([\d.]+)"), pm)
_, sk = first(re.compile(r"\[event\] feed_skipped (.*)"), pm)
skip_reason = sk[1].strip()

beats = []
t = 0.0


def beat(kind, dur, clock, r, banner, alert=None, **kw):
    global t
    beats.append({"kind": kind, "t": round(t, 2), "dur": dur, "clock": clock, "reading": r, "banner": banner,
                  "alert": alert, **kw})
    t += dur


beat("intro", 3.5, "07:59", r0, "Replay of the real AquaNode firmware, run in Wokwi")
beat("feed", max(4.5, spin_ms / 1000 + 1.5), "08:00", r0,
     f"08:00 scheduled feed: portion {portion}, servo turns the screw {spin_ms / 1000:.1f} s",
     spin_s=spin_ms / 1000)
beat("pump_on", 4.0, "08:00", dict(r_pump, pump=True), "Pump ON  (relay IN = GPIO26 pulled LOW)")
beat("hot", 3.5, "08:00", dict(r_hot, pump=True), f"Water warms to {r_hot['temp']:.1f} °C",
     alert=f"ALERT: temperature {float(a_t[2]):.1f} °C too {a_t[3]} (safe {SAFE['tempC'][0]:g}-{SAFE['tempC'][1]:g} °C)")
beat("pump_off", 3.0, "08:00", dict(r_hot, pump=False), "Pump OFF  (GPIO26 released, relay off)")
beat("cloudy", 4.5, "17:59", r_cloudy, "Evening: the water turns cloudy",
     alert=f"ALERT: turbidity {float(a_n[1]):.0f} NTU too high (safe up to {SAFE['turbidityNTU'][1]:g} NTU)")
beat("skip", 5.0, "18:00", r_cloudy, "18:00 feed SKIPPED by the Skip-Feed Rule: " + skip_reason,
     alert=f"ALERT: turbidity {float(a_n[1]):.0f} NTU too high (safe up to {SAFE['turbidityNTU'][1]:g} NTU)")
beat("outro", 3.0, "18:00", r_cloudy, "Same code that runs on the ESP32: firmware/src")

out = {"fps": 24, "duration": round(t, 2), "safe": SAFE, "beats": beats,
       "source": "firmware/wokwi/day_am.log + day_pm.log (Wokwi scenarios day_am / day_pm)"}
with open(os.path.join(HERE, "timeline.json"), "w", encoding="utf-8") as fh:
    json.dump(out, fh, indent=1)
for b in beats:
    print(f"{b['t']:5.1f}s {b['clock']} {b['kind']:8s} {b['banner']}" + (f" | {b['alert']}" if b["alert"] else ""))
