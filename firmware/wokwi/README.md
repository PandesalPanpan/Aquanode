# Wokwi simulation

Runs the real AquaNode firmware on a simulated ESP32, wired like the PCB.
Files: `firmware/diagram.json` (the circuit, **generated** by `make_diagram.py`: edit that, then run `python firmware/wokwi/make_diagram.py`) and `firmware/wokwi.toml` (which firmware to load).
Layout follows the PCB: ESP32 turned sideways with its GPIO pins on top, parts in the PCB's order above it, a black GND line and a red 3.3V line between them.

| Part in the simulation | Stands for | Pin |
|---|---|---|
| DS18B20 (click it to change the temperature) | temperature probe, on 3.3V | GPIO25 |
| Slider "pH" | pH module output **after** the 10k/20k divider (0–3.3 V at the pin) | GPIO35 |
| Slider "Turbidity" | turbidity module output **after** the divider | GPIO34 |
| Relay module, `pnp` = active-LOW, VCC on 3.3V, 10k pull-up on IN | the real relay module (open-drain GPIO, Start = LOW). Its green LED on = pump ON. Without the pull-up the relay sticks ON after Stop, same as on the bench | GPIO26 |
| Servo | Feeder servo. Wokwi's servo only shows an angle: a feed = the horn moves, then returns | GPIO13 |

Slider starting values: pH 460 ≈ pH 6.9 (Wokwi's ESP32 ADC reads ~13% high, so this is lower than the math says). Turbidity 868 ≈ clear water.

## Run it

1. Build: `pio run -e wokwi` (in `firmware/`). This build joins the simulator's `Wokwi-GUEST` Wi-Fi and keeps the cloud **off**, so it never mixes fake data into the real `bench-01` history. To try the broker anyway, add `-D AQUANODE_WOKWI_CLOUD=1` to `[env:wokwi]`.
2. **Watch it (VS Code):** install the "Wokwi Simulator" extension, open the `firmware` folder, press F1 → "Wokwi: Start Simulator". The first time it asks you to sign in for a free license.
3. **From the terminal / Claude:** set `WOKWI_CLI_TOKEN` (create one at wokwi.com/dashboard/ci), then
   `Y:\Applications\Wokwi\wokwi-cli.exe . --timeout 30000`
   `wokwi-cli mcp` starts an MCP server so Claude can drive the simulation.
4. **Automatic test:** `wokwi-cli . --scenario wokwi/smoke.test.yaml --timeout 60000` boots the board, checks the relay pin for `pump on` / `pump off`, feeds once, and changes the temperature live. Passed 2026-11-29.

5. **Calibration:** `wokwi-cli . --scenario wokwi/calibration.test.yaml --timeout 60000` calibrates turbidity in "clear water", fits pH from two buffers on the pH slider, and checks that bad measurements are refused and resets work. Passed 2026-11-30.

6. **A day, for the video replay:** `day_am.test.yaml` (08:00 feed fires by itself, pump, warm water) and `day_pm.test.yaml` (cloudy water, 18:00 feed skipped). Their logs drive `tools/replay/` (Blender video).

The Serial console works as on the bench: `read`, `pump on`, `pump off`, `feed 1`, `cal`, `cal turbidity`, `cal ph 6.86`, `cal reset`, `help`.

What it can't show: real analog effects (wrong dividers, noise, brown-outs). Those are checked in KiCad (`pcb/`).
