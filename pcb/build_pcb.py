"""AquaNode PCB v2: one-sided (B.Cu), home-etched. Generates aquanode.kicad_pcb.

Run with KiCad's Python:  "Y:/Applications/KiCad/bin/python.exe" pcb/build_pcb.py
Then:                     pcb/export.sh   (DRC, PDFs, 3D render)

Layout, as seen from the component (top) side:
  - GND bus along the top edge; every connector's GND pin goes straight up to it.
  - Connectors in one row under the bus: SERVO, RELAY, TEMP, PH, TURB.
  - ESP32 DevKitC (38-pin, rows 25.4 mm apart) in two sockets; J2 side (3V3..5V) on top.
  - 5V in from the buck through a 2-pin screw terminal on the left; C1 across it.
  - Two wire links (JP1 5V, JP2 3V3) on the TOP side. Drawn as F.Cu tracks so DRC checks them;
    on the real board they are insulated wires, not copper.
Fixes vs. Hendrix's Canva draft: relay header added (GPIO26), DS18B20 on 3V3,
dividers are module -> 10k -> ADC pin -> 20k -> GND.
"""
import os
import pcbnew
from pcbnew import VECTOR2I, FromMM

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "aquanode.kicad_pcb")
FP = os.environ.get("KICAD_FP_DIR", r"Y:\Applications\KiCad\share\kicad\footprints")

OX, OY = 100.0, 54.0          # page offset (design y=-4 is the board's top edge)
W, Y_TOP, Y_BOT = 100.0, -4.0, 80.0
TRACK_SIG, TRACK_PWR, CLEAR = 0.8, 1.0, 0.4

board = pcbnew.BOARD()
board.SetCopperLayerCount(2)
ds = board.GetDesignSettings()
ds.m_MinClearance = FromMM(CLEAR)
ds.m_CopperEdgeClearance = FromMM(0.5)
ds.m_TrackMinWidth = FromMM(0.5)
nc = ds.m_NetSettings.GetDefaultNetclass()
nc.SetClearance(FromMM(CLEAR))
nc.SetTrackWidth(FromMM(TRACK_SIG))


def P(x, y):
    return VECTOR2I(FromMM(OX + x), FromMM(OY + y))


nets = {}


def net(name):
    if name not in nets:
        n = pcbnew.NETINFO_ITEM(board, name)
        board.Add(n)
        nets[name] = n
    return nets[name]


def footprint(lib, name, ref, value, pin1, step=None, angle=None):
    """Place a library footprint so pad 1 sits at pin1 and, if step=(dx,dy), pad 2 sits at pin1+step."""
    fp = pcbnew.FootprintLoad(os.path.join(FP, lib + ".pretty"), name)
    fp.SetReference(ref)
    fp.SetValue(value)
    board.Add(fp)
    if angle is None and step is not None:
        for a in (0, 90, 180, 270):
            fp.SetOrientationDegrees(a)
            fp.SetPosition(VECTOR2I(0, 0))
            p1, p2 = fp.FindPadByNumber("1").GetPosition(), fp.FindPadByNumber("2").GetPosition()
            d = (p2.x - p1.x, p2.y - p1.y)
            want = (FromMM(step[0]), FromMM(step[1]))
            if abs(d[0] - want[0]) < 1000 and abs(d[1] - want[1]) < 1000:
                break
        else:
            raise RuntimeError(f"{ref}: no orientation gives step {step}")
    elif angle is not None:
        fp.SetOrientationDegrees(angle)
    fp.SetPosition(VECTOR2I(0, 0))
    pad1 = fp.FindPadByNumber("1")
    p1 = pad1.GetPosition() if pad1 else VECTOR2I(0, 0)
    t = P(*pin1)
    fp.SetPosition(VECTOR2I(t.x - p1.x, t.y - p1.y))
    return fp


def pad_net(fp, num, name):
    fp.FindPadByNumber(str(num)).SetNet(net(name))


def track(name, pts, width=TRACK_SIG, layer=pcbnew.B_Cu):
    for (a, b) in zip(pts, pts[1:]):
        t = pcbnew.PCB_TRACK(board)
        t.SetStart(P(*a))
        t.SetEnd(P(*b))
        t.SetWidth(FromMM(width))
        t.SetLayer(layer)
        t.SetNet(net(name))
        board.Add(t)


def silk(text, x, y, size=1.0, layer=pcbnew.F_SilkS, angle=0, bold=False):
    t = pcbnew.PCB_TEXT(board)
    t.SetText(text)
    t.SetPosition(P(x, y))
    t.SetLayer(layer)
    t.SetTextSize(VECTOR2I(FromMM(size), FromMM(size)))
    t.SetTextThickness(FromMM(size * (0.2 if bold else 0.15)))
    t.SetTextAngleDegrees(angle)
    board.Add(t)
    return t


# ---------------- Board outline + mounting holes ----------------
corners = [(0, Y_TOP), (W, Y_TOP), (W, Y_BOT), (0, Y_BOT)]
for a, b in zip(corners, corners[1:] + corners[:1]):
    s = pcbnew.PCB_SHAPE(board)
    s.SetShape(pcbnew.SHAPE_T_SEGMENT)
    s.SetStart(P(*a))
    s.SetEnd(P(*b))
    s.SetLayer(pcbnew.Edge_Cuts)
    s.SetWidth(FromMM(0.1))
    board.Add(s)
for i, (x, y) in enumerate([(4, -0.5), (96, -0.5), (4, 76.5), (96, 76.5)]):
    footprint("MountingHole", "MountingHole_3.2mm_M3", f"H{i+1}", "M3", (x, y), angle=0)

# ---------------- ESP32 DevKitC sockets ----------------
Y2, Y3 = 45.0, 45.0 + 25.4
def X(p):                      # J2/J3 pin p (1..19): pin 19 on the left, pin 1 (antenna end) on the right
    return 25.0 + (19 - p) * 2.54

J2_NAMES = ["3V3", "EN", "VP", "VN", "IO34", "IO35", "IO32", "IO33", "IO25", "IO26", "IO27", "IO14",
            "IO12", "GND", "IO13", "SD2", "SD3", "CMD", "5V"]
J3_NAMES = ["GND", "IO23", "IO22", "TX", "RX", "IO21", "GND", "IO19", "IO18", "IO5", "IO17", "IO16",
            "IO4", "IO0", "IO2", "IO15", "SD1", "SD0", "CLK"]
u1a = footprint("Connector_PinSocket_2.54mm", "PinSocket_1x19_P2.54mm_Vertical", "U1A", "ESP32 J2",
                (X(1), Y2), step=(-2.54, 0))
u1b = footprint("Connector_PinSocket_2.54mm", "PinSocket_1x19_P2.54mm_Vertical", "U1B", "ESP32 J3",
                (X(1), Y3), step=(-2.54, 0))
for p, name in [(19, "+5V"), (15, "SERVO_PWM"), (14, "GND"), (10, "RELAY_IN"), (9, "TEMP_DQ"),
                (6, "PH_ADC"), (5, "TURB_ADC"), (1, "+3V3")]:
    pad_net(u1a, p, name)
for p in range(1, 20):
    silk(J2_NAMES[p - 1], X(p), Y2 + 3.4, 0.8, angle=90)
    silk(J3_NAMES[p - 1], X(p), Y3 - 3.4, 0.8, angle=90)
silk("ESP32 DevKitC (38-pin)  USB <- this end", 38, 57.7, 1.2, bold=True)
silk("antenna ->", 70, 61, 1.0)

# ---------------- Connectors (row at y=12, left to right) ----------------
YC = 12.0
def header(n, ref, value, x1, names):
    fp = footprint("Connector_PinHeader_2.54mm", f"PinHeader_1x{n:02d}_P2.54mm_Vertical", ref, value,
                   (x1, YC), step=(2.54, 0))
    for i, nm in enumerate(names):
        silk(nm, x1 + i * 2.54, YC + 2.6, 0.8, angle=90)
    silk(value, x1 + (n - 1) * 1.27, YC - 2.6, 1.0, bold=True)
    return fp

servo = header(3, "J3", "SERVO", 27.0, ["GND", "5V", "PWM"])
relay = header(3, "J4", "RELAY", 42.0, ["GND", "IN", "3V3"])
temp = header(3, "J5", "DS18B20", 52.0, ["3V3", "DQ", "GND"])
ph = header(6, "J6", "pH", 62.0, ["To", "Do", "Po", "G", "G", "V+"])
turb = header(4, "J7", "TURBIDITY", 79.0, ["V+", "G", "D", "A"])
for fp, pins in [(servo, ["GND", "+5V", "SERVO_PWM"]), (relay, ["GND", "RELAY_IN", "+3V3"]),
                 (temp, ["+3V3", "TEMP_DQ", "GND"]), (ph, [None, None, "PH_OUT", "GND", "GND", "+5V"]),
                 (turb, ["+5V", "GND", None, "TURB_OUT"])]:
    for i, n in enumerate(pins):
        if n:
            pad_net(fp, i + 1, n)

# Power in: 5V from the buck (screw terminal), pin 1 = GND (top), pin 2 = +5V
pwr = footprint("TerminalBlock_Phoenix", "TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal",
                "J1", "5V IN (buck OUT)", (6.0, 38.92), step=(0, 5.08))
pad_net(pwr, 1, "GND")
pad_net(pwr, 2, "+5V")
silk("5V IN", 6, 33.2, 1.0, bold=True)
silk("GND -", 15.5, 38.92, 1.0, bold=True)
silk("+5V +", 15.5, 46.2, 1.0, bold=True)

# C1 470-1000uF 16V across 5V (pad 1 = +)
c1 = footprint("Capacitor_THT", "CP_Radial_D8.0mm_P3.50mm", "C1", "470-1000uF 16V", (12.0, 30.0),
               step=(0, -3.5))
pad_net(c1, 1, "+5V")
pad_net(c1, 2, "GND")

# Dividers: module -> R_top 10k -> ADC -> R_bot 20k -> GND (vertical, 7.62 mm)
def resistor(ref, value, top, net_top, net_bot):
    fp = footprint("Resistor_THT", "R_Axial_DIN0207_L6.3mm_D2.5mm_P7.62mm_Horizontal", ref, value,
                   top, step=(0, 7.62))
    pad_net(fp, 1, net_top)
    pad_net(fp, 2, net_bot)
    fp.Reference().SetVisible(False)
    silk(f"{ref} {value}", top[0] + 2.2, top[1] + 3.81, 0.8, angle=90)
    return fp

resistor("R2", "20k", (59.6, 18.0), "GND", "PH_ADC")
resistor("R3", "10k", (67.08, 20.0), "PH_OUT", "PH_ADC")
resistor("R4", "10k", (86.62, 27.38), "TURB_OUT", "TURB_ADC")
resistor("R5", "20k", (91.0, 27.38), "GND", "TURB_ADC")

# Wire links on the top side: two pads each, joined by an F.Cu track (= insulated wire)
def link(ref, net_name, a, b):
    for i, pt in enumerate((a, b)):
        fp = footprint("Connector_PinHeader_2.54mm", "PinHeader_1x01_P2.54mm_Vertical", f"{ref}{'ab'[i]}",
                       "wire link", pt, angle=0)
        pad_net(fp, 1, net_name)
        fp.Reference().SetVisible(False)
    track(net_name, [a, b], width=TRACK_PWR, layer=pcbnew.F_Cu)
    silk(ref, (a[0] + b[0]) / 2, (a[1] + b[1]) / 2 - 1.6, 1.0, bold=True)

link("JP1", "+5V", (20.0, 30.0), (77.0, 30.0))
link("JP2", "+3V3", (49.5, 34.5), (76.0, 40.5))

# ---------------- Bottom copper ----------------
PW = TRACK_PWR
# GND bus + drops
track("GND", [(3.0, 38.92), (3.0, 6.0), (91.0, 6.0)], PW)
track("GND", [(6.0, 38.92), (3.0, 38.92)], PW)
track("GND", [(12.0, 26.5), (3.0, 26.5)], PW)                       # C1 -
for x in (27.0, 42.0, 57.08, 69.62, 72.16, 81.54):                 # connector GND pins
    track("GND", [(x, YC), (x, 6.0)], PW)
track("GND", [(X(14), Y2), (X(14), 6.0)], PW)                       # ESP32 GND
track("GND", [(59.6, 18.0), (59.6, 6.0)], PW)                       # R2
track("GND", [(91.0, 27.38), (91.0, 6.0)], PW)                      # R5
# 5V
track("+5V", [(6.0, 44.0), (20.0, 44.0), (20.0, 49.0), (X(19), 49.0), (X(19), Y2)], PW)
track("+5V", [(20.0, 44.0), (20.0, 30.0)], PW)                      # up to JP1
track("+5V", [(12.0, 30.0), (20.0, 30.0)], PW)                      # C1 +
track("+5V", [(20.0, 36.0), (29.54, 36.0), (29.54, YC)], PW)        # servo 5V
track("+5V", [(77.0, 30.0), (77.0, 20.0), (74.70, 20.0), (74.70, YC)], PW)   # pH V+
track("+5V", [(77.0, 20.0), (79.0, 20.0), (79.0, YC)], PW)                   # turbidity V+
# 3V3
track("+3V3", [(X(1), Y2), (X(1), 40.5), (76.0, 40.5)], PW)
track("+3V3", [(49.5, 34.5), (49.5, 20.0), (47.08, 20.0), (47.08, YC)], PW)  # relay VCC
track("+3V3", [(49.5, 20.0), (52.0, 20.0), (52.0, YC)], PW)                 # DS18B20 VCC
# Signals
track("SERVO_PWM", [(32.08, YC), (32.08, 41.0), (X(15), 44.08), (X(15), Y2)])
track("RELAY_IN", [(X(10), Y2), (X(10), 41.0), (44.54, 37.68), (44.54, YC)])
track("TEMP_DQ", [(X(9), Y2), (X(9), 41.0), (54.54, 36.86), (54.54, YC)])
track("PH_ADC", [(X(6), Y2), (X(6), 33.0), (67.08, 33.0), (67.08, 27.62)])
track("PH_ADC", [(59.6, 25.62), (59.6, 33.0)])
track("PH_OUT", [(67.08, 20.0), (67.08, YC)])
track("TURB_ADC", [(X(5), Y2), (X(5), 38.0), (86.62, 38.0), (86.62, 35.0), (91.0, 35.0)])
track("TURB_OUT", [(86.62, 27.38), (86.62, YC)])

silk("AquaNode PCB v2 - one-sided, copper on the bottom", 50, -1.6, 1.2, bold=True)
silk("JP1/JP2 = insulated wire links on this (top) side", 50, 1.0, 1.0)

pcbnew.SaveBoard(OUT, board)
print("wrote", OUT, "nets:", len(nets))
