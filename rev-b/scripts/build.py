import sys, os, importlib
sys.path.insert(0, '/work/gen')
from kgen import write_project
NETCLASSES = {
    'Default': dict(clearance=0.2, track_width=0.3),
    'HV': dict(clearance=2.5, track_width=1.0, via_diameter=1.6, via_drill=0.8),
    'PWR': dict(clearance=0.25, track_width=1.0, via_diameter=1.0, via_drill=0.5),
}
def sch(modname, outdir):
    m = importlib.import_module(modname)
    c = m.circuit()
    c.check()
    os.makedirs(outdir, exist_ok=True)
    c.write_schematic(os.path.join(outdir, c.name + '.kicad_sch'), m.SCH_LAYOUT)
    write_pro(m, c, outdir)
    return m, c
def write_pro(m, c, outdir):
    pats = [('/' + n, 'HV') for n in getattr(m, 'HV_NETS', [])] + [('/' + n, 'PWR') for n in getattr(m, 'PWR_NETS', ['+5V', 'GND'])] + [(n, 'HV') for n in getattr(m, 'HV_EXTRA', [])]
    write_project(os.path.join(outdir, c.name + '.kicad_pro'), c.name, getattr(m, 'NETCLASSES', NETCLASSES), pats, getattr(m, 'RULES', None))
if __name__ == '__main__':
    m, c = sch(sys.argv[1], sys.argv[2])
    print('schematic written', c.name, len(c.parts), 'parts', len(c.nets()), 'nets')
