"""Swapper Rev B power board (mains side, shared by both MCU versions)."""
from kgen import Circuit

OX, OY = 100.0, 100.0   # board origin on the KiCad canvas
W, H = 112.0, 96.0
HOLES = [(4, 17), (108, 17), (4, 49), (108.5, 46)]

def P(x, y, r=0, side='F'):
    return (OX + x, OY + y, r, side)

def circuit():
    c = Circuit('Swapper-Power', 'Swapper Rev B - Power board (mains, relays, 5 V)')
    T7_4 = 'TerminalBlock_RND:TerminalBlock_RND_205-00069_1x04_P7.50mm_Horizontal'
    T7_3 = 'TerminalBlock_RND:TerminalBlock_RND_205-00068_1x03_P7.50mm_Horizontal'
    FUSE = 'Fuse:Fuse_Littelfuse_372_D8.50mm'
    R0805 = 'Resistor_SMD:R_0805_2012Metric'
    C0805 = 'Capacitor_SMD:C_0805_2012Metric'
    X2 = 'Capacitor_THT:C_Rect_L13.0mm_W6.0mm_P10.00mm_FKS3_FKP3_MKS4'

    # ---- mains input, fuses, MOVs
    c.add('J1', 'Connector:Screw_Terminal_01x04', 'MAINS IN R/Y/B/N (7.5 mm)', T7_4,
          {1: 'R_IN', 2: 'Y_IN', 3: 'B_IN', 4: 'N'}, group='Mains input', pcb=P(33, 89, 180))
    for i, (ph, x, r) in enumerate((('R', 28, 0), ('Y', 17, 0), ('B', 11.08, 180))):
        c.add('F%d' % (i + 1), 'Device:Fuse', 'T2A 250V (TR5)', FUSE,
              {1: ph + '_IN', 2: ph + '_F'}, group='Mains input', pcb=P(x, 77, r))
    for i, (ph, x) in enumerate((('R', 19.5), ('Y', 12.5), ('B', 5.5))):
        c.add('RV%d' % (i + 1), 'Device:Varistor', '14D431K (275VAC)', 'Varistor:RV_Disc_D15.5mm_W5mm_P7.5mm',
              {1: ph + '_F', 2: 'N'}, group='Mains input', pcb=P(x, 66, 90))
    # ---- 3-phase OR into the HLK
    for i, (ph, y) in enumerate((('R', 66), ('Y', 59), ('B', 52))):
        c.add('D%d' % (i + 1), 'Diode:1N5408', '1N5408', 'Diode_THT:D_DO-201AD_P12.70mm_Horizontal',
              {1: 'AC_OR', 2: ph + '_F'}, group='3-phase OR supply', pcb=P(40.5, y, 180))
    c.add('TH1', 'Device:Thermistor_NTC', 'NTC 5D-9', 'Varistor:RV_Disc_D9mm_W4mm_P5mm',
          {1: 'AC_OR', 2: 'AC_NTC'}, group='3-phase OR supply', pcb=P(44.2, 62, 90))
    c.add('C1', 'Device:C', '100nF X2 275VAC', X2, {1: 'AC_NTC', 2: 'N'}, group='3-phase OR supply',
          pcb=P(41, 81.5, 90))
    c.add('PS1', 'Swapper:HLK-20M05', 'HLK-20M05', 'Swapper:HLK-20M05',
          {1: 'AC_NTC', 2: 'N', 3: 'GND', 4: '+5V'}, group='3-phase OR supply', pcb=P(51, 62))
    # ---- 5 V output
    c.add('C2', 'Device:C_Polarized', '1000uF 10V low-ESR', 'Capacitor_THT:CP_Radial_D8.0mm_P3.50mm',
          {1: '+5V', 2: 'GND'}, group='5 V output', pcb=P(85, 44))
    c.add('C3', 'Device:C', '100nF', C0805, {1: '+5V', 2: 'GND'}, group='5 V output', pcb=P(108, 75, 90))
    c.add('D4', 'Device:D_TVS', 'SMBJ5.0A (band to +5V)', 'Diode_SMD:D_SMB', {1: '+5V', 2: 'GND'},
          group='5 V output', pcb=P(108, 66, 90))
    c.add('#FLG01', 'power:PWR_FLAG', 'PWR_FLAG', '', {1: 'GND'}, group='5 V output', pcb=None)
    c.add('#FLG02', 'power:PWR_FLAG', 'PWR_FLAG', '', {1: '+5V'}, group='5 V output', pcb=None)
    # ---- relays and driver
    for i, (ph, x) in enumerate((('R', 52), ('Y', 32), ('B', 13))):
        c.add('K%d' % (i + 1), 'Relay:G5LE-1', 'G5LE-1 DC5', 'Relay_THT:Relay_SPDT_Omron-G5LE-1',
              {1: ph + '_F', 3: 'COIL_' + ph, 4: None, 2: '+5V', 5: 'KC_' + ph},
              group='Contactor relays', pcb=P(x, 42, 180))
    c.add('U1', 'Transistor_Array:ULN2003A', 'ULN2003A', 'Package_SO:SOIC-16_3.9x9.9mm_P1.27mm',
          {1: 'DRV_R', 2: 'DRV_Y', 3: 'DRV_B', 4: 'GND', 5: 'GND', 6: 'GND', 7: 'GND', 8: 'GND', 9: '+5V',
           16: 'KC_R', 15: 'KC_Y', 14: 'KC_B', 13: None, 12: None, 11: None, 10: None},
          group='Contactor relays', pcb=P(75, 35, 180))
    for i, (ph, y) in enumerate((('R', 30), ('Y', 32.5), ('B', 35))):
        c.add('R%d' % (i + 1), 'Device:R', '100k', R0805, {1: 'DRV_' + ph, 2: 'GND'},
              group='Contactor relays', pcb=P(84, y))
    c.add('C4', 'Device:C_Polarized', '220uF 10V', 'Capacitor_THT:CP_Radial_D8.0mm_P3.50mm',
          {1: '+5V', 2: 'GND'}, group='Contactor relays', pcb=P(66, 30, 90))
    c.add('C5', 'Device:C', '100nF', C0805, {1: '+5V', 2: 'GND'}, group='Contactor relays', pcb=P(75, 27.5))
    # ---- coil outputs + snubbers
    c.add('J2', 'Connector:Screw_Terminal_01x04', 'N + CONTACTOR A1 B/Y/R (7.5 mm)', T7_4,
          {1: 'N', 2: 'COIL_B', 3: 'COIL_Y', 4: 'COIL_R'}, group='Contactor coil outputs', pcb=P(8, 7))
    # ---- PZEM voltage feed
    c.add('J3', 'Connector:Screw_Terminal_01x03', 'LOAD L in / PZEM L / PZEM N (7.5 mm)', T7_3,
          {1: 'LOAD_L', 2: 'PZEM_L', 3: 'N'}, group='PZEM voltage feed', pcb=P(84, 7))
    c.add('F4', 'Device:Fuse', 'T500mA 250V (TR5)', FUSE, {1: 'LOAD_L', 2: 'PZEM_L'},
          group='PZEM voltage feed', pcb=P(86, 18))
    # ---- link to logic board
    c.add('J4', 'Connector_Generic:Conn_02x05_Odd_Even', 'To logic board (10-way IDC)',
          'Connector_IDC:IDC-Header_2x05_P2.54mm_Vertical',
          {1: '+5V', 2: '+5V', 3: '+5V', 4: 'GND', 5: 'GND', 6: 'GND', 7: 'DRV_R', 8: 'DRV_Y', 9: 'DRV_B', 10: 'GND'},
          group='Logic board link', pcb=P(98, 26))
    c.notes = [
        'Rev B power board. Shared by the ESP32 and Blue Pill logic boards.',
        'Any live phase (R, Y or B) powers the HLK-20M05 through F1-F3 and D1-D3 (diode OR).\n'
        'The HLK accepts 120-350 VDC, so the rectified, OR-ed phases are within its rating.',
        'Contactor coils: J2 = N, A1-B, A1-Y, A1-R (left to right). A2 of all contactors to N.\n'
        'REQUIRED: fit an RC suppressor module (or 275 VAC MOV) directly across each contactor coil A1-A2.',
        'Interlock: done on the logic board (aux NO feedback clamps the other two drives).\n'
        'R1-R3 hold the relays off while the MCU resets.',
        'J4 pinout: 1-3 +5V, 4-6 GND, 7 DRV_R, 8 DRV_Y, 9 DRV_B, 10 GND.',
    ]
    return c

SCH_LAYOUT = {
    'Mains input': (20, 30, 140),
    '3-phase OR supply': (175, 30, 140),
    '5 V output': (330, 30, 125),
    'Contactor relays': (20, 150, 140),
    'Contactor coil outputs': (175, 150, 140),
    'PZEM voltage feed': (330, 150, 125),
    'Logic board link': (330, 230, 125),
}

HV_NETS = ['R_IN', 'Y_IN', 'B_IN', 'R_F', 'Y_F', 'B_F', 'N', 'AC_OR', 'AC_NTC', 'COIL_R', 'COIL_Y', 'COIL_B',
           'LOAD_L', 'PZEM_L']

TEXTS = [
    ('R', 33, 83.5, 1.5), ('Y', 25.5, 83.5, 1.5), ('B', 18, 83.5, 1.5), ('N', 10.5, 83.5, 1.5),
    ('N/A2', 8, 13.6, 1.0), ('A1-B', 15.5, 13.6, 1.0), ('A1-Y', 23, 13.6, 1.0), ('A1-R', 30.5, 13.6, 1.0),
    ('LOAD L', 84, 13.6, 0.9), ('PZEM L', 91.5, 13.6, 0.9), ('PZEM N', 99, 13.6, 0.9),
    ('FIT RC SUPPRESSOR AT EACH CONTACTOR COIL', 60, 15.5, 1.0), ('DANGER 415VAC', 22, 46, 1.5), ('SWAPPER REV B POWER', 78, 92, 1.2),
]

KEEPOUTS = [(55, 52, 98, 83, 'No copper under HLK body'), (110.6, 0, 112, 96, 'edge'), (0, 95, 112, 96, 'edge')]

def _track(board, pcbnew, net, pts, layer, w):
    mm = pcbnew.FromMM
    n = board.FindNet('/' + net)
    for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
        t = pcbnew.PCB_TRACK(board)
        t.SetStart(pcbnew.VECTOR2I(mm(OX + x1), mm(OY + y1)))
        t.SetEnd(pcbnew.VECTOR2I(mm(OX + x2), mm(OY + y2)))
        t.SetWidth(mm(w))
        t.SetLayer(layer)
        t.SetNet(n)
        t.SetLocked(True)
        board.Add(t)

def preroute_neutral(board, pcbnew):
    B = pcbnew.B_Cu
    F = pcbnew.F_Cu
    # N trunk along the left edge: J2.1 -> J1.4
    _track(board, pcbnew, 'N', [(8, 7), (1.2, 7), (1.2, 89), (10.5, 89)], B, 0.8)
    # N to the MOVs
    _track(board, pcbnew, 'N', [(1.2, 58.5), (21.7, 58.5)], B, 1.0)
    # N to C1 and HLK
    _track(board, pcbnew, 'N', [(1.2, 71.5), (51, 71.5)], B, 1.0)
    # N along the top edge to J3 (PZEM N)
    _track(board, pcbnew, 'N', [(8, 7), (8, 2), (99, 2), (99, 7)], B, 1.0)
    # mains inputs to fuses
    _track(board, pcbnew, 'R_IN', [(33, 89), (28, 84), (28, 77)], F, 1.0)
    _track(board, pcbnew, 'Y_IN', [(25.5, 89), (17, 80.5), (17, 77)], F, 1.0)
    _track(board, pcbnew, 'B_IN', [(18, 89), (11.08, 82.08), (11.08, 77)], F, 1.0)
    # B phase
    _track(board, pcbnew, 'B_F', [(5.92, 77), (5.5, 66), (3.8, 64.3), (3.8, 55), (11, 47.8), (13, 47.8)], F, 1.0)
    _track(board, pcbnew, 'B_F', [(13, 42), (13, 47.8), (17.2, 52), (27.8, 52)], F, 1.0)
    # Y phase
    _track(board, pcbnew, 'Y_F', [(22.08, 77), (22.08, 75.6), (12.5, 66)], F, 1.0)
    _track(board, pcbnew, 'Y_F', [(32, 42), (32, 45), (33, 46), (33, 54.5), (28.6, 58.9), (27.8, 59)], F, 1.0)
    # R phase
    _track(board, pcbnew, 'R_F', [(52, 42), (52, 46.5), (38, 46.5), (34, 50.5), (34, 62), (30, 66), (27.8, 66)], B, 1.0)
    _track(board, pcbnew, 'R_F', [(27.8, 66), (19.5, 66)], B, 1.0)
    _track(board, pcbnew, 'R_F', [(27.8, 66), (33.08, 71.3), (33.08, 77)], F, 1.0)
    # relay NO contacts to J2 (contactor A1)
    _track(board, pcbnew, 'COIL_B', [(19, 27.8), (19, 12.5), (15.5, 9), (15.5, 7)], F, 1.0)
    _track(board, pcbnew, 'COIL_Y', [(38, 27.8), (38, 24.5), (27, 13.5), (23, 9.5), (23, 7)], F, 1.0)
    _track(board, pcbnew, 'COIL_R', [(58, 27.8), (58, 24.5), (47, 13.5), (34, 13.5), (30.5, 10), (30.5, 7)], F, 1.0)
    F = pcbnew.F_Cu
    # diode-OR node and NTC / X2 / HLK input
    _track(board, pcbnew, 'AC_OR', [(40.5, 52), (40.5, 62), (40.5, 66)], F, 1.0)
    _track(board, pcbnew, 'Y_F', [(12.5, 66), (16.25, 62.25), (25, 62.25), (27.8, 59)], F, 0.6)
    _track(board, pcbnew, 'AC_OR', [(40.5, 62), (44.2, 62)], F, 1.0)
    _track(board, pcbnew, 'AC_NTC', [(41, 81.5), (46, 76.5), (46, 66), (51, 62)], F, 1.0)
    _track(board, pcbnew, 'GND', [(77.47, 30.56), (77.47, 35.63)], F, 0.5)
    _track(board, pcbnew, 'AC_NTC', [(46.1, 57), (51, 57), (51, 62)], F, 1.0)

def preroute_relays(board, pcbnew):
    F, B = pcbnew.F_Cu, pcbnew.B_Cu
    mm = pcbnew.FromMM
    # coil drive lines run in the channel between the NO and COM pad rows
    for net, x, y, vx in (('KC_B', 7, 33.6, 66), ('KC_Y', 26, 34.9, 64.5), ('KC_R', 46, 36.2, 63)):
        _track(board, pcbnew, net, [(x, 40), (x, y), (vx, y)], B, 0.4)
        v = pcbnew.PCB_VIA(board)
        v.SetPosition(pcbnew.VECTOR2I(mm(OX + vx), mm(OY + y)))
        v.SetWidth(mm(0.8))
        v.SetDrill(mm(0.4))
        v.SetNet(board.FindNet('/' + net))
        v.SetLocked(True)
        board.Add(v)
    _track(board, pcbnew, 'KC_B', [(66, 33.6), (69.4, 36.91), (72.53, 36.91)], F, 0.4)
    _track(board, pcbnew, 'KC_Y', [(64.5, 34.9), (67.77, 38.18), (72.53, 38.18)], F, 0.4)
    _track(board, pcbnew, 'KC_R', [(63, 36.2), (66.24, 39.44), (72.53, 39.44)], F, 0.4)
    # +5V to the relay coils, then down and across to C2
    _track(board, pcbnew, '+5V', [(19, 40), (19, 34.9), (61, 34.9), (61, 44), (85, 44)], F, 0.8)
    for x in (38, 58):
        _track(board, pcbnew, '+5V', [(x, 40), (x, 34.9)], F, 0.8)
    # phase feeds enter the relay COM pads from directly below

PRE_ROUTE = [preroute_neutral, preroute_relays]
HV_EXTRA = ['unconnected-(K1-Pad4)', 'unconnected-(K2-Pad4)', 'unconnected-(K3-Pad4)']

RULES = """
(rule "HV to low-voltage clearance"
  (condition "A.NetClass == 'HV' && B.NetClass != 'HV' && !A.memberOfFootprint('K*') && !A.memberOfFootprint('PS1')")
  (constraint clearance (min 4mm)))
"""
