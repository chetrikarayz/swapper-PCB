import cadquery as cq, enclosure as E, sys
base = E.base()
lid = E.lid().rotate((0,0,0),(1,0,0),180).translate((0, E.OUT_H, E.OUT_D + 20))
# board stand-ins
pw = cq.Workplane('XY').box(E.BOARD_W, E.BOARD_H, 1.6, centered=False).translate((E.BX0, E.BY0, E.FLOOR + E.BOSS_H))
hlk = cq.Workplane('XY').box(57, 33, 22.5, centered=False).translate((E.BX0 + 47, E.BY0 + 50, E.Z_POWER_TOP))
lg = cq.Workplane('XY').box(E.BOARD_W, 69, 1.6, centered=False).translate((E.BX0, E.BY0 + E.LOGIC_Y0, E.Z_LOGIC_BOT))
asm = base.union(pw).union(hlk).union(lg)
opt = dict(width=900, height=700, projectionDir=(1.2, -1.6, 1.0), showHidden=False, strokeWidth=0.4)
cq.exporters.export(asm, '/work/prev_base.svg', opt=opt)
cq.exporters.export(E.lid().rotate((0,0,0),(1,0,0),180), '/work/prev_lid.svg', opt=dict(opt, projectionDir=(1, -1.3, 1.6)))
cq.exporters.export(E.din_clip(), '/work/prev_clip.svg', opt=dict(opt, projectionDir=(1, -1.4, 1.2)))
