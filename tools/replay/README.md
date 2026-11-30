# Replay: a day of AquaNode, from the real firmware

`aquanode_replay.mp4` (~31 s) shows the tank with the Component Box and the Feeder on the glass, animated from
what the **real firmware** did when it ran in Wokwi:

| Video | Comes from (firmware log) |
|---|---|
| 08:00 feed, servo turning for 3.0 s, portion 2 | `[feeder] portion 2: spin 3000 ms`, `[event] fed schedule 08:00` (the schedule fired by itself) |
| Pump ON / OFF, bubbles | `[event] pump_on` / `pump_off` (relay GPIO26) |
| Temperature 29 °C, red alert | `[reading] ... temp 29.00 C`, `[ALERT] tempC=29.00 too high` |
| Water turns cloudy, red alert | `[reading] ... turbidity 2184 NTU`, `[ALERT] turbidityNTU=2184.00 too high` |
| 18:00 feed **skipped**, screw stays still | `[event] feed_skipped turbidity 2183 NTU > 50 at 18:00` (Skip-Feed Rule) |

Real CAD: Component Box + PCB + ESP32 (from `cad/fit-check`), Feeder main body (`cad/feeder`).
**Simplified:** tank, fish, plants, pump, glass clips, the feeder's screw, screw cover and food box (the originals
are 3MF files without an assembly), and the food pellets (the amount is illustrative: real portions are tuned on
the bench). Striped parts are NOT FINAL sizes. Video time is compressed; the servo spin keeps its real 3.0 s.

## Rebuild

```
cd firmware
wokwi-cli . --scenario wokwi/day_am.test.yaml --serial-log-file wokwi/day_am.log --timeout 290000
wokwi-cli . --scenario wokwi/day_pm.test.yaml --serial-log-file wokwi/day_pm.log --timeout 290000
cd ..
python tools/replay/parse_log.py                                             # logs -> timeline.json
Y:\Applications\FreeCAD\bin\freecadcmd.exe tools\replay\export_meshes.py      # feeder mesh
Y:\Applications\Blender\blender.exe -b -P tools\replay\scene.py               # frames (~10 min)
python tools/replay/hud.py                                                   # overlay + MP4 (ffmpeg)
```

The Wokwi free plan stops a run after 5 minutes, so the day is split into a morning and an evening run.
