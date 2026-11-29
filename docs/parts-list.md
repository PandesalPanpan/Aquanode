# Bench Prototype — Parts List

Everything needed on the table to build the Bench Prototype with our exact modules.
✅ = we already have it · 🛒 = get before build day · ⭐ = optional/stretch · 🚚 = arriving.
Small parts (sections 2–4) are being bought by Carl.

## 1. Main parts (already bought)

| ✓ | Part | Notes for build day |
|---|---|---|
| ✅ | ESP32 DevKit (WROOM-32) | Powered from the laptop USB during the bench test |
| ✅ | DS18B20 waterproof probe + module | Power the module from **3.3V**, not 5V (its pull-up would put 5V on the ESP32 pin). The module already has the 4.7kΩ pull-up resistor |
| 🚚 | SGD90-360 servo (continuous rotation) | Delivery expected on build day; T7 waits for it. Runs from the **external 5V**, not the ESP32 |
| ✅ | 5V waterproof mini pump + tubes | Switched by the relay; must always be **under water** when running |
| ✅ | DIYMore pH probe + module (PH-4502C type) | 5V; use the **PO** pin; output goes through a divider |
| ✅ | Turbidity probe + module (B0G4MDZW62) | 5V; analog output goes through a divider; if the board has an A/D switch, set it to **A** |
| ✅ | 3.3V–5V relay module (Carl brings) | **VCC = ESP32 3.3V** (not 5V), IN = GPIO26. On 5V the relay LED only dimmed when the pump was stopped |
| 🛒 | **"4010" DC fan, 40 × 40 × 10 mm, 12 V**, 2-wire, for the Component Box (decided 2026-11-29). Not the 120 × 120 × 25 mm (12025) fan from the group chat: it does not fit the box | Final Assembly only. Always on: plugs into the PCB's 12 V fan header, no GPIO. Moves damp air out of the box |
| 🚚 | Buck converter: LM2596 module with voltmeter display (about 66 × 36 × 20 mm, IN/OUT screw terminals, 4 × M3 holes) | Final Assembly: **screwed to the Component Box beside the PCB**, not on it. 12 V in, set to 5.0 V out before connecting anything. Carl's current one looks burnt at IN−: test only, a replacement is coming |

## 2. Power

| ✓ | Item | Qty | Why |
|---|---|---|---|
| 🛒 | **Power bank**, 2 USB ports, **2A or more** per port; ideally has a low-current / "always on" mode | 1 | The 5V supply for the pump, servo and the pH/turbidity modules. No cutting or soldering |
| 🛒 | **USB-A male to screw-terminal / pin breakout** (or "USB to Dupont" 5V cable) | 1 | Plugs into the power bank and brings 5V + GND to the breadboard rails, with no cutting |
| 🛒 | **DC barrel connector, FEMALE, with screw terminals** (sold as "DC power balun" for CCTV, 5.5 × 2.1 mm) | 2 | Carl's pick for the wall adapter's round plug. Plug the adapter in and screw two wires into + and −, with no soldering. Check with the multimeter that + really is positive before connecting. Replaces the USB breakout once a wall adapter is used, including on the bench |
| 🛒 | Electrolytic capacitor **470–1000µF, 16V or more** | 1–2 | Across the 5V rail, so the servo/pump starting doesn't reset the ESP32 |
| 🛒 | Diode **1N4007** (or 1N4001–1N5819) | 1 | Across the pump's terminals, stripe toward +, to absorb the motor's voltage spikes |
| 🛒 | Data-capable micro-USB / USB-C cable (match your ESP32) | 1 | Some cables are charge-only and the board won't show up |

## 3. Resistors

| ✓ | Item | Qty | Why |
|---|---|---|---|
| 🛒 | **10kΩ** | 2 | Top resistor of each divider (pH, turbidity) |
| 🛒 | **20kΩ** (or 2 more 10kΩ in series per divider) | 2 | Bottom resistor of each divider |
| ⭐ | 4.7kΩ | 1 | Only if the DS18B20 module turns out **not** to have its own pull-up (spare) |

Divider wiring, one per sensor: **module out → 10kΩ → ESP32 pin → 20kΩ → GND**. Other values are fine if the bottom resistor is about 2× the top one; update `R_TOP`/`R_BOTTOM` in `firmware/include/config.h`.

## 4. Wiring and tools

| ✓ | Item | Qty |
|---|---|---|
| 🛒 | Full-size breadboard (830 points) — the ESP32 is wide; two breadboards side by side also works | 1–2 |
| 🛒 | Jumper wires: male-male, male-female, female-female (about 20 each) | 1 set |
| 🛒 | Multimeter (checking module output voltages and the 5V rail) | 1 |
| 🛒 | Small screwdriver (pots on the pH and turbidity boards, relay screw terminals) | 1 |
| 🛒 | Electrical tape or heat-shrink (cover exposed joints near water) | 1 |
| ⭐ | Alligator clip leads | a few |

## 5. Feeder mechanism (3D printed)

| ✓ | Item | Why |
|---|---|---|
| 🛒 | 3D-printed feeder: files and print list in [`cad/feeder/`](../cad/feeder/README.md) (Aquassist design, Wemos box removed) | Not needed for the T7 spin test; the servo can be tested bare. Measure the glass and servo horn before printing |
| 🛒 | Fish food (flakes or small pellets) | Testing the Feed Portion sizes |

Note for whoever designs the print: the servo **spins continuously** and a portion is a spin **time**, so a rotating disc with a hole, a paddle wheel or an auger works. A flap that swings to an angle and back does not. Body is SG90 size (about 23 × 12.5 × 22 mm, mounting tabs 32 mm across); check the horn that comes with the servo before printing.

## 6. Water tests and calibration

| ✓ | Item | Why |
|---|---|---|
| 🛒 | 3–4 cups/jars | Clean water, tap water, cloudy water, pump container |
| 🛒 | Vinegar, baking soda | Moves pH down / up for the demo |
| 🛒 | Milk or a little soil | Makes water cloudy (Skip-Feed Rule demo, T12) |
| 🛒 | Warm and cold water | Shows the temperature changing |
| — | ~~pH buffer powder~~ | Skipped: team decision. pH will be uncalibrated (good for showing up/down changes, not exact values). See note below |
| ✅ | pH probe storage cap (keep it wet) | A dried-out probe gives wrong readings |

**About pH buffers:** "non-refillable" describes the probe (sealed gel inside, nothing to top up). Buffer solutions are for **calibration**, which every pH probe needs, refillable or not. Without them the firmware uses typical default values, so readings can be off by roughly ±0.5–1 pH. That's fine for the demo (vinegar goes down, baking soda goes up). Buy a 4.00/6.86 packet later only if exact pH values matter for grading.

## 7. Safety and recording

| ✓ | Item |
|---|---|
| 🛒 | Towel + tray (keep water away from the breadboard) |
| 🛒 | Phone stand / tripod, charged phone (Checkpoint clips) |

## Power layout (bench)

```
Laptop USB ──► ESP32 (3.3V pin ──► DS18B20 module, relay module VCC)
Power bank ──► USB breakout ──► 5V rail ──┬─► relay COM/NO ──► pump (+1N4007 across it)
                                           ├─► servo red
                                           ├─► pH module VCC, turbidity module VCC
                                           └─► 470–1000µF capacitor to GND (long leg = +)
ALL GNDs joined: ESP32 GND ↔ breakout GND ↔ every module GND
```

- **Final Assembly power (2026-11-27):** a **wall adapter with a round (barrel) plug** replaces the power bank, through the female DC connector above. On the PCB: barrel jack → buck converter → 5V/GND (Carl's plan). Unlike a power bank, it doesn't run flat or switch itself off. **Decided 2026-11-29: 12 V (2 A) adapter + buck.**
  - The buck must be set to **5.0 V with the multimeter before anything is connected**. 12 V must never reach the 5V rail directly.
  - (Not chosen: a 5 V 3 A adapter straight to the 5V rail, which leaves no 12 V for anything else.)

  Once the laptop is unplugged, the ESP32 also runs from this 5V.
- Never connect the power bank's 5V to the ESP32's 5V/VIN pin while the laptop USB is also plugged in.
- **Power bank auto-off:** many banks switch off when the load is tiny (pump off, servo idle). Check: leave it idle 2 minutes; if the relay board's LED goes dark, turn on the bank's low-current mode (often a double-press or long-press of its button), or use a bank that has one.
