# AquaNode PCB v2

One-sided board, **etched at home**, copper on the **bottom**. 100 × 84 mm, fits the Component Box standing upright.
Rebuilt in KiCad 10 from Hendrix's Canva draft (`drafts/`), with its three problems fixed.

| File | What it is |
|---|---|
| `build_pcb.py` | **The source.** Netlist, placement and every trace. Edit this, not the board file |
| `aquanode.kicad_pcb` | Generated board. Open it in KiCad to look around (`Y:\Applications\KiCad\bin\pcbnew.exe`) |
| `export.sh` | Rebuilds the board, runs DRC, writes everything in `out/` |
| `out/toner_bottom_copper_1to1.pdf` | **Print this for toner transfer.** True size, not mirrored (face-down on the copper flips it the right way) |
| `out/placement_top_1to1.pdf` | Top view, true size, real hole sizes: paper fit test + where each part goes |
| `out/render_top.png`, `render_bottom.png`, `render_3d.png` | Pictures |
| `out/drc.rpt` | Design check: 0 errors, 0 unconnected |

## What plugs in where (left to right along the top)

| Header | Pins (left → right) | Goes to | ESP32 pin |
|---|---|---|---|
| J1 screw terminal | GND (top), +5V (bottom) | buck **OUT** (set to 5.0 V first) | 5V pin |
| J3 SERVO | GND, 5V, PWM | servo plug as-is (brown, red, orange) | GPIO13 |
| J4 RELAY | GND, IN, 3V3 | relay module GND, IN, VCC | GPIO26 |
| J5 DS18B20 | 3V3, DQ, GND | DS18B20 module VCC, DAT, GND | GPIO25 |
| J6 pH | To, Do, Po, G, G, V+ | pH module, same order | Po → R3 10k → GPIO35, R2 20k to GND |
| J7 TURBIDITY | V+, G, D, A | turbidity module | A → R4 10k → GPIO34, R5 20k to GND |
| U1A / U1B | 2 × 19 sockets, 25.4 mm apart | ESP32 DevKitC 38-pin, USB end on the left | |

C1 is 470–1000 µF, 16 V or more; the + leg goes to the pad marked **+**, nearer the terminal.
The pump and the box fan are **not** on this board: the pump goes through the relay module's COM/NO, and the fan runs from the 12 V side of the buck.

## Fixed compared with the draft
1. **Relay header added** (GPIO26). The draft had no way to switch the pump.
2. **DS18B20 on 3V3** (the draft fed it 5V, which would put 5V on GPIO25 through the module's pull-up).
3. **Dividers wired correctly**: module → 10k → ADC pin → 20k → GND. In the draft both resistors hung off the module output, so the ESP32 got the full module voltage (up to ~4.5 V).

## Making it
1. **Paper fit test first.** Print `placement_top_1to1.pdf` at **100 % / Actual size** (not "Fit to page"). Check the board is 100 mm wide with a ruler, then push the ESP32's pins through the socket holes. If they don't line up, stop and tell us before etching.
2. Print `toner_bottom_copper_1to1.pdf` on a **laser** printer, same 100 % setting. Iron it face-down onto the copper, etch.
3. Drill: **0.8 mm** resistors and C1, **1.0 mm** headers, sockets and wire links, **1.3 mm** screw terminal, **3.2 mm** corner mounting holes.
4. Solder the two **wire links on the top side**: JP1 (5V) and JP2 (3V3), insulated wire between the pads marked JP1/JP2.
5. Before plugging the ESP32 in: power J1 with 5 V and measure 5 V on the servo/pH/turbidity V+ pins. Then plug the ESP32 in and measure 3.3 V on the relay and DS18B20 3V3 pins.

The behaviour (pump, feeder, sensors) is simulated in Wokwi with the same wiring: see `firmware/wokwi/README.md`.
`drafts/AquaNode_Schematic_v1.pdf` is now out of date (relay on IO0 with an NPN, DS18B20 pull-up shown separately); this board and `build_pcb.py` are the current wiring.
