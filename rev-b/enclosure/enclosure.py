"""Swapper Rev B DIN-rail enclosure (3D printed, ABS). Parametric CadQuery model.

Parts (each exported as STEP and STL):
  base      - open box; holds the power board on 4 bosses, logic board on 30 mm standoffs above it
  lid       - front cover; GSM board and PZEM-004T mount on its inside face
  din_clip  - 35 mm DIN rail adapter (EN 60715), screws to the back of the base with 4 x M3

Coordinates: X along the DIN rail, Y across it (Y=0 is the top wall when the rail is
horizontal), Z away from the rail. Board coordinates come from the KiCad files:
board (0,0) sits at enclosure (WALL + CLR, WALL + CLR).

Run:  python3 enclosure.py   (writes ./out/*.step and ./out/*.stl)
"""
import os
import cadquery as cq

# ------------------------------------------------------------------ parameters (mm)
BOARD_W, BOARD_H = 112.0, 96.0          # power board outline
LOGIC_Y0 = 13.0                         # logic board starts at power board y = 13
WALL = 2.5
CLR = 1.5                               # board-to-wall clearance
FLOOR = 3.0
BOSS_H = 6.0                            # power board sits on 6 mm bosses (THT lead clearance)
STANDOFF = 30.0                         # brass M3 F-F standoffs power -> logic board
INSERT_D = 4.0                          # hole for M3 heat-set insert (M3 x 5.7)
INSERT_DEPTH = 6.0
BOSS_D = 8.0
LID_T = 2.5
CORNER_R = 3.0

IN_W = BOARD_W + 2 * CLR
IN_H = BOARD_H + 2 * CLR
OUT_W = IN_W + 2 * WALL
OUT_H = IN_H + 2 * WALL
BX0 = WALL + CLR                        # board origin in enclosure coordinates
BY0 = WALL + CLR

PCB_T = 1.6
Z_POWER_TOP = FLOOR + BOSS_H + PCB_T                     # 10.6
Z_LOGIC_BOT = Z_POWER_TOP + STANDOFF                     # 40.6
Z_LOGIC_TOP = Z_LOGIC_BOT + PCB_T                        # 42.2
LOGIC_STACK = 17.0                       # DevKit / Blue Pill on 8.5 mm sockets + module + caps
LID_BAY = 22.0                           # height for GSM / PZEM boards hanging from the lid
DEPTH = Z_LOGIC_TOP + LOGIC_STACK + LID_BAY   # inner depth from rail face to lid
OUT_D = DEPTH                             # base wall height (lid closes on top)

HOLES = [(4, 17), (108, 17), (4, 49), (108.5, 46)]        # power board mounting holes

# GSM and PZEM bays on the lid (MEASURE YOUR BOARDS and update before printing)
GSM_BOARD = (55.0, 45.0)    # Ktron SIM A7672G board, L x W (placeholder, not verified)
PZEM_BOARD = (78.0, 37.0)   # PZEM-004T v3 100 A board, L x W (placeholder, not verified)
GSM_HOLES = []              # optional M3 boss positions relative to the bay corner, e.g. [(3, 3), (52, 3)]
PZEM_HOLES = []

# wall openings
GLAND_M20 = 20.5
GLAND_M16 = 16.5
GLAND_M12 = 12.5
ANTENNA_HOLE = 6.5          # SMA bulkhead / antenna cable
CT_HOLE = 7.0               # PZEM current-transformer lead

# ------------------------------------------------------------------ helpers
def bx(x):
    return BX0 + x

def by(y):
    return BY0 + y


def cyl(r, h, p, d):
    return cq.Workplane('XY').add(cq.Solid.makeCylinder(r, h, cq.Vector(*p), cq.Vector(*d)))


LID_SCREWS = [(WALL + 3, 35.0), (WALL + 3, 69.0), (OUT_W - WALL - 3, 35.0), (OUT_W - WALL - 3, 69.0)]


def base():
    outer = (cq.Workplane('XY').box(OUT_W, OUT_H, OUT_D, centered=False)
             .edges('|Z').fillet(CORNER_R))
    cavity = (cq.Workplane('XY').box(IN_W, IN_H, OUT_D, centered=False)
              .translate((WALL, WALL, FLOOR)).edges('|Z').fillet(CORNER_R - 1.0))
    b = outer.cut(cavity)
    # power board bosses with heat-set insert holes
    for (x, y) in HOLES:
        boss = (cq.Workplane('XY').circle(BOSS_D / 2).extrude(BOSS_H)
                .translate((bx(x), by(y), FLOOR)))
        b = b.union(boss)
        hole = (cq.Workplane('XY').circle(INSERT_D / 2).extrude(INSERT_DEPTH)
                .translate((bx(x), by(y), FLOOR + BOSS_H - INSERT_DEPTH)))
        b = b.cut(hole)
    # lid screw blocks on the two short walls (X = 0 and X = OUT_W), above the logic board
    blk_h = 12.0
    zb = OUT_D - blk_h
    for (hx, hy) in LID_SCREWS:
        near = hx < OUT_W / 2
        x0 = WALL if near else OUT_W - WALL - 6
        blk = cq.Workplane('XY').box(6, 9, blk_h, centered=False).translate((x0, hy - 4.5, zb))
        if near:
            pts = [(WALL, zb), (WALL + 6, zb), (WALL, zb - 6)]
        else:
            pts = [(OUT_W - WALL, zb), (OUT_W - WALL - 6, zb), (OUT_W - WALL, zb - 6)]
        wedge = cq.Workplane('XZ').polyline(pts).close().extrude(-9).translate((0, hy - 4.5, 0))
        b = b.union(blk).union(wedge)
        b = b.cut(cyl(INSERT_D / 2, INSERT_DEPTH, (hx, hy, OUT_D - INSERT_DEPTH), (0, 0, 1)))
    # ---- cable glands
    # bottom wall (Y = OUT_H): mains R/Y/B/N
    b = b.cut(cyl(GLAND_M20 / 2, WALL * 3, (bx(20), OUT_H + WALL, 22), (0, -1, 0)))
    # top wall (Y = 0): contactor A1 leads, load L, contactor aux feedback
    b = b.cut(cyl(GLAND_M16 / 2, WALL * 3, (bx(20), -WALL, 22), (0, 1, 0)))
    b = b.cut(cyl(GLAND_M16 / 2, WALL * 3, (bx(91), -WALL, 22), (0, 1, 0)))
    b = b.cut(cyl(GLAND_M12 / 2, WALL * 3, (bx(20), -WALL, 52), (0, 1, 0)))
    # side wall X = OUT_W: antenna and CT lead (beside the lid bays)
    b = b.cut(cyl(ANTENNA_HOLE / 2, WALL * 3, (OUT_W - 2 * WALL, by(18), OUT_D - 12), (1, 0, 0)))
    b = b.cut(cyl(CT_HOLE / 2, WALL * 3, (OUT_W - 2 * WALL, by(80), OUT_D - 12), (1, 0, 0)))
    # ventilation slots in both side walls beside the HLK-20M05 (board y 50..83)
    for x_wall in (-WALL, OUT_W - 2 * WALL):
        for i in range(6):
            yy = by(52 + i * 5.5)
            slot = cq.Workplane('XY').box(WALL * 3, 2.2, 20, centered=False).translate((x_wall, yy - 1.1, 12))
            b = b.cut(slot)
    # DIN clip screw holes through the floor (M3 countersunk from inside)
    for (dx, dy) in DIN_SCREWS:
        h = cyl(1.7, FLOOR, (OUT_W / 2 + dx, OUT_H / 2 + dy, 0), (0, 0, 1))
        cs = (cq.Workplane('XY').circle(1.7).workplane(offset=1.6).circle(3.2).loft()
              .translate((OUT_W / 2 + dx, OUT_H / 2 + dy, FLOOR - 1.6)))
        b = b.cut(h).cut(cs)
    return b


DIN_SCREWS = [(-20, -24), (20, -24), (-20, 24), (20, 24)]


def lid():
    plate = (cq.Workplane('XY').box(OUT_W, OUT_H, LID_T, centered=False)
             .edges('|Z').fillet(CORNER_R))
    # locating lip inside the walls
    lip_o = (cq.Workplane('XY').box(IN_W - 0.6, IN_H - 0.6, 3, centered=False)
             .translate((WALL + 0.3, WALL + 0.3, -3)).edges('|Z').fillet(CORNER_R - 1.3))
    lip_i = (cq.Workplane('XY').box(IN_W - 4.6, IN_H - 4.6, 3, centered=False)
             .translate((WALL + 2.3, WALL + 2.3, -3)))
    l = plate.union(lip_o.cut(lip_i))
    # screw holes (match base blocks)
    for (x, hy) in LID_SCREWS:
        l = l.cut(cyl(1.7, 10, (x, hy, -5), (0, 0, 1)))
        l = l.cut(cyl(3.0, 1.5, (x, hy, LID_T - 1.5), (0, 0, 1)))
        # clear the lip around the screw block
        l = l.cut(cq.Workplane('XY').box(8, 11, 3.2, centered=(True, True, False)).translate((x, hy, -3.1)))
    # board bays on the inner face (Z < 0): low fences + zip-tie bridges
    def bay(x0, y0, size, holes):
        nonlocal l
        w, h = size
        fence_h, ft = 3.0, 1.2
        outer = cq.Workplane('XY').box(w + 0.8 + 2 * ft, h + 0.8 + 2 * ft, fence_h, centered=False) \
            .translate((x0 - 0.4 - ft, y0 - 0.4 - ft, -fence_h))
        inner = cq.Workplane('XY').box(w + 0.8, h + 0.8, fence_h, centered=False).translate((x0 - 0.4, y0 - 0.4, -fence_h))
        fence = outer.cut(inner)
        # cable gaps in the fence (both short sides)
        fence = fence.cut(cq.Workplane('XY').box(w + 10, 12, fence_h + 1, centered=False)
                          .translate((x0 - 5, y0 + h / 2 - 6, -fence_h - 0.5)))
        l = l.union(fence)
        for (hx, hy) in holes:
            l = l.union(cyl(3.5, 6, (x0 + hx, y0 + hy, -6), (0, 0, 1)))
            l = l.cut(cyl(1.25, 6, (x0 + hx, y0 + hy, -6), (0, 0, 1)))
        # zip-tie bridges just outside both short sides
        for xx in (x0 - 0.4 - ft - 3.2, x0 + w + 0.4 + ft):
            for yy in (y0 + h * 0.2, y0 + h * 0.8):
                br = cq.Workplane('XY').box(3, 8, 4, centered=False).translate((xx, yy - 4, -4))
                br = br.cut(cq.Workplane('XY').box(3.2, 4, 2.2, centered=False).translate((xx - 0.1, yy - 2, -2.2)))
                l = l.union(br)
    # PZEM-004T in the upper half, GSM board below it (Y grows towards the mains end)
    bay((OUT_W - PZEM_BOARD[0]) / 2, 7.5, PZEM_BOARD, PZEM_HOLES)
    bay((OUT_W - GSM_BOARD[0]) / 2, 7.5 + PZEM_BOARD[1] + 4.5, GSM_BOARD, GSM_HOLES)
    # recessed label on the outside
    l = l.cut(cq.Workplane('XY').workplane(offset=LID_T - 0.6)
              .center(OUT_W - 22, OUT_H - 12).text('SWAPPER REV B', 5, 0.6, kind='bold', halign='center', valign='center'))
    return l


def din_clip():
    """35 x 7.5 mm top-hat rail adapter. Rail runs along X. Fixed hook at +Y, sprung latch at -Y."""
    L = 56.0            # length along the rail
    plate_t = 4.0
    rail_half = 17.5
    flange_t = 1.0
    span = 70.0
    p = cq.Workplane('XY').box(L, span, plate_t, centered=(True, True, False))
    # fixed hook: wall + lip over the +Y flange
    hook = (cq.Workplane('XY').box(L, 3.0, plate_t + 2.6, centered=(True, False, False))
            .translate((0, rail_half + 0.3, 0)))
    lip = (cq.Workplane('XY').box(L, 3.5, 1.4, centered=(True, False, False))
           .translate((0, rail_half + 0.3 - 3.0, plate_t + flange_t + 0.25)))
    c = p.union(hook).union(lip)
    # sprung latch: slot cut around a cantilever tongue on the -Y side
    tongue_w = 24.0
    slot = 1.6
    c = c.cut(cq.Workplane('XY').box(tongue_w + 2 * slot, 28, plate_t + 1, centered=(True, False, False))
              .translate((0, -span / 2 - 1, -0.5)))
    tongue = (cq.Workplane('XY').box(tongue_w, 26.5, 1.8, centered=(True, False, False))
              .translate((0, -span / 2 - 1, 0)))
    # tongue joins the plate at its +Y end
    tongue_root = cq.Workplane('XY').box(tongue_w, 3, plate_t, centered=(True, False, False)).translate((0, -span / 2 + 24.5, 0))
    latch_hook = (cq.Workplane('XY').box(tongue_w, 2.6, plate_t + 2.6, centered=(True, False, False))
                  .translate((0, -rail_half - 0.3 - 2.6, 0)))
    latch_lip = (cq.Workplane('XY').box(tongue_w, 2.6, 1.4, centered=(True, False, False))
                 .translate((0, -rail_half - 0.3, plate_t + flange_t + 0.25)))
    pull_tab = (cq.Workplane('XY').box(tongue_w, 4, 6, centered=(True, False, False))
                .translate((0, -span / 2 - 1, 0)))
    pull_tab = pull_tab.cut(cq.Workplane('XY').box(8, 1.4, 6, centered=(True, False, False))
                            .translate((0, -span / 2 + 0.3, 1.5)))
    c = c.union(tongue).union(tongue_root).union(latch_hook).union(latch_lip).union(pull_tab)
    # screw holes (M3 into the base floor; heat-set inserts not needed, screws go from inside the base)
    for (dx, dy) in DIN_SCREWS:
        c = c.cut(cyl(1.3, plate_t, (dx, dy, 0), (0, 0, 1)))
    return c


if __name__ == '__main__':
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out')
    os.makedirs(out, exist_ok=True)
    parts = {'swapper_base': base(), 'swapper_lid': lid(), 'swapper_din_clip': din_clip()}
    for name, part in parts.items():
        cq.exporters.export(part, os.path.join(out, name + '.step'))
        cq.exporters.export(part, os.path.join(out, name + '.stl'), tolerance=0.05, angularTolerance=0.2)
        bb = part.val().BoundingBox()
        print('%-18s %.1f x %.1f x %.1f mm' % (name, bb.xlen, bb.ylen, bb.zlen))
    print('inner depth %.1f mm, logic board top at Z=%.1f' % (DEPTH, Z_LOGIC_TOP))
