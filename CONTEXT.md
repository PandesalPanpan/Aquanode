# AquaNode — Glossary

**AquaNode** — The whole system: a miniature automated aquaponics balancer that monitors water quality and schedules fish feeding to keep fish and plants in balance.

**Bench Prototype** — Every active component (pH, turbidity, temperature sensors, pump, servo) wired to one ESP32 on a breadboard, tested in a cup/jar of water — *not* in the aquarium. Done when: each part works alone → all run in one sketch → readings reach the backend → dashboard shows live data and can command pump/feeder. Calibration is a stretch goal.

**Reading** — One timestamped snapshot of pH, turbidity, and temperature sent by the ESP32.

**Safe Range** — The min/max a Reading should stay within (per metric). Leaving it raises an Alert.

**Alert** — A notice shown on the dashboard when a Reading leaves its Safe Range.

**Settings** — Everything the user can configure from the app: pump on/off durations, feeding times, Feed Portion and how long the Feeder turns for each, Safe Ranges, skip-feed rule on/off. The ESP32 keeps the last Settings it received so it keeps working offline.

**Feed Portion** — How much food one feeding drops: small, medium, or large. The ESP32 turns the size into a servo spin time (continuous-rotation servo) or sweep angle (standard servo); the seconds per portion are tuned from the Dashboard (Settings → Feeder).

**Feeder** — The 3D-printed part that drops food: a food box (hopper) over an Archimedes screw turned by the continuous servo. Adapted from the Aquassist design, minus its Wemos D1 mini box. It holds only the servo; a cable runs to the ESP32, which lives elsewhere.

**Tank** — The aquarium: about 400 × 200 mm, 350–400 mm tall. The Feeder and the Component Box both hang on its glass.

**Component Box** — The small 3D-printed box that holds the electronics. It hangs on the Tank's long glass wall with glass clips (like the Feeder's hook), and it opens through a hinged front door. A small always-on fan moves air through it so damp air from the Tank doesn't settle on the electronics. "Enclosure" in Final Assembly means this box.

**PCB** — The one-sided, home-etched circuit board that the ESP32 and the sensor, servo and relay plugs connect to. It lives in the Component Box. The design is in `pcb/`.

**Command** — A one-off manual action sent from the app: pump on/off, feed now, run a Calibration.

**Calibration** — A correction value the ESP32 measures itself, with the probe in a known sample (e.g. the turbidity probe in clear water). The ESP32 owns it: it saves the value in its own flash and reports it to the Dashboard. The Dashboard shows it and can ask for a new measurement with a Command, but never writes the number. It is not part of Settings.

**Skip-Feed Rule** — If turbidity is outside its Safe Range at feeding time, the scheduled feeding is skipped (overfeeding clouds water). This is what makes AquaNode a *balancer*, not just a monitor.

**Dashboard** — The responsive web app (works on phone and laptop, and can be installed to a phone's Home Screen as an app; there is no separate App Store app) for viewing Readings/Alerts and changing Settings/sending Commands.

**Final Assembly** — Moving the working Bench Prototype into the aquarium with grow trays, enclosure, and PCB. Comes after the Bench Prototype; out of scope for now.

**Transport** — The single layer (one firmware module, one frontend module) that moves Readings, Settings, Commands, and Alerts between ESP32 and Dashboard. The Dashboard uses Firebase Realtime Database. The ESP32 uses MQTT, and the bridge relays messages between MQTT and Realtime Database.

**Setup Mode** — The ESP32 opens its own Wi-Fi network (`AquaNode-Setup`) so a phone can choose which Wi-Fi it should join. It opens only on purpose: when no Wi-Fi is saved, when BOOT is held for 3 s after startup, or from the Serial console (`wifi setup`). Losing Wi-Fi never opens it, so the local schedule keeps running offline.

**Checkpoint** — A moment in the plan where something works for the first time (marked 🎥). Each Checkpoint gets one short clip (what we test → wiring/code → result) and an entry in the Recording Log. Failures and fixes are recorded too.

**Recording Log** — `docs/recording-log.md`: one line per clip (Checkpoint ID, filename, note), used to assemble the tutorial video later.
