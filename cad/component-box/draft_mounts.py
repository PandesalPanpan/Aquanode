"""NOT FINAL: mounting positions inside the Component Box. Used by build_component_box.py and cad/fit-check.

Everything here is a draft until the parts are measured. Box frame: X along the glass, Y away from the glass
(back wall inner face at Y = 2.4), Z up.
"""
POST_D, PILOT_D = 7.0, 2.5   # M3 self-tapping screw into a 2.5 mm pilot hole

# PCB: its 4 corner holes (board upside down, 8 mm off the back wall). Follows pcb/build_pcb.py -> final-ish.
PCB_POSTS = [(x, z, 8.0) for x in (79.0, 171.0) for z in (31.5, 108.5)]

# Buck (LM2596 with display): NOT FINAL. Holes GUESSED 3 mm in from each corner of a 66 x 36 board.
BUCK_SIZE = (66.0, 36.0, 22.0)          # NOT FINAL (not measured)
BUCK_POSTS = [(x, z, 6.0) for x in (8.0, 68.0) for z in (33.0, 63.0)]

# Fan: NOT FINAL. Group-chat link (Shopee) not confirmed; 40 x 40 x 10 mm assumed, 32 mm hole spacing.
FAN_SIZE = (40.0, 10.0)                 # NOT FINAL: side, thickness
FAN_HOLE_PITCH = 32.0                   # NOT FINAL
FAN_CENTRE_Z = 93.0                     # over the vents on the left end wall; Y centre = box depth / 2
