"""Generates firmware/diagram.json (Wokwi): laid out like the PCB, with right-angle wires.

Run: python firmware/wokwi/make_diagram.py   (VS Code's Wokwi tab reloads the diagram by itself)

Layout:
  - ESP32 turned 90 degrees, so its GPIO side is a row of pins along the top (5V left ... 3V3 right).
  - All parts in one row above it, same order as the PCB: SERVO, RELAY (+ PUMP LED), DS18B20, pH, TURBIDITY.
  - Two horizontal power lines between the parts and the board: GND (black, top) and 3.3V (red, below it).
    Every part drops its GND / 3.3V pin straight down onto them; every signal goes straight up to its part.
  - GND comes in from the left (from the ESP's bottom GND pin), 3.3V from the right.
Wokwi has no "bus" part: each GND/3V3 wire is its own wire to the ESP pin, drawn along the same line,
so together they look like one line.
"""
import json
import os

MM = 3.7795  # Wokwi px per mm


def rot(px, py, w, h, deg):
    """Pin (px,py) of an unrotated w x h part -> position after Wokwi rotates it `deg` clockwise about its centre."""
    cx, cy = w / 2, h / 2
    dx, dy = px - cx, py - cy
    for _ in range((deg // 90) % 4):
        dx, dy = -dy, dx
    return cx + dx, cy + dy


class Part:
    def __init__(self, type_, id_, left, top, pins, w, h, rotate=0, attrs=None):
        self.id, self.left, self.top = id_, left, top
        self.pins = {n: (left + x, top + y) for n, (x, y) in
                     ((n, rot(px, py, w, h, rotate)) for n, (px, py) in pins.items())}
        d = {"type": type_, "id": id_, "top": top, "left": left, "attrs": attrs or {}}
        if rotate:
            d["rotate"] = rotate
        PARTS.append(d)

    def __getitem__(self, pin):
        return self.pins[pin]


PARTS, CONNS = [], []
C = {"3V3": "red", "5V": "orange", "GND": "black", "TEMP": "green", "PH": "violet", "TURB": "cyan",
     "RELAY": "gold", "SERVO": "brown", "PUMP": "blue"}


def text(id_, left, top, s):
    PARTS.append({"type": "wokwi-text", "id": id_, "top": top, "left": left, "attrs": {"text": s}})


def hints(points):
    out = []
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        dx, dy = round(x1 - x0, 1), round(y1 - y0, 1)
        if dx:
            out.append(f"h{dx:g}")
        if dy:
            out.append(f"v{dy:g}")
    return out


def wire(src_part, src_pin, dst_part, dst_pin, color, points):
    """points: absolute waypoints from the source pin; Wokwi finishes the last bit to the target pin."""
    start = src_part[src_pin]
    CONNS.append([f"{src_part.id}:{src_pin}", f"{dst_part.id}:{dst_pin}", color, hints([start] + points)])


def raw(src, dst, color, h=()):
    CONNS.append([src, dst, color, list(h)])


# ---------------- ESP32, rotated 90: GPIO side on top ----------------
ESP_W, ESP_H = 27.9 * MM, 56.628 * MM
pins = {n: (1.22 * MM, y * MM) for n, y in
        {"3V3": 7.62, "34": 17.78, "35": 20.32, "25": 27.94, "26": 30.48, "GND.1": 40.64, "13": 43.18,
         "5V": 53.34}.items()}
pins.update({"GND.3": (26.66 * MM, 22.86 * MM)})
esp = Part("board-esp32-devkit-c-v4", "esp", 0, 0, pins, ESP_W, ESP_H, rotate=90)

Y_PINS = -95          # where the parts' pins sit
Y_GND, Y_3V3 = -55, -40
X_GND_RISER, X_3V3_RISER = -560, 600

# ---------------- Parts (left -> right, same order as the PCB) ----------------
# Servo, rotated 270: its 3 pins end up on the bottom edge: GND, V+, PWM
SP = {"GND": (0, 50), "V+": (0, 59.5), "PWM": (0, 69)}
servo = Part("wokwi-servo", "servo", -470, Y_PINS - rot(0, 50, 170, 119.55, 270)[1], SP, 170, 119.55,
             rotate=270, attrs={"horn": "cross"})

# Relay module, rotated 270: VCC, GND, IN on the bottom edge (pin offsets measured from the Wokwi drawing)
RELAY_W, RELAY_H = 133, 60
rp = {"VCC": (0, 18.4), "GND": (0, 28.0), "IN": (0, 37.6)}   # measured off a Wokwi screenshot
rel_left = -270
rel_top = Y_PINS - rot(0, 20, RELAY_W, RELAY_H, 270)[1]
relay = Part("wokwi-relay-module", "relay", rel_left, rel_top, rp, RELAY_W, RELAY_H, rotate=270,
             attrs={"transistor": "pnp"})
RPU_Y = Y_PINS + 22          # pull-up sits between the relay pins and the GND line
rpu = Part("wokwi-resistor", "rpu", relay["IN"][0] + 12, RPU_Y - 5.65, {"1": (0, 5.65), "2": (58.8, 5.65)},
           58.8, 11.3, attrs={"value": "10000"})

# DS18B20: legs point down: GND, DQ, VCC (offsets measured from the Wokwi drawing)
DS_LEGS_Y = 62
dsx = {"GND": 6.5, "DQ": 16.1, "VCC": 25.7}
ds_left = esp["25"][0] - dsx["DQ"]            # DQ straight above GPIO25
temp = Part("wokwi-ds18b20", "temp", ds_left, Y_PINS - DS_LEGS_Y,
            {n: (x, DS_LEGS_Y) for n, x in dsx.items()}, 33, DS_LEGS_Y, attrs={"temperature": "26"})

# Sliders, rotated 270 (vertical): VCC, SIG on the bottom edge, GND on top
POT_W, POT_H = 207.9, 109.6
pp = {"VCC": (1, 43), "SIG": (1, 63), "GND": (207, 43)}
pot_top = Y_PINS - rot(1, 43, POT_W, POT_H, 270)[1]
ph = Part("wokwi-slide-potentiometer", "ph", 120, pot_top, pp, POT_W, POT_H, rotate=270,
          attrs={"travelLength": "30", "value": "460"})
turb = Part("wokwi-slide-potentiometer", "turb", 300, pot_top, pp, POT_W, POT_H, rotate=270,
            attrs={"travelLength": "30", "value": "868"})

# ---------------- Labels (all above their parts) ----------------
text("t_servo", servo["GND"][0] - 30, -330, "FEEDER SERVO\nGPIO13, 5V")
text("t_relay", relay["VCC"][0] - 45, -300, "PUMP RELAY  GPIO26\n3.3V, active-LOW\nits LED on = pump ON")
text("t_rpu", rpu["1"][0] + 2, RPU_Y - 20, "10k pull-up")
text("t_temp", temp["DQ"][0] - 30, Y_PINS - 125, "DS18B20\nGPIO25\n(click: set temp)")
text("t_ph", ph["VCC"][0] - 25, -380, "pH\nGPIO35")
text("t_turb", turb["VCC"][0] - 35, -380, "TURBIDITY\nGPIO34")
text("t_title", -560, -470,
     "AquaNode, wired like the PCB.  Drag a slider = sensor volts at the ESP32 pin (after the divider).\n"
     "Wires: black GND | red 3.3V | orange 5V | brown servo | gold relay | green temp | violet pH | cyan turbidity")

# ---------------- Wires ----------------
raw("esp:TX", "$serialMonitor:RX", "")
raw("esp:RX", "$serialMonitor:TX", "")

# GND: ESP bottom GND pin -> down, left, up the left side -> along the GND line -> up into each part
g0 = esp["GND.3"]
gnd_path = [(g0[0], g0[1] + 30), (X_GND_RISER, g0[1] + 30), (X_GND_RISER, Y_GND)]
for part_, pin in [(servo, "GND"), (relay, "GND"), (temp, "GND")]:
    wire(esp, "GND.3", part_, pin, C["GND"], gnd_path + [(part_[pin][0], Y_GND), (part_[pin][0], Y_PINS + 8)])
for pot in (ph, turb):   # slider GND is on top: along the GND line, up beside the slider, over its top
    side = pot["SIG"][0] + 45
    wire(esp, "GND.3", pot, "GND", C["GND"],
         gnd_path + [(side, Y_GND), (side, pot["GND"][1] - 12), (pot["GND"][0], pot["GND"][1] - 12)])

# 3V3: ESP 3V3 pin -> right along the board edge, up the right side -> along the 3V3 line -> up into each part
v0 = esp["3V3"]
v_path = [(v0[0], v0[1] - 12), (X_3V3_RISER, v0[1] - 12), (X_3V3_RISER, Y_3V3)]
for part_, pin in [(turb, "VCC"), (ph, "VCC"), (temp, "VCC"), (relay, "VCC")]:
    wire(esp, "3V3", part_, pin, C["3V3"], v_path + [(part_[pin][0], Y_3V3), (part_[pin][0], Y_PINS + 8)])

# Signals: up from the pin, sideways (below the power lines), straight up to the part
def signal(pin, part_, ppin, color, turn_y):
    x0 = esp[pin][0]
    x1 = part_[ppin][0]
    pts = [(x0, turn_y), (x1, turn_y), (x1, Y_PINS + 8)] if abs(x1 - x0) > 0.5 else [(x0, Y_PINS + 8)]
    wire(esp, pin, part_, ppin, color, pts)

signal("25", temp, "DQ", C["TEMP"], 0)
signal("35", ph, "SIG", C["PH"], 5)
signal("34", turb, "SIG", C["TURB"], 20)
signal("26", relay, "IN", C["RELAY"], -20)
signal("13", servo, "PWM", C["SERVO"], 0)
signal("5V", servo, "V+", C["5V"], 15)

# Relay pull-up (the real module has one on board): T off the IN wire, other end down to the 3.3V line
CONNS.append(["rpu:1", "relay:IN", C["RELAY"], ["h-12"]])
wire(esp, "3V3", rpu, "2", C["3V3"], v_path + [(rpu["2"][0] + 8, Y_3V3), (rpu["2"][0] + 8, RPU_Y), rpu["2"]])

out = {"version": 1, "author": "AquaNode", "editor": "wokwi", "parts": PARTS, "connections": CONNS,
       "dependencies": {}}
path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "diagram.json")
with open(path, "w", encoding="utf-8", newline="\n") as f:
    json.dump(out, f, indent=2)
print("wrote", os.path.normpath(path), len(PARTS), "parts,", len(CONNS), "wires")
