"""Generates the DPS swapper v2 schematic sheets and wiring diagram (SVG + PNG).

Run: PYTHONPATH=/projects/sandbox/.hwtools python3 gen.py <outdir>
"""
import sys
import schemdraw
import schemdraw.elements as elm

schemdraw.use('svg')
OUT = sys.argv[1] if len(sys.argv) > 1 else '.'
FS = 11
MAINS = '#c00000'   # 230 V nets
ISO = '#7030a0'     # isolated feedback side
BLK = 'black'
LOC = {0: 'right', 180: 'left', 90: 'top', 270: 'bottom'}


def L(d, a, b, color=BLK):
    return d.add(elm.Line(color=color).at(a).to(b))


def W(d, a, b, shape='-|', color=BLK):
    return d.add(elm.Wire(shape, color=color).at(a).to(b))


def dot(d, p, color=BLK):
    d.add(elm.Dot(color=color).at(p))


def net(d, p, theta, name, color=BLK, length=0.6):
    """Stub with an open-circle net flag. Same name on any sheet = same net."""
    ln = d.add(elm.Line(theta=theta, color=color).at(p).length(length))
    d.add(elm.Dot(open=True, color=color).at(ln.end)
          .label(name, loc=LOC[theta % 360], fontsize=FS, color=color))


def term(d, p, name, loc='left', color=BLK):
    """Board connector pin (screw terminal / header)."""
    d.add(elm.Dot(open=True, radius=0.15, color=color).at(p)
          .label(name, loc=loc, fontsize=FS, color=color))


def gnd(d, p, length=0.0):
    if length:
        p = d.add(elm.Line().at(p).down().length(length)).end
    d.add(elm.Ground().at(p))


def text(d, p, s, size=FS, color=BLK, halign='left'):
    d.add(elm.Label().at(p).label(s, fontsize=size, color=color, halign=halign))


def cap_down(d, p, lbl, polar=False, length=1.5, color=BLK):
    c = d.add(elm.Capacitor(polar=polar, color=color).at(p).down().length(length)
              .label(lbl, loc='bottom', fontsize=FS - 1, ofst=0.15))
    gnd(d, c.end)
    dot(d, p, color)
    return c


def box(d, x1, y1, x2, y2, ls='-', lw=1.0, color=BLK):
    for a, b in [((x1, y1), (x2, y1)), ((x2, y1), (x2, y2)), ((x2, y2), (x1, y2)), ((x1, y2), (x1, y1))]:
        d.add(elm.Line(ls=ls, lw=lw, color=color).at(a).to(b))


def save(d, name):
    d.save(f'{OUT}/{name}.svg')
    import cairosvg
    cairosvg.svg2png(url=f'{OUT}/{name}.svg', write_to=f'{OUT}/{name}.png',
                     output_width=2400, background_color='white')


# ======================================================================
# Sheet 1: mains input, 5 V supply, filtered branches, modem power switch
# ======================================================================
def sheet_power():
    d = schemdraw.Drawing(show=False, fontsize=FS)
    text(d, (0, 10.5), 'Sheet 1 - Mains input, 5 V supply and filtered branches', 16)
    text(d, (0, 9.8), 'Red = 230 V AC. Keep >= 6 mm creepage + a routed slot between red and black copper.', 10)

    # --- mains in
    term(d, (0, 6), 'J1.1  L', color=MAINS)
    term(d, (0, 2), 'J1.2  N', color=MAINS)
    L(d, (0, 6), (1.5, 6), MAINS); dot(d, (1.5, 6), MAINS)
    d.add(elm.Fuse(color=MAINS).at((1.5, 6)).to((4.5, 6)).label('F1  T1A 250V\n(5x20 holder)', fontsize=FS - 1))
    dot(d, (4.5, 6), MAINS)
    d.add(elm.ResistorVar(color=MAINS).at((4.5, 6)).to((4.5, 2))
          .label('RV1\nMOV 275VAC\n(10D471K)', loc='bottom', fontsize=FS - 1, ofst=0.3))
    L(d, (0, 2), (7, 2), MAINS); dot(d, (4.5, 2), MAINS)
    L(d, (4.5, 6), (7, 6), MAINS)

    hlk = d.add(elm.Ic(pins=[elm.IcPin(name='AC L', side='left', slot='2/2', anchorname='ACL'),
                             elm.IcPin(name='AC N', side='left', slot='1/2', anchorname='ACN'),
                             elm.IcPin(name='+Vo', side='right', slot='2/2', anchorname='VP'),
                             elm.IcPin(name='-Vo', side='right', slot='1/2', anchorname='VN')],
                       size=(3, 5), color=BLK)
                .anchor('ACL').at((7.5, 6)).label('PS1  HLK-20M05\n5 V 4 A', loc='top', fontsize=FS))
    L(d, (7, 6), hlk.ACL, MAINS)
    W(d, (7, 2), hlk.ACN, '-', MAINS)

    # contactor-coil feed
    L(d, (1.5, 6), (1.5, 8.5), MAINS)
    d.add(elm.Fuse(color=MAINS).at((1.5, 8.5)).to((4.5, 8.5))
          .label('F2  T2A 250V (contactor coils)', fontsize=FS - 1))
    net(d, (4.5, 8.5), 0, 'L_COIL  (Sheet 2)', MAINS)
    net(d, (2.5, 2), 270, 'N  (Sheet 2)', MAINS, 1.0)
    dot(d, (2.5, 2), MAINS)

    # --- 5 V main node
    vp = hlk.VP
    L(d, vp, (17, vp.y))
    cap_down(d, (11.5, vp.y), 'C1\n1000uF\n16V', polar=True)
    cap_down(d, (13.3, vp.y), 'C2\n100nF')
    d.add(elm.DiodeTVS().at((15.1, vp.y)).theta(-90).length(1.5)
          .label('D1\nSMBJ5.0A', loc='bottom', fontsize=FS - 1, ofst=0.15))
    gnd(d, (15.1, vp.y - 1.5)); dot(d, (15.1, vp.y))
    text(d, (11.0, vp.y + 0.5), '+5V_MAIN', FS)
    L(d, hlk.VN, (12.0, hlk.VN.y)); gnd(d, (12.0, hlk.VN.y))
    text(d, (12.5, hlk.VN.y - 0.4), 'STAR GROUND: every GND return\n(relay, ESP32, modem) meets here', 9)

    # --- three branches from +5V_MAIN
    x0 = 17
    dot(d, (x0, vp.y))
    L(d, (x0, 9.0), (x0, -1.0))
    def branch(y, fb, cl, cbig, csmall, endx):
        L(d, (x0, y), (x0 + 0.8, y))
        d.add(elm.Inductor2(loops=2).at((x0 + 0.8, y)).to((x0 + 2.6, y)).label(fb, fontsize=FS - 1))
        L(d, (x0 + 2.6, y), (endx, y))
        cap_down(d, (x0 + 3.4, y), cl + '\n' + cbig, polar=True)
        cap_down(d, (x0 + 5.2, y), csmall)
    branch(9.0, 'FB1 600R@100MHz 3A', 'C3', '470uF\n10V', 'C4\n100nF', x0 + 7)
    net(d, (x0 + 7, 9.0), 0, '+5V_RLY  (relay coils, ULN2003 COM)')
    branch(vp.y, 'FB2 600R@100MHz 2A', 'C5', '1000uF\n10V', 'C6\n100nF', x0 + 7)
    net(d, (x0 + 7, vp.y), 0, '+5V_ESP  (ESP32 5V pin, PS2 VIN)')

    # modem branch: filter, then soft-start high-side switch
    y = -1.0
    branch(y, 'FB3 600R@100MHz 3A', 'C7', '1000uF\n10V\nlow-ESR', 'C8\n100nF', x0 + 9.5)
    text(d, (x0 + 2.8, y + 0.5), '+5V_GSM_IN', FS - 1)
    S = (x0 + 9.5, y)
    q1 = d.add(elm.PFet(bulk=False).anchor('source').at(S).theta(-90).flip())
    text(d, (S[0] - 0.3, y + 1.1), 'Q1 AO4407A (P-MOSFET)', FS - 1)
    text(d, (S[0] - 0.1, y - 0.5), 'S', 9); text(d, (S[0] + 1.3, y - 0.5), 'D', 9)
    D = q1.drain
    L(d, D, (D.x + 6.5, D.y))
    cap_down(d, (D.x + 1.6, D.y), 'C9\n470uF\n10V', polar=True)
    cap_down(d, (D.x + 3.4, D.y), 'C10\n100nF')
    net(d, (D.x + 6.5, D.y), 0, '+5V_GSM  (J5.2 modem 5V)')
    G = q1.gate
    GN = (G.x, G.y - 0.9)
    L(d, G, GN); dot(d, GN)
    # R5 / C11 between source and gate
    xr, xc = x0 + 7.0, x0 + 8.3
    dot(d, (xr, y)); dot(d, (xc, y))
    d.add(elm.Resistor().at((xr, y)).to((xr, GN[1])).label('R5\n100k', loc='bottom', fontsize=FS - 1))
    d.add(elm.Capacitor().at((xc, y)).to((xc, GN[1])).label('C11\n1uF', loc='bottom', fontsize=FS - 1))
    L(d, (xr, GN[1]), GN); dot(d, (xc, GN[1]))
    r6 = d.add(elm.Resistor().at(GN).to((GN[0], GN[1] - 1.6)).label('R6\n10k', loc='bottom', fontsize=FS - 1))
    q2 = d.add(elm.NFet(bulk=False).anchor('drain').at(r6.end).theta(0).reverse()
               .label('Q2\n2N7002', loc='right', fontsize=FS - 1, ofst=0.5))
    gnd(d, q2.source)
    gq = q2.gate
    nx = gq.x - 1.2
    L(d, gq, (nx, gq.y)); dot(d, (nx, gq.y))
    d.add(elm.Resistor().at((nx, gq.y)).to((nx, gq.y - 1.8)).label('R7\n10k', loc='bottom', fontsize=FS - 1))
    d.add(elm.Vdd().at((nx, gq.y - 1.8)).theta(-90).label('+3V3', fontsize=FS - 1)) if False else None
    net(d, (nx, gq.y - 1.8), 270, '+3V3', length=0.3)
    d.add(elm.Resistor().at((nx, gq.y)).to((nx - 2.2, gq.y)).label('R8 100R', fontsize=FS - 1))
    net(d, (nx - 2.2, gq.y), 180, 'MODEM_PWR  (ESP32 GPIO25)')
    text(d, (0, -6.5),
         'Modem power switch: GPIO25 HIGH, or floating while the ESP32 boots (R7 pull-up) -> Q2 on -> Q1 on -> modem powered.\n'
         'Firmware drives GPIO25 LOW for 3 s to cut the modem power completely (hard reset of a frozen modem).\n'
         'R5/C11 slow Q1 turn-on to ~10 ms so the modem input caps cannot pull +5V_MAIN down when power returns.', 10)
    return d


# ======================================================================
# Sheet 2: relay driver, hardware interlock, contactor coil snubbers
# ======================================================================
def sheet_relays():
    d = schemdraw.Drawing(show=False, fontsize=FS)
    text(d, (0, 17.0), 'Sheet 2 - Relay driver, hardware interlock, contactor coil suppression', 16)
    text(d, (0, 16.3), 'K1-K3: Omron G5LE-14-DC5 (SPDT, 10 A 250 VAC). Relay contacts switch the phase (L_COIL) to the 230 VAC contactor coils.', 10)

    # --- ULN2003A (pins listed bottom-to-top on each side)
    uln = d.add(elm.Ic(pins=[elm.IcPin(name='IN3', pin='3', side='left', anchorname='IN3'),
                             elm.IcPin(name='IN2', pin='2', side='left', anchorname='IN2'),
                             elm.IcPin(name='IN1', pin='1', side='left', anchorname='IN1'),
                             elm.IcPin(name='OUT3', pin='14', side='right', anchorname='O3'),
                             elm.IcPin(name='OUT2', pin='15', side='right', anchorname='O2'),
                             elm.IcPin(name='OUT1', pin='16', side='right', anchorname='O1'),
                             elm.IcPin(name='GND', pin='8', side='bottom', anchorname='GND'),
                             elm.IcPin(name='COM', pin='9', side='top', anchorname='COM')],
                       size=(3, 4.5), pinspacing=1.2).at((6, 9)))
    text(d, (uln.IN1.x - 0.2, uln.COM.y + 0.9), 'U1  ULN2003A', FS)
    for pin, nm in [('IN1', 'RELAY_R  (GPIO18)'), ('IN2', 'RELAY_Y  (GPIO17)'), ('IN3', 'RELAY_B  (GPIO16)')]:
        net(d, getattr(uln, pin), 180, nm, length=1.5)
    gnd(d, uln.GND, 0.8)
    text(d, (uln.GND.x + 0.3, uln.GND.y - 0.5), 'pin 8: own wide track to STAR GND', 9)
    L(d, uln.COM, (uln.COM.x, 14.5))
    net(d, (uln.COM.x, 14.5), 180, '+5V_RLY', length=0.8)
    text(d, (0, 13.4), 'U1 pin 9 (COM) MUST go to +5V_RLY,\nor its flyback diodes do nothing.', 9)

    # --- relay coils: OUT1 -> nearest column, so no wires cross
    rail = 14.5
    cols = [12.0, 14.5, 17.0]
    for (o, lbl), x in zip([('O1', 'K1 coil (R)'), ('O2', 'K2 coil (Y)'), ('O3', 'K3 coil (B)')], cols):
        p = getattr(uln, o)
        L(d, p, (x, p.y))
        L(d, (x, p.y), (x, rail - 2.0))
        d.add(elm.Inductor2(loops=3).at((x, rail - 2.0)).to((x, rail))
              .label(lbl, loc='bottom', fontsize=FS - 1, ofst=0.2))
        dot(d, (x, rail))
    L(d, (cols[0], rail), (cols[-1] + 1.0, rail))
    net(d, (cols[-1] + 1.0, rail), 0, '+5V_RLY')

    # --- pull-downs (same net names as above)
    text(d, (0, 4.3), 'Pull-downs: keep relays OFF while the ESP32 boots', 9)
    for i, nm in enumerate(['RELAY_R', 'RELAY_Y', 'RELAY_B']):
        x = 0.8 + i * 3.2
        net(d, (x, 3.4), 90, nm, length=0.3)
        d.add(elm.Resistor().at((x, 3.4)).down().length(1.4).label(f'R{9 + i}\n10k', loc='bottom', fontsize=9))
        gnd(d, (x, 2.0))

    # --- contact chain (hardware interlock)
    y = -6.0
    text(d, (0, y - 2.3), 'Hardware interlock (contacts drawn de-energised): phase reaches K2 only through K1 NC, and K3 only through K2 NC.', 10, MAINS)
    text(d, (0, y - 2.9), 'So only ONE contactor coil can ever be live, even if the firmware or a driver transistor fails. Priority R > Y > B.', 10, MAINS)
    net(d, (1.0, y), 180, 'L_COIL  (F2)', MAINS)
    xn = 0.0
    nbus = 3.5 + y + 3.0   # N bus height
    nbus = y + 6.0
    coms = [1.0, 7.5, 14.0]
    outs = ['COIL_R', 'COIL_Y', 'COIL_B']
    for i, (cx, outn) in enumerate(zip(coms, outs)):
        com = (cx, y)
        nc = (cx + 2.0, y)
        no = (cx + 2.0, y + 1.2)
        d.add(elm.Dot(open=True, color=MAINS).at(com))
        d.add(elm.Dot(open=True, color=MAINS).at(nc))
        d.add(elm.Dot(open=True, color=MAINS).at(no))
        L(d, (cx + 0.12, y + 0.05), (cx + 1.85, y + 0.05), MAINS)   # blade resting on NC
        box(d, cx - 0.4, y - 1.0, cx + 2.9, y + 1.8, ls='--', lw=0.8)
        text(d, (cx - 0.3, y + 2.0) if False else (cx - 0.3, y + 1.45), f'K{i + 1} contacts', 8)
        text(d, (cx - 0.5, y - 0.6), 'COM', 9, MAINS)
        text(d, (nc[0] - 0.2, y - 0.6), 'NC', 9, MAINS)
        text(d, (no[0] + 0.25, no[1]), 'NO', 9, MAINS)
        if i < 2:
            L(d, nc, (coms[i + 1][0] if False else coms[i + 1], y), MAINS)
        else:
            d.add(elm.NoConnect(color=MAINS).at(nc))
        # coil output node and suppression to N
        node = (no[0], y + 2.5)
        L(d, no, node, MAINS); dot(d, node, MAINS)
        r = d.add(elm.Resistor(color=MAINS).at(node).to((node[0], node[1] + 1.6))
                  .label(f'R{12 + i}\n100R 1W', loc='bottom', fontsize=9))
        c = d.add(elm.Capacitor(color=MAINS).at(r.end).to((node[0], nbus))
                  .label(f'C{12 + i}\n100nF X2', loc='bottom', fontsize=9))
        mx = node[0] + 1.9
        L(d, node, (mx, node[1]), MAINS); dot(d, (mx, node[1]), MAINS)
        d.add(elm.ResistorVar(color=MAINS).at((mx, node[1])).to((mx, nbus))
              .label(f'RV{2 + i}\n275VAC', loc='bottom', fontsize=9))
        dot(d, (node[0], nbus), MAINS); dot(d, (mx, nbus), MAINS)
        L(d, (mx, node[1]), (mx + 1.6, node[1]), MAINS)
        term(d, (mx + 1.6, node[1]), f'J2.{i + 1}\n{outn}', 'bottom', MAINS)
    L(d, (coms[0] + 2.0, nbus), (coms[-1] + 5.5, nbus), MAINS)
    term(d, (coms[-1] + 5.5, nbus), 'J2.4  N (all coil A2)', 'right', MAINS)
    net(d, (coms[0] + 2.0, nbus), 180, 'N', MAINS)
    text(d, (0, y - 3.9),
         'RC snubber (R12-R14 + C12-C14) and MOV (RV2-RV4) sit across each contactor coil (coil output to N), NOT across the relay\n'
         'contacts, so their leakage can never hold a contactor in. Fit them on the board AND/OR as plug-on modules at the contactor A1/A2.', 9, MAINS)
    return d


# ======================================================================
# Sheet 3: isolated contactor feedback
# ======================================================================
def sheet_feedback():
    d = schemdraw.Drawing(show=False, fontsize=FS)
    text(d, (0, 9.5), 'Sheet 3 - Isolated contactor feedback (replaces the direct GND loop to the panel)', 16)
    text(d, (0, 8.8), 'Purple = isolated side (ISO_5V / ISO_0V). It must NOT connect to board GND anywhere.', 10, ISO)

    ps = d.add(elm.Ic(pins=[elm.IcPin(name='VIN', pin='1', side='left', slot='2/2', anchorname='VIN'),
                            elm.IcPin(name='GND', pin='2', side='left', slot='1/2', anchorname='GND'),
                            elm.IcPin(name='+VO', pin='6', side='right', slot='2/2', anchorname='VO'),
                            elm.IcPin(name='0V', pin='4', side='right', slot='1/2', anchorname='OV')],
                      size=(3, 2.4))
               .anchor('VIN').at((-2, 7)).label('PS2  B0505S-1WR3\nisolated 5V/5V 1W', loc='top', fontsize=FS))
    net(d, ps.VIN, 180, '+5V_ESP')
    gnd(d, ps.GND, 0.6)
    XR, X0, XT = 4.0, 2.5, 5.0          # ISO_5V rail, ISO_0V rail, field terminals
    L(d, ps.VO, (XR, ps.VO.y), ISO); dot(d, (3.2, ps.VO.y), ISO)
    text(d, (XR - 0.4, ps.VO.y + 0.4), 'ISO_5V', FS, ISO)
    L(d, ps.OV, (X0, ps.OV.y), ISO); dot(d, (X0, ps.OV.y), ISO)
    d.add(elm.Capacitor(color=ISO).at((3.2, ps.VO.y)).to((3.2, ps.OV.y - 0.0)).label('C15\n10uF', loc='top', fontsize=9))
    L(d, (3.2, ps.OV.y), (X0, ps.OV.y), ISO)
    text(d, (X0 - 1.2, ps.OV.y - 0.6), 'ISO_0V', FS, ISO)

    chans = [('R', 'FB_R  (GPIO36)', 'J3.2'), ('Y', 'FB_Y  (GPIO39)', 'J3.3'), ('B', 'FB_B  (GPIO34)', 'J3.4')]
    prev = (XR, ps.VO.y)
    for i, (ph, gpio, jp) in enumerate(chans):
        y = 3.0 - i * 3.6
        L(d, prev, (XR, y), ISO); dot(d, (XR, y), ISO); prev = (XR, y)
        r = d.add(elm.Resistor(color=ISO).at((XR, y)).to((XR + 2.4, y)).label(f'R{15 + i}  680R', fontsize=9))
        oc = d.add(elm.Optocoupler().anchor('anode').at((r.end.x + 0.45, y))
                   .label(f'U{2 + i}  PC817', loc='top', fontsize=FS - 1, ofst=0.2))
        L(d, r.end, oc.anode, ISO)
        L(d, oc.cathode, (XT, oc.cathode.y), ISO)
        term(d, (XT, oc.cathode.y), f'{jp}\nFB_{ph}', 'bottom', ISO)
        col, emi = oc.collector, oc.emitter
        L(d, col, (col.x + 2.5, col.y)); dot(d, (col.x + 1.2, col.y)); dot(d, (col.x + 2.2, col.y))
        d.add(elm.Resistor().at((col.x + 1.2, col.y)).up().length(1.3).label(f'R{18 + i}\n10k', loc='bottom', fontsize=9))
        net(d, (col.x + 1.2, col.y + 1.3), 90, '+3V3', length=0.3)
        cfb = d.add(elm.Capacitor().at((col.x + 2.2, col.y)).down().length(1.4)
                    .label(f'C{16 + i}\n100nF', loc='bottom', fontsize=9))
        gnd(d, cfb.end)
        net(d, (col.x + 2.5, col.y), 0, gpio)
        L(d, emi, (emi.x, emi.y - 0.6)); gnd(d, (emi.x, emi.y - 0.6))
    L(d, (X0, ps.OV.y), (X0, -8.5), ISO)
    term(d, (X0, -8.5), 'J3.1  FB_COM (ISO_0V)', 'bottom', ISO)
    text(d, (7.5, -7.8),
         'Contactor closed -> its aux NO contact joins FB_x to FB_COM -> LED on (~5.6 mA)\n'
         '-> PC817 output pulls the GPIO LOW. LOW = closed, as the firmware\n'
         'expects (FEEDBACK_ON LOW). GPIO34/36/39 have no internal pull-up and\n'
         'are NOT 5 V tolerant: R18-R20 go to +3V3 only.\n'
         'C15 sits between ISO_5V and ISO_0V. Nothing purple may touch board GND.', 9)
    return d


# ======================================================================
# Sheet 4: ESP32 DevKit, modem, PZEM, status LED
# ======================================================================
def sheet_esp():
    d = schemdraw.Drawing(show=False, fontsize=FS)
    text(d, (0, 14.0), 'Sheet 4 - ESP32-DevKitC-32U, A7672S module, PZEM-004T', 16)
    text(d, (0, 13.3), 'GPIOs match the current firmware (main, FW 1.5.x). GPIO25 is new (modem power switch).', 10)
    left = ['5V', 'GND', 'GPIO36 (VP)', 'GPIO39 (VN)', 'GPIO34', 'GPIO32', 'GPIO33', 'GPIO25',
            'GPIO26', 'GPIO27']
    right = ['3V3', 'GND', 'GPIO18', 'GPIO17', 'GPIO16', 'GPIO2']
    pins = [elm.IcPin(name=n, side='left', anchorname=f'L{i}') for i, n in enumerate(left)]
    pins += [elm.IcPin(name=n, side='right', anchorname=f'R{i}') for i, n in enumerate(right)]
    esp = d.add(elm.Ic(pins=pins, size=(4.5, 10.5), pinspacing=1.0)
                .at((10, 0)).label('U5  ESP32-DevKitC-32U\n(2 x 19 female headers)\nonly used pins shown',
                                   loc='top', fontsize=FS, ofst=0.3))
    lnets = ['+5V_ESP', 'GND', 'FB_R', 'FB_Y', 'FB_B', 'GSM_TXD (ESP TX)', 'GSM_RXD (ESP RX)',
             'MODEM_PWR', 'PZEM_TXD (ESP TX)', 'PZEM_RXD (ESP RX)']
    for i, n in enumerate(lnets):
        p = getattr(esp, f'L{i}')
        if n == 'GND':
            L(d, p, (p.x - 0.8, p.y)); gnd(d, (p.x - 0.8, p.y))
        else:
            net(d, p, 180, n, length=0.8)
    rnets = [None, 'GND', 'RELAY_R', 'RELAY_Y', 'RELAY_B', None]
    for i, n in enumerate(rnets):
        p = getattr(esp, f'R{i}')
        if n == 'GND':
            L(d, p, (p.x + 0.8, p.y)); gnd(d, (p.x + 0.8, p.y))
        elif n:
            net(d, p, 0, n, length=0.8)
    p = esp.R5
    d.add(elm.Resistor().at(p).right().length(1.6).label('R21 1k', fontsize=9))
    d.add(elm.LED().right().length(1.4).label('LED1 status', fontsize=9))
    gnd(d, d.here)
    L(d, esp.R0, (esp.R0.x + 2.6, esp.R0.y))
    cap_down(d, (esp.R0.x + 1.4, esp.R0.y), 'C19\n10uF')
    net(d, (esp.R0.x + 2.6, esp.R0.y), 0, '+3V3  (DevKit 3V3 output)')

    # Modem header J5
    x = 23
    text(d, (x - 0.5, 9.6), 'J5  A7672S 4G module (5-pin header)', 12)
    j5 = [('J5.1  GND', None), ('J5.2  5V', '+5V_GSM'), ('J5.3  VDD (3.3V I/O ref)', '+3V3'),
          ('J5.4  RX  (modem input)', 'GSM_TXD (ESP TX)'), ('J5.5  TX  (modem output)', 'GSM_RXD (ESP RX)')]
    for i, (lab, n) in enumerate(j5):
        y = 8.6 - i * 1.0
        term(d, (x + 3.0, y), lab, 'right')
        if n is None:
            L(d, (x + 3.0, y), (x + 1.5, y)); gnd(d, (x + 1.5, y))
        else:
            L(d, (x + 3.0, y), (x + 2.4, y))
            net(d, (x + 2.4, y), 180, n, length=0.6)
    text(d, (x - 0.5, 3.2), 'Place C9/C10 (Sheet 1) right at J5.2/J5.1.\n'
         'Antenna (IPEX) cable to an external antenna\noutside the metal panel, away from contactors.', 9)

    # PZEM header J4
    text(d, (x - 0.5, 0.6), 'J4  PZEM-004T v3 (TTL side)', 12)
    j4 = [('J4.1  VCC (fed 3.3 V)', '+3V3'), ('J4.2  RX', 'PZEM_TXD (ESP TX)'), ('J4.3  TX', 'PZEM_RXD (ESP RX)'),
          ('J4.4  GND', None)]
    for i, (lab, n) in enumerate(j4):
        y = -0.4 - i * 1.0
        term(d, (x + 3.0, y), lab, 'right')
        if n is None:
            L(d, (x + 3.0, y), (x + 1.5, y)); gnd(d, (x + 1.5, y))
        else:
            L(d, (x + 3.0, y), (x + 2.4, y))
            net(d, (x + 2.4, y), 180, n, length=0.6)
    text(d, (x - 0.5, -4.6), 'PZEM TTL side is powered from +3V3 so its TX\nnever drives 5 V into GPIO27 (not 5 V tolerant).\n'
         'Its TTL interface is opto-isolated from the mains side.', 9)
    return d


# ======================================================================
# Wiring diagram: panel
# ======================================================================
def wiring():
    d = schemdraw.Drawing(show=False, fontsize=FS)
    text(d, (0, 15.5), 'Panel wiring - DPS swapper v2', 16)
    text(d, (0, 14.8), 'Red = 230 V coil circuit. Purple = isolated feedback loop (NOT board GND). Wires that cross without a dot are not connected.', 10)
    phases = [('R', '#d00000'), ('Y', '#c8a000'), ('B', '#0050c8')]
    bases = [1.0, 9.0, 17.0]
    out_y = 4.5
    # contactors
    for (ph, col), x in zip(phases, bases):
        box(d, x, 6.0, x + 5.0, 11.0)
        text(d, (x + 1.6, 10.4), f'KM-{ph}', 12)
        text(d, (x + 1.6, 9.7), 'contactor', 9)
        text(d, (x + 1.6, 9.1), '230 VAC coil', 9)
        net(d, (x + 1.0, 11.0), 90, f'Phase {ph} in (1L1)', col, 1.8)
        L(d, (x + 1.0, 6.0), (x + 1.0, out_y), col); dot(d, (x + 1.0, out_y), col)
        text(d, (x + 1.15, 5.6), '2T1', 9)
        for t, yy, c in [('A1', 10.0, MAINS), ('A2', 9.0, MAINS), ('13', 8.0, ISO), ('14', 7.0, ISO)]:
            term(d, (x + 5.0, yy), t, 'left', c)
    L(d, (bases[0] + 1.0, out_y), (29.0, out_y), '#444444')
    text(d, (3.5, out_y + 0.3), 'switched output L', 9)
    term(d, (29.0, out_y), 'to LOAD  L', 'right')
    # PZEM
    box(d, 25.0, 6.0, 29.5, 10.5)
    text(d, (25.2, 10.0), 'PZEM-004T v3', 11)
    text(d, (25.2, 9.3), 'CT clamp on output L', 9)
    text(d, (25.2, 8.7), 'V input: output L + N', 9)
    L(d, (26.0, out_y), (26.0, 6.0), '#444444'); dot(d, (26.0, out_y), '#444444')
    text(d, (26.2, 5.3), 'CT / V-L', 8)
    term(d, (29.0, 3.4), 'to LOAD  N (neutral bar)', 'right')

    # board
    box(d, 1.0, -8.5, 15.0, -2.0)
    text(d, (1.3, -2.6), 'SWAPPER BOARD v2', 12)
    tx = {'J2.1': 3.0, 'J2.2': 3.6, 'J2.3': 4.2, 'J2.4': 4.8, 'J3.2': 8.0, 'J3.3': 8.6, 'J3.4': 9.2, 'J3.1': 10.4}
    for k, xv in tx.items():
        term(d, (xv, -2.0), '', 'top', MAINS if k.startswith('J2') else ISO)
    text(d, (2.6, -3.3), 'J2  COIL OUT\n.1 .2 .3 .4(N)', 9, MAINS)
    text(d, (7.6, -3.3), 'J3  FEEDBACK\n.2  .3  .4   .1(COM)', 9, ISO)
    text(d, (1.3, -4.9), 'J1  L / N : control supply (230 VAC) via 2 A MCB', 9, MAINS)
    text(d, (1.3, -5.6), 'J4  PZEM TTL (4-wire, routed away from 230 V)', 9)
    text(d, (1.3, -6.3), 'J5  A7672S module; antenna cable to outside of panel', 9)
    text(d, (1.3, -7.0), 'USB on ESP32 DevKit: flashing + serial monitor 115200', 9)

    # wires: (board terminal, channel y, list of (contactor index, terminal y, riser x offset))
    wires = [('J2.1', 3.5, [(0, 10.0, 5.6)], MAINS),
             ('J2.2', 3.0, [(1, 10.0, 5.6)], MAINS),
             ('J2.3', 2.5, [(2, 10.0, 5.6)], MAINS),
             ('J2.4', 2.0, [(0, 9.0, 6.1), (1, 9.0, 6.1), (2, 9.0, 6.1)], MAINS),
             ('J3.1', 1.0, [(0, 8.0, 6.6), (1, 8.0, 6.6), (2, 8.0, 6.6)], ISO),
             ('J3.2', 0.5, [(0, 7.0, 7.1)], ISO),
             ('J3.3', 0.0, [(1, 7.0, 7.1)], ISO),
             ('J3.4', -0.5, [(2, 7.0, 7.1)], ISO)]
    for tname, cy, targets, col in wires:
        x0 = tx[tname]
        L(d, (x0, -2.0), (x0, cy), col)
        xs_ = [bases[i] + ox for i, _, ox in targets] + [x0]
        L(d, (min(xs_), cy), (max(xs_), cy), col)
        if len(targets) > 1:
            dot(d, (x0, cy), col)
        for i, ty, ox in targets:
            xr = bases[i] + ox
            if len(targets) > 1:
                dot(d, (xr, cy), col)
            L(d, (xr, cy), (xr, ty), col)
            L(d, (xr, ty), (bases[i] + 5.0, ty), col)
    text(d, (25.0, 2.4), 'J2.4 (N) -> A2 of\nall three coils', 9, MAINS)
    text(d, (25.0, 0.6), 'J3.1 FB_COM -> 13 of all\nthree aux contacts.\n'
         'J3.2/3/4 -> 14 of KM-R/Y/B.\n'
         'Twist each FB wire with\nFB_COM, away from 230 V.', 9, ISO)
    text(d, (16.0, -3.0),
         'Old board: aux contacts switched the ESP32 GND itself. Those long GND wires ran\n'
         'beside the contactor coils and carried their spikes straight into the ESP32.\n'
         'Now the aux loop is powered by the isolated PS2 and reaches the ESP32 only\n'
         'through the PC817 optocouplers.', 9)
    text(d, (16.0, -5.8),
         'Recommended: mechanical interlock between the three contactors.\n'
         'Control phase: J1 L comes from one phase. If that phase is lost, no\n'
         'contactor can close. Feed J1 from a phase selector / UPS if swapping\n'
         'must work while the control phase is down.', 9, MAINS)
    return d


if __name__ == '__main__':
    for fn, name in [(sheet_power, 'sch1-power'), (sheet_relays, 'sch2-relays-interlock'),
                     (sheet_feedback, 'sch3-feedback'), (sheet_esp, 'sch4-esp32-modem-pzem'),
                     (wiring, 'wiring-panel')]:
        save(fn(), name)
        print('wrote', name)
