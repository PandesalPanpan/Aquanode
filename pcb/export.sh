#!/usr/bin/env bash
# Rebuild the board, check it, and export everything into pcb/out/. Run from anywhere.
set -euo pipefail
cd "$(dirname "$0")"
K="${KICAD_DIR:-Y:/Applications/KiCad}/bin"
"$K/python.exe" build_pcb.py
"$K/kicad-cli.exe" pcb drc --severity-error --exit-code-violations --format report -o out/drc.rpt aquanode.kicad_pcb
mkdir -p out
# 1) Toner transfer: bottom copper, true size, NOT mirrored (face-down on the copper flips it correctly).
"$K/kicad-cli.exe" pcb export pdf --mode-single --black-and-white --drill-shape-opt 1 \
  -l B.Cu,Edge.Cuts -o out/toner_bottom_copper_1to1.pdf aquanode.kicad_pcb
# 2) Fit test + placement guide: top view, true size, real hole sizes (push the ESP32 pins through the paper).
"$K/kicad-cli.exe" pcb export pdf --mode-single --black-and-white --drill-shape-opt 2 \
  -l F.Cu,F.Silkscreen,Edge.Cuts -o out/placement_top_1to1.pdf aquanode.kicad_pcb
# 3) Pictures
"$K/kicad-cli.exe" pcb render --side top --quality high -w 1600 -h 1400 -o out/render_top.png aquanode.kicad_pcb
"$K/kicad-cli.exe" pcb render --side bottom --quality high -w 1600 -h 1400 -o out/render_bottom.png aquanode.kicad_pcb
"$K/kicad-cli.exe" pcb render --quality high --rotate '-45,0,30' --perspective -w 1600 -h 1200 -o out/render_3d.png aquanode.kicad_pcb
# 4) 3D model for the Component Box fit check (wire links left out: on the real board they are wires)
"$K/kicad-cli.exe" pcb export step --force --include-tracks --include-pads --subst-models   --component-filter 'U1A,U1B,J1,J3,J4,J5,J6,J7,C1,R2,R3,R4,R5' -o out/aquanode_pcb.step aquanode.kicad_pcb
echo "done: pcb/out/"
