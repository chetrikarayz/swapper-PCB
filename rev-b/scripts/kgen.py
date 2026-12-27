"""Small KiCad 9 project generator: one netlist description -> schematic + PCB.

The schematic connects every pin with a net label (no wires), so the netlist
is exact and ERC-checkable. The PCB is built with the pcbnew Python API from
the same description, with footprint paths tied to the schematic symbols so
DRC schematic-parity passes.
"""
import copy, json, math, os, uuid
from sexp import Sym, parse, dump, find, find1

SYMDIR = '/usr/share/kicad/symbols/'
FPDIR = '/usr/share/kicad/footprints/'
LIBDIR = '/work/rev-b/lib'

_libcache = {}

def _lib(lib):
    if lib not in _libcache:
        path = os.path.join(LIBDIR, 'Swapper.kicad_sym') if lib == 'Swapper' else SYMDIR + lib + '.kicad_sym'
        _libcache[lib] = parse(open(path).read())
    return _libcache[lib]

def _rename_units(sym, old, new):
    for u in find(sym, 'symbol'):
        if isinstance(u[1], str) and u[1].startswith(old + '_'):
            u[1] = new + u[1][len(old):]

def lib_symbol(lib_id):
    """Flattened symbol definition named lib_id (for lib_symbols) and its pins."""
    lib, name = lib_id.split(':')
    t = _lib(lib)
    syms = {s[1]: s for s in find(t, 'symbol')}
    s = copy.deepcopy(syms[name])
    ext = find1(s, 'extends')
    if ext:
        parent = copy.deepcopy(syms[ext[1]])
        child_props = {p[1]: p for p in find(s, 'property')}
        out = [e for e in parent if not (isinstance(e, list) and e and e[0] == 'property')]
        props = []
        for p in find(parent, 'property'):
            props.append(child_props.pop(p[1], p))
        props += list(child_props.values())
        out = out[:2] + props + out[2:]
        _rename_units(out, ext[1], name)
        s = out
    s[1] = lib_id
    pins = []
    for u in find(s, 'symbol'):
        # unit name like Name_U_S
        un = u[1].rsplit('_', 2)
        unit = int(un[1]) if len(un) == 3 and un[1].isdigit() else 0
        for p in find(u, 'pin'):
            at = find1(p, 'at')
            pins.append(dict(num=str(find1(p, 'number')[1]), name=str(find1(p, 'name')[1]), etype=str(p[1]),
                             x=float(at[1]), y=float(at[2]), a=float(at[3]) if len(at) > 3 else 0.0,
                             length=float(find1(p, 'length')[1]), unit=unit))
    props = {p[1]: p for p in find(s, 'property')}
    return s, pins, props


def _rot(x, y, a):
    r = math.radians(a)
    return x * math.cos(r) - y * math.sin(r), x * math.sin(r) + y * math.cos(r)


class Part:
    def __init__(self, ref, sym, value, fp, nets, group='misc', srot=0, fields=None, pcb=None):
        self.ref, self.sym, self.value, self.fp = ref, sym, value, fp
        self.nets = {str(k): v for k, v in nets.items()}
        self.group, self.srot = group, srot
        self.fields = fields or {}
        self.pcb = pcb  # (x, y, rot[, 'B'])
        self.uuid = str(uuid.uuid4())


class Circuit:
    def __init__(self, name, title, rev='B'):
        self.name, self.title, self.rev = name, title, rev
        self.parts = []
        self.notes = []
        self.groups = []

    def add(self, *a, **k):
        p = Part(*a, **k)
        p.uuid = str(uuid.uuid5(uuid.NAMESPACE_URL, 'swapper/%s/%s' % (self.name, p.ref)))
        assert p.ref not in [q.ref for q in self.parts], p.ref
        self.parts.append(p)
        if p.group not in self.groups:
            self.groups.append(p.group)
        return p

    def nets(self):
        n = {}
        for p in self.parts:
            if p.ref.startswith('#'):
                continue
            for pin, net in p.nets.items():
                if net:
                    n.setdefault(net, []).append((p.ref, pin))
        return n

    def check(self):
        """Every library pin must be assigned (net name or None for no-connect)."""
        for p in self.parts:
            _, pins, _ = lib_symbol(p.sym)
            nums = {q['num'] for q in pins}
            missing = nums - set(p.nets)
            extra = set(p.nets) - nums
            assert not missing, (p.ref, 'unassigned pins', sorted(missing))
            assert not extra, (p.ref, 'unknown pins', sorted(extra))
        for net, conns in self.nets().items():
            if len(conns) < 2:
                print('WARNING single-pin net', net, conns)

    # ---------------------------------------------------------- schematic
    def write_schematic(self, path, groups_layout):
        root = str(uuid.uuid5(uuid.NAMESPACE_URL, 'swapper/%s/root' % self.name))
        self.root_uuid = root
        libsyms = {}
        items = []
        P = 2.54
        def snap(v):
            return round(v / 1.27) * 1.27
        for gname, (gx, gy, gw) in groups_layout.items():
            parts = [p for p in self.parts if p.group == gname]
            if not parts:
                continue
            items.append([Sym('text'), gname, [Sym('exclude_from_sim'), Sym('no')], [Sym('at'), gx, gy - 6, 0],
                          [Sym('effects'), [Sym('font'), [Sym('size'), 2.5, 2.5], [Sym('bold'), Sym('yes')]],
                           [Sym('justify'), Sym('left'), Sym('bottom')]], [Sym('uuid'), str(uuid.uuid4())]])
            cx, cy, rowh = gx, gy, 0
            for p in parts:
                sdef, pins, props = lib_symbol(p.sym)
                libsyms[p.sym] = sdef
                # bbox of pins after rotation, plus label allowance
                pts = [_rot(q['x'], q['y'], p.srot) for q in pins]
                xs = [a for a, b in pts] + [0]
                ys = [-b for a, b in pts] + [0]
                lab = max([len(p.nets.get(q['num']) or '') for q in pins] + [0]) * 1.3 + 3
                minx, maxx = min(xs) - lab, max(xs) + lab
                miny, maxy = min(ys) - 5, max(ys) + 5
                for q, (qx, qy) in zip(pins, pts):
                    a = (q['a'] + p.srot) % 360
                    if a in (90.0, 270.0):  # vertical pin -> label extends vertically
                        ln = len(p.nets.get(q['num']) or '') * 1.3 + 2
                        miny = min(miny, -qy - ln) if a == 270 else miny
                        maxy = max(maxy, -qy + ln) if a == 90 else maxy
                w, h = maxx - minx, maxy - miny
                if cx + w > gx + gw and cx > gx:
                    cx, cy, rowh = gx, cy + rowh + 8, 0
                X, Y = snap(cx - minx), snap(cy - miny)
                cx += w + 9
                rowh = max(rowh, h)
                inst = [Sym('symbol'), [Sym('lib_id'), p.sym], [Sym('at'), X, Y, p.srot], [Sym('unit'), 1],
                        [Sym('exclude_from_sim'), Sym('no')], [Sym('in_bom'), Sym('yes')], [Sym('on_board'), Sym('yes')],
                        [Sym('dnp'), Sym('no')], [Sym('uuid'), p.uuid]]
                fields = {'Reference': p.ref, 'Value': p.value, 'Footprint': p.fp,
                          'Datasheet': str(props['Datasheet'][2]) if 'Datasheet' in props else ''}
                fields.update(p.fields)
                for k, v in fields.items():
                    if k in props:
                        at = find1(props[k], 'at')
                        ox, oy = _rot(float(at[1]), float(at[2]), p.srot)
                    else:
                        ox, oy = 0, -2
                    hide = k not in ('Reference', 'Value')
                    eff = [Sym('effects'), [Sym('font'), [Sym('size'), 1.27, 1.27]]]
                    if hide:
                        eff.append([Sym('hide'), Sym('yes')])
                    inst.append([Sym('property'), k, v, [Sym('at'), snap(X + ox), snap(Y - oy), 0], eff])
                for q in pins:
                    inst.append([Sym('pin'), q['num'], [Sym('uuid'), str(uuid.uuid4())]])
                inst.append([Sym('instances'), [Sym('project'), self.name,
                             [Sym('path'), '/' + root, [Sym('reference'), p.ref], [Sym('unit'), 1]]]])
                items.append(inst)
                for q in pins:
                    qx, qy = _rot(q['x'], q['y'], p.srot)
                    px, py = X + qx, Y - qy
                    net = p.nets.get(q['num'])
                    if net is None:
                        items.append([Sym('no_connect'), [Sym('at'), px, py], [Sym('uuid'), str(uuid.uuid4())]])
                        continue
                    out = (q['a'] + p.srot + 180) % 360
                    just = 'left' if out in (0, 90) else 'right'
                    items.append([Sym('label'), net, [Sym('at'), px, py, out],
                                  [Sym('effects'), [Sym('font'), [Sym('size'), 1.27, 1.27]],
                                   [Sym('justify'), Sym(just), Sym('bottom')]],
                                  [Sym('uuid'), str(uuid.uuid4())]])
        ny = 20
        for n in self.notes:
            items.append([Sym('text'), n, [Sym('exclude_from_sim'), Sym('no')], [Sym('at'), 470, ny, 0],
                          [Sym('effects'), [Sym('font'), [Sym('size'), 1.6, 1.6]], [Sym('justify'), Sym('left'), Sym('top')]],
                          [Sym('uuid'), str(uuid.uuid4())]])
            ny += 6 + 2.4 * n.count('\n')
        sch = [Sym('kicad_sch'), [Sym('version'), 20250114], [Sym('generator'), 'eeschema'],
               [Sym('generator_version'), '9.0'], [Sym('uuid'), root], [Sym('paper'), 'A2'],
               [Sym('title_block'), [Sym('title'), self.title], [Sym('rev'), self.rev],
                [Sym('company'), 'Swapper'], [Sym('comment'), 1, 'Generated from rev-b/scripts (edit there, then regenerate)']],
               [Sym('lib_symbols')] + list(libsyms.values())] + items + [
               [Sym('sheet_instances'), [Sym('path'), '/', [Sym('page'), '1']]],
               [Sym('embedded_fonts'), Sym('no')]]
        open(path, 'w').write(dump(sch) + '\n')


# ---------------------------------------------------------------- project files
def write_project(path, name, netclasses, patterns, rules=None):
    classes = []
    base = dict(bus_width=12, clearance=0.2, diff_pair_gap=0.25, diff_pair_via_gap=0.25, diff_pair_width=0.2,
                line_style=0, microvia_diameter=0.3, microvia_drill=0.1, pcb_color='rgba(0, 0, 0, 0.000)',
                priority=2147483647, schematic_color='rgba(0, 0, 0, 0.000)', track_width=0.3,
                via_diameter=0.8, via_drill=0.4, wire_width=6)
    for i, (cname, c) in enumerate(netclasses.items()):
        d = dict(base)
        d.update(c)
        d['name'] = cname
        if cname != 'Default':
            d['priority'] = i
        classes.append(d)
    pro = json.load(open('/work/gen/template.kicad_pro'))
    pro['meta']['filename'] = name + '.kicad_pro'
    ds = pro['board']['design_settings']
    ds['rules'].update({'min_clearance': 0.2, 'min_track_width': 0.2, 'min_via_diameter': 0.6,
                        'min_through_hole_diameter': 0.3, 'min_hole_to_hole': 0.25,
                        'min_copper_edge_clearance': 0.5, 'min_hole_clearance': 0.25})
    ds['rule_severities'].update({'silk_overlap': 'ignore', 'silk_over_copper': 'ignore',
                                  'silk_edge_clearance': 'ignore', 'text_height': 'ignore',
                                  'text_thickness': 'ignore', 'lib_footprint_issues': 'ignore',
                                  'lib_footprint_mismatch': 'ignore', 'solder_mask_bridge': 'ignore'})
    ds['track_widths'] = [0.0, 0.3, 0.5, 1.0, 1.5, 2.0]
    pro['net_settings']['classes'] = classes
    pro['net_settings']['netclass_patterns'] = [{'netclass': c, 'pattern': p} for p, c in patterns]
    pro['erc']['rule_severities'].update({'lib_symbol_issues': 'ignore', 'lib_symbol_mismatch': 'ignore',
                                          'footprint_link_issues': 'ignore'})
    pro['boards'] = []
    pro['sheets'] = []
    pro['libraries'] = {'pinned_footprint_libs': [], 'pinned_symbol_libs': []}
    open(path, 'w').write(json.dumps(pro, indent=2) + '\n')
    d = os.path.dirname(path)
    open(os.path.join(d, 'sym-lib-table'), 'w').write(
        '(sym_lib_table\n\t(version 7)\n\t(lib (name "Swapper")(type "KiCad")(uri "${KIPRJMOD}/../lib/Swapper.kicad_sym")(options "")(descr "Swapper project parts"))\n)\n')
    open(os.path.join(d, 'fp-lib-table'), 'w').write(
        '(fp_lib_table\n\t(version 7)\n\t(lib (name "Swapper")(type "KiCad")(uri "${KIPRJMOD}/../lib/Swapper.pretty")(options "")(descr "Swapper project footprints"))\n)\n')
    if rules:
        open(os.path.join(d, name + '.kicad_dru'), 'w').write('(version 1)\n' + rules)


# ---------------------------------------------------------------- PCB
def build_pcb(circ, path, outline, holes=(), slots=(), texts=(), keepouts=()):
    import pcbnew
    board = pcbnew.BOARD()
    board.SetCopperLayerCount(2)
    nets = {}
    for n in sorted(circ.nets()):
        ni = pcbnew.NETINFO_ITEM(board, '/' + n)
        board.Add(ni)
        nets[n] = ni
    mm = pcbnew.FromMM
    for p in circ.parts:
        if not p.pcb:
            continue
        lib, fpname = p.fp.split(':')
        libpath = os.path.join(LIBDIR, 'Swapper.pretty') if lib == 'Swapper' else FPDIR + lib + '.pretty'
        fp = pcbnew.FootprintLoad(libpath, fpname)
        assert fp is not None, p.fp
        fp.SetReference(p.ref)
        fp.SetValue(p.value)
        fp.SetFPIDAsString(p.fp)
        fp.SetPath(pcbnew.KIID_PATH('/' + p.uuid))
        fp.SetSheetname('/')
        fp.SetSheetfile(circ.name + '.kicad_sch')
        board.Add(fp)
        x, y, rot = p.pcb[:3]
        side = p.pcb[3] if len(p.pcb) > 3 else 'F'
        fp.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y)))
        if side == 'B':
            fp.Flip(fp.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
        fp.SetOrientationDegrees(rot)
        _, spins, _ = lib_symbol(p.sym)
        pname = {q['num']: q['name'] for q in spins}
        for pad in fp.Pads():
            num = pad.GetNumber()
            if num == '' or num not in p.nets:
                continue
            net = p.nets.get(num)
            if net is None:
                nm = pname.get(num, '~')
                ncname = 'unconnected-(%s-%sPad%s)' % (p.ref, '' if nm in ('~', '') else nm + '-', num)
                ni = board.FindNet(ncname)
                if ni is None:
                    ni = pcbnew.NETINFO_ITEM(board, ncname)
                    board.Add(ni)
                pad.SetNet(ni)
                continue
            pad.SetNet(nets[net])
        # keep reference text small and on silk
        fp.Reference().SetTextSize(pcbnew.VECTOR2I(mm(1.0), mm(1.0)))
        fp.Reference().SetTextThickness(mm(0.15))
    def seg(x1, y1, x2, y2, layer=pcbnew.Edge_Cuts, w=0.1):
        s = pcbnew.PCB_SHAPE(board)
        s.SetShape(pcbnew.SHAPE_T_SEGMENT)
        s.SetStart(pcbnew.VECTOR2I(mm(x1), mm(y1)))
        s.SetEnd(pcbnew.VECTOR2I(mm(x2), mm(y2)))
        s.SetLayer(layer)
        s.SetWidth(mm(w))
        board.Add(s)
    def rect(x1, y1, x2, y2, layer=pcbnew.Edge_Cuts, w=0.1):
        s = pcbnew.PCB_SHAPE(board)
        s.SetShape(pcbnew.SHAPE_T_RECT)
        s.SetStart(pcbnew.VECTOR2I(mm(x1), mm(y1)))
        s.SetEnd(pcbnew.VECTOR2I(mm(x2), mm(y2)))
        s.SetLayer(layer)
        s.SetWidth(mm(w))
        board.Add(s)
    x1, y1, x2, y2 = outline
    rect(x1, y1, x2, y2)
    for (sx1, sy1, sx2, sy2) in slots:
        rect(sx1, sy1, sx2, sy2)
    for (hx, hy) in holes:
        fp = pcbnew.FootprintLoad(FPDIR + 'MountingHole.pretty', 'MountingHole_3.2mm_M3')
        fp.SetPosition(pcbnew.VECTOR2I(mm(hx), mm(hy)))
        fp.SetReference('H%d' % (holes.index((hx, hy)) + 1))
        fp.Reference().SetVisible(False)
        fp.SetBoardOnly(True)
        board.Add(fp)
    for (t, tx, ty, size, layer) in texts:
        txt = pcbnew.PCB_TEXT(board)
        txt.SetText(t)
        txt.SetPosition(pcbnew.VECTOR2I(mm(tx), mm(ty)))
        txt.SetLayer(layer)
        txt.SetTextSize(pcbnew.VECTOR2I(mm(size), mm(size)))
        txt.SetTextThickness(mm(size * 0.15))
        board.Add(txt)
    for (kx1, ky1, kx2, ky2, name) in keepouts:
        z = pcbnew.ZONE(board)
        z.SetIsRuleArea(True)
        z.SetZoneName(name)
        z.SetDoNotAllowTracks(True)
        z.SetDoNotAllowVias(True)
        z.SetDoNotAllowPads(False)
        (getattr(z, "SetDoNotAllowZoneFills", None) or getattr(z, "SetDoNotAllowCopperPour"))(True)
        z.SetDoNotAllowFootprints(False)
        ls = pcbnew.LSET()
        ls.AddLayer(pcbnew.F_Cu)
        ls.AddLayer(pcbnew.B_Cu)
        z.SetLayerSet(ls)
        o = z.Outline()
        o.NewOutline()
        for (px, py) in ((kx1, ky1), (kx2, ky1), (kx2, ky2), (kx1, ky2)):
            o.Append(mm(px), mm(py))
        board.Add(z)
    board.Save(path)
    return board


def add_zone(board, net, layer, poly, clearance=0.4, min_width=0.3, priority=0, thermal_gap=0.5, spoke=0.5,
             name=''):
    import pcbnew
    mm = pcbnew.FromMM
    z = pcbnew.ZONE(board)
    z.SetLayer(layer)
    z.SetNet(board.FindNet('/' + net))
    z.SetLocalClearance(mm(clearance))
    z.SetMinThickness(mm(min_width))
    z.SetAssignedPriority(priority)
    z.SetThermalReliefGap(mm(thermal_gap))
    z.SetThermalReliefSpokeWidth(mm(spoke))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
    z.SetZoneName(name)
    o = z.Outline()
    o.NewOutline()
    for (px, py) in poly:
        o.Append(mm(px), mm(py))
    board.Add(z)
    return z
