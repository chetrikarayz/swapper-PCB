import sys, importlib
sys.path.insert(0, "/work/gen")
import pcbnew, build
m, c = build.sch(sys.argv[1], sys.argv[2])
path = "%s/%s.kicad_pcb" % (sys.argv[2], c.name)
b = pcbnew.LoadBoard(path)
ids = {p.ref: p.uuid for p in c.parts}
for fp in b.GetFootprints():
    r = fp.GetReference()
    if r in ids:
        fp.SetPath(pcbnew.KIID_PATH("/" + ids[r]))
b.Save(path)
print("relinked", path)
