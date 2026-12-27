"""Stage 1: build placed, unrouted PCB and export Specctra DSN.
Stage 2 (--import): import SES from Freerouting, add zones, fill, save.
usage: pcb.py <module> <outdir> [--import]
"""
import sys, os, importlib
sys.path.insert(0, '/work/gen')
import pcbnew
from kgen import build_pcb, add_zone
import build

modname, outdir = sys.argv[1], sys.argv[2]
m = importlib.import_module(modname)
if (sys.argv[3] if len(sys.argv) > 3 else 'place') == 'place':
    # regenerate schematic so symbol UUIDs match footprint paths
    m2, c = build.sch(modname, outdir)
else:
    c = m.circuit()
pcbpath = os.path.join(outdir, c.name + '.kicad_pcb')
dsn = os.path.join(outdir, c.name + '.dsn')
ses = os.path.join(outdir, c.name + '.ses')

stage = sys.argv[3] if len(sys.argv) > 3 else 'place'
if stage == 'place':
    texts = [(t, m.OX + x, m.OY + y, s, pcbnew.F_SilkS) for (t, x, y, s) in getattr(m, 'TEXTS', [])]
    slots = [(m.OX + a, m.OY + b, m.OX + cc, m.OY + d) for (a, b, cc, d) in getattr(m, 'SLOTS', [])]
    keep = [(m.OX + a, m.OY + b, m.OX + cc, m.OY + d, n) for (a, b, cc, d, n) in getattr(m, 'KEEPOUTS', [])]
    build_pcb(c, pcbpath, (m.OX, m.OY, m.OX + m.W, m.OY + m.H),
              holes=[(m.OX + x, m.OY + y) for x, y in m.HOLES], slots=slots, texts=texts, keepouts=keep)
    build.write_pro(m, c, outdir)
    print('placed', pcbpath)
elif stage == 'dsn':
    board = pcbnew.LoadBoard(pcbpath)
    board.SynchronizeNetsAndNetClasses(True)
    for fn in getattr(m, 'PRE_ROUTE', []):
        fn(board, pcbnew)
    board.Save(pcbpath)
    import shutil
    shutil.copy(pcbpath, pcbpath + '.prerouted')
    print('DSN export', pcbnew.ExportSpecctraDSN(board, dsn), dsn)
elif stage == 'import':
    import shutil
    shutil.copy(pcbpath + '.prerouted', pcbpath)
    board = pcbnew.LoadBoard(pcbpath)
    ok = pcbnew.ImportSpecctraSES(board, ses)
    print('SES import', ok)
    # remove autorouter segments that only duplicate locked copper of the same net
    def on_copper(t, pnt, pads):
        for o in board.GetTracks():
            if o.m_Uuid.AsString() == t.m_Uuid.AsString() or o.GetNetCode() != t.GetNetCode():
                continue
            if o.Type() == pcbnew.PCB_VIA_T or o.IsOnLayer(t.GetLayer()):
                if o.HitTest(pnt, 0):
                    return True
        return any(pd.GetNetCode() == t.GetNetCode() and pd.IsOnLayer(t.GetLayer()) and pd.HitTest(pnt) for pd in pads)
    allpads = [pd for fp in board.GetFootprints() for pd in fp.Pads()]
    dup = 0
    for t in list(board.GetTracks()):
        if t.Type() == pcbnew.PCB_VIA_T or t.IsLocked():
            continue
        a, b = t.GetStart(), t.GetEnd()
        mid = pcbnew.VECTOR2I((a.x + b.x) // 2, (a.y + b.y) // 2)
        if all(on_copper(t, q, allpads) for q in (a, b, mid)):
            locked_cover = any(o.IsLocked() and o.GetNetCode() == t.GetNetCode() and o.Type() != pcbnew.PCB_VIA_T
                               and o.IsOnLayer(t.GetLayer()) and o.HitTest(mid, 0) for o in board.GetTracks())
            if locked_cover:
                board.Delete(t)
                dup += 1
    seen = set()
    for t in list(board.GetTracks()):
        if t.Type() == pcbnew.PCB_VIA_T:
            continue
        a, b = (t.GetStart().x, t.GetStart().y), (t.GetEnd().x, t.GetEnd().y)
        key = (t.GetNetCode(), t.GetLayer(), min(a, b), max(a, b))
        if key in seen and not t.IsLocked():
            board.Delete(t)
            dup += 1
        seen.add(key)
    print('removed duplicate', dup)
    # remove dangling track stubs left by the autorouter
    for _ in range(5):
        pts = {}
        for t in board.GetTracks():
            if t.Type() == pcbnew.PCB_VIA_T:
                for L in (pcbnew.F_Cu, pcbnew.B_Cu):
                    pts.setdefault((t.GetNetCode(), L, t.GetStart().x, t.GetStart().y), []).append(t)
                continue
            for pnt in (t.GetStart(), t.GetEnd()):
                pts.setdefault((t.GetNetCode(), t.GetLayer(), pnt.x, pnt.y), []).append(t)
        pads = []
        for fp in board.GetFootprints():
            pads += list(fp.Pads())
        removed = 0
        for t in list(board.GetTracks()):
            if t.Type() == pcbnew.PCB_VIA_T or t.IsLocked():
                continue
            for pnt in (t.GetStart(), t.GetEnd()):
                k = (t.GetNetCode(), t.GetLayer(), pnt.x, pnt.y)
                others = [o for o in pts.get(k, []) if o.m_Uuid.AsString() != t.m_Uuid.AsString() and not (o.Type() != pcbnew.PCB_VIA_T and
                          o.GetStart() == t.GetStart() and o.GetEnd() == t.GetEnd())]
                onpad = any(pd.GetNetCode() == t.GetNetCode() and pd.HitTest(pnt) for pd in pads)
                if not others and not onpad and not on_copper(t, pnt, pads):
                    board.Delete(t)
                    removed += 1
                    break
        if not removed:
            break
        print('removed dangling', removed)
    for z in getattr(m, 'ZONES', []):
        net, layer, poly = z[:3]
        kw = z[3] if len(z) > 3 else {}
        lay = {'F': pcbnew.F_Cu, 'B': pcbnew.B_Cu}[layer]
        add_zone(board, net, lay, [(m.OX + x, m.OY + y) for x, y in poly], **kw)
    filler = pcbnew.ZONE_FILLER(board)
    filler.Fill(board.Zones())
    board.Save(pcbpath)
    print('saved', pcbpath)
