"""Swapper Rev B logic board, two variants: ESP32-DevKitC or STM32 Blue Pill.

Set VARIANT before calling circuit() (logic_esp32.py / logic_bluepill.py do this).
"""
from kgen import Circuit

OX, OY = 100.0, 100.0
W, H = 112.0, 69.0
# same holes as the power board (power board y - 13)
HOLES = [(4, 4), (108, 4), (4, 36), (108.5, 33)]
VARIANT = 'esp32'

def P(x, y, r=0, side='F'):
    return (OX + x, OY + y, r, side)

R0805 = 'Resistor_SMD:R_0805_2012Metric'
C0805 = 'Capacitor_SMD:C_0805_2012Metric'
SOD123 = 'Diode_SMD:D_SOD-123'

def mcu_esp32(c):
    nets = {str(i): None for i in range(1, 39)}
    nets.update({'1': '3V3', '19': '+5V_MCU', '14': 'GND', '32': 'GND', '38': 'GND',
                 '3': 'FBR_M', '4': 'FBY_M', '5': 'FBB_M',          # GPIO36, GPIO39, GPIO34 (input only)
                 '30': 'MCU_DRV_R', '28': 'MCU_DRV_Y', '27': 'MCU_DRV_B',  # GPIO18, GPIO17, GPIO16
                 '8': 'MCU_GSM_A', '7': 'MCU_GSM_B',                # GPIO33 -> J2.3, GPIO32 -> J2.4 (as Rev A)
                 '11': 'MCU_PZ_A', '10': 'MCU_PZ_B'})               # GPIO27 -> J3.2, GPIO26 -> J3.3 (as Rev A)
    c.add('A1', 'Swapper:ESP32-DevKitC-38', 'ESP32-DevKitC-32U (38 pin)', 'Swapper:ESP32-DevKitC-38_Socket',
          nets, group='MCU', pcb=P(43, 11))

def mcu_bluepill(c):
    nets = {str(i): None for i in range(1, 41)}
    nets.update({'18': '+5V_MCU', '20': '3V3', '38': None, '19': 'GND', '39': 'GND', '40': 'GND',
                 '1': 'MCU_DRV_R', '2': 'MCU_DRV_Y', '3': 'MCU_DRV_B',     # PB12, PB13, PB14
                 '14': 'FBR_M', '15': 'FBY_M', '16': 'FBB_M',              # PB6, PB7, PB8 (5 V tolerant)
                 '7': 'MCU_PZ_A', '6': 'MCU_PZ_B',                         # PA10 = USART1 RX <- J3.2, PA9 = TX -> J3.3
                 '36': 'MCU_GSM_A', '35': 'MCU_GSM_B',                     # PB11 = USART3 RX <- J2.3, PB10 = TX -> J2.4
                 '27': 'DBG_TX', '28': 'DBG_RX'})                          # PA2 / PA3 = USART2 debug
    c.add('A1', 'Swapper:STM32-BluePill', 'STM32F103C8T6 Blue Pill', 'Swapper:BluePill_Socket',
          nets, group='MCU', pcb=P(48, 12))
    c.add('J5', 'Connector_Generic:Conn_01x03', 'Debug UART (USART2) TX/RX/GND',
          'Connector_PinHeader_2.54mm:PinHeader_1x03_P2.54mm_Vertical',
          {1: 'DBG_TX', 2: 'DBG_RX', 3: 'GND'}, group='MCU', pcb=P(72, 44))

def circuit():
    name = {'esp32': 'Swapper-Logic-ESP32', 'bluepill': 'Swapper-Logic-BluePill'}[VARIANT]
    title = {'esp32': 'Swapper Rev B - Logic board, ESP32-DevKitC version',
             'bluepill': 'Swapper Rev B - Logic board, STM32 Blue Pill version'}[VARIANT]
    c = Circuit(name, title)
    # ---- power board link and 5 V distribution
    c.add('J1', 'Connector_Generic:Conn_02x05_Odd_Even', 'From power board (10-way IDC, bottom side)',
          'Connector_IDC:IDC-Header_2x05_P2.54mm_Vertical',
          {1: '+5V', 2: '+5V', 3: '+5V', 4: 'GND', 5: 'GND', 6: 'GND', 7: 'DRV_R', 8: 'DRV_Y', 9: 'DRV_B', 10: 'GND'},
          group='Power', pcb=P(98, 13, 0, 'B'))
    c.add('C1', 'Device:C_Polarized', '1000uF 10V low-ESR (modem bursts)', 'Capacitor_THT:CP_Radial_D8.0mm_P3.50mm',
          {1: '+5V', 2: 'GND'}, group='Power', pcb=P(91, 7))
    c.add('C2', 'Device:C', '100nF', C0805, {1: '+5V', 2: 'GND'}, group='Power', pcb=P(86, 11))
    c.add('FB1', 'Device:FerriteBead_Small', '600R@100MHz 2A (1206)', 'Inductor_SMD:L_1206_3216Metric',
          {1: '+5V', 2: '+5V_MCU'}, group='Power', pcb=P(34, 60))
    c.add('C3', 'Device:C_Polarized', '220uF 10V', 'Capacitor_THT:CP_Radial_D6.3mm_P2.50mm',
          {1: '+5V_MCU', 2: 'GND'}, group='Power', pcb=P(28, 64))
    c.add('C4', 'Device:C', '100nF', C0805, {1: '+5V_MCU', 2: 'GND'}, group='Power', pcb=P(38, 63, 90))
    c.add('#FLG01', 'power:PWR_FLAG', 'PWR_FLAG', '', {1: '+5V'}, group='Power')
    c.add('#FLG02', 'power:PWR_FLAG', 'PWR_FLAG', '', {1: 'GND'}, group='Power')
    c.add('#FLG03', 'power:PWR_FLAG', 'PWR_FLAG', '', {1: '3V3'}, group='Power')
    # ---- isolated feedback supply
    c.add('U4', 'Swapper:B0505S-1W', 'B0505S-1WR3', 'Swapper:B0505S_SIP4',
          {1: 'GND', 2: '+5V', 3: 'GND_ISO', 4: '+5V_ISO'}, group='Isolated feedback', pcb=P(5, 45))
    c.add('C12', 'Device:C', '10uF 16V', C0805, {1: '+5V', 2: 'GND'}, group='Isolated feedback', pcb=P(6, 50.5))
    c.add('C13', 'Device:C', '10uF 16V', C0805, {1: '+5V_ISO', 2: 'GND_ISO'}, group='Isolated feedback', pcb=P(12, 50.5))
    c.add('R10', 'Device:R', '1k (min load)', R0805, {1: '+5V_ISO', 2: 'GND_ISO'}, group='Isolated feedback', pcb=P(12, 54))
    c.add('#FLG04', 'power:PWR_FLAG', 'PWR_FLAG', '', {1: 'GND_ISO'}, group='Isolated feedback')
    c.add('#FLG05', 'power:PWR_FLAG', 'PWR_FLAG', '', {1: '+5V_ISO'}, group='Isolated feedback')
    c.add('J4', 'Connector:Screw_Terminal_01x04', 'Contactor aux NO: FB-B / FB-Y / FB-R / COM',
          'TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-4-5.08_1x04_P5.08mm_Horizontal',
          {1: 'FBB_IN', 2: 'FBY_IN', 3: 'FBR_IN', 4: 'GND_ISO'}, group='Isolated feedback', pcb=P(11, 6))
    rows = {'R': 17, 'Y': 25, 'B': 33}
    n = 0
    for i, ph in enumerate('RYB'):
        y = rows[ph]
        c.add('U%d' % (i + 1), 'Isolator:PC817', 'PC817C (CTR 200-400%)', 'Package_DIP:DIP-4_W7.62mm',
              {1: 'LEDA_' + ph, 2: 'FB%s_IN' % ph, 4: 'FB' + ph, 3: 'GND'}, group='Isolated feedback', pcb=P(16, y))
        c.add('R%d' % (1 + i), 'Device:R', '680', R0805, {1: '+5V_ISO', 2: 'LEDA_' + ph},
              group='Isolated feedback', pcb=P(10.5, y - 2.0))
        c.add('D%d' % (1 + i), 'Diode:1N4148W', '1N4148W', SOD123, {1: 'LEDA_' + ph, 2: 'FB%s_IN' % ph},
              group='Isolated feedback', pcb=P(13.2, y + 1.6, 90))
        c.add('C%d' % (5 + i), 'Device:C', '100nF', C0805, {1: 'LEDA_' + ph, 2: 'FB%s_IN' % ph},
              group='Isolated feedback', pcb=P(9.6, y + 1.6, 90))
        # logic side: pull-up, RC filter
        c.add('R%d' % (4 + i), 'Device:R', '10k', R0805, {1: '3V3', 2: 'FB' + ph}, group='Feedback filter',
              pcb=P(28, y, 90))
        c.add('R%d' % (7 + i), 'Device:R', '1k', R0805, {1: 'FB' + ph, 2: 'FB%s_M' % ph}, group='Feedback filter',
              pcb=P(32, y + 1))
        c.add('C%d' % (8 + i), 'Device:C', '100nF', C0805, {1: 'FB%s_M' % ph, 2: 'GND'}, group='Feedback filter',
              pcb=P(36.5, y + 1, 90))
    # ---- interlock: a closed contactor (FBx low) clamps the other two drive lines
    pairs = [('R', 'Y'), ('R', 'B'), ('Y', 'R'), ('Y', 'B'), ('B', 'R'), ('B', 'Y')]
    for i, (fb, drv) in enumerate(pairs):
        c.add('D%d' % (4 + i), 'Diode:1N4148W', '1N4148W', SOD123, {1: 'FB' + fb, 2: 'DRV_' + drv},
              group='Hardware interlock', pcb=P(55.5, 17 + i * 4.5))
    # ---- relay drive
    for i, ph in enumerate('RYB'):
        c.add('R%d' % (11 + i), 'Device:R', '3k3', R0805, {1: 'MCU_DRV_' + ph, 2: 'DRV_' + ph},
              group='Relay drive', pcb=P(88, 25 + i * 3))
    # ---- GSM (Ktron A7672G board on a 5-pin JST lead, same pinout as Rev A J3)
    c.add('J2', 'Connector_Generic:Conn_01x05', 'GSM: 1 VDD(3V3) 2 GND 3 TX 4 RX 5 VCC(5V)',
          'Connector_JST:JST_EH_B5B-EH-A_1x05_P2.50mm_Vertical',
          {1: '3V3', 2: 'GND', 3: 'GSM_P3', 4: 'GSM_P4', 5: '+5V'}, group='GSM modem', pcb=P(75, 5))
    c.add('C11', 'Device:C', '100nF', C0805, {1: '3V3', 2: 'GND'}, group='GSM modem', pcb=P(76, 10))
    c.add('R14', 'Device:R', '100', R0805, {1: 'GSM_P3', 2: 'MCU_GSM_A'}, group='GSM modem', pcb=P(80, 13))
    c.add('R15', 'Device:R', '100', R0805, {1: 'GSM_P4', 2: 'MCU_GSM_B'}, group='GSM modem', pcb=P(80, 16))
    # ---- PZEM-004T (5 V TTL, same pinout as Rev A J2)
    c.add('J3', 'Connector_Generic:Conn_01x04', 'PZEM-004T: 1 GND 2 TX 3 RX 4 5V',
          'Connector_JST:JST_EH_B4B-EH-A_1x04_P2.50mm_Vertical',
          {1: 'GND', 2: 'PZ_P2', 3: 'PZ_P3', 4: '+5V'}, group='PZEM-004T', pcb=P(78, 64))
    c.add('R16', 'Device:R', '330', R0805, {1: 'PZ_P2', 2: 'MCU_PZ_A'}, group='PZEM-004T', pcb=P(80, 57))
    c.add('R17', 'Device:R', '330', R0805, {1: 'PZ_P3', 2: 'MCU_PZ_B'}, group='PZEM-004T', pcb=P(86, 57))
    c.add('D10', 'Diode:BAT54S', 'BAT54S', 'Package_TO_SOT_SMD:SOT-23', {1: 'GND', 2: '3V3', 3: 'MCU_PZ_A'},
          group='PZEM-004T', pcb=P(78, 52))
    c.add('D11', 'Diode:BAT54S', 'BAT54S', 'Package_TO_SOT_SMD:SOT-23', {1: 'GND', 2: '3V3', 3: 'MCU_PZ_B'},
          group='PZEM-004T', pcb=P(86, 52))
    # ---- MCU
    (mcu_esp32 if VARIANT == 'esp32' else mcu_bluepill)(c)
    c.notes = [
        'Logic board, %s version. Stacks above the power board on 4 x M3 standoffs (>= 26 mm).' % VARIANT,
        'Feedback: contactor aux NO contacts close FB-x to COM (J4). The loop runs on the isolated\n'
        '5V_ISO/GND_ISO from U4, so the MCU ground never leaves the enclosure.',
        'FBx goes LOW when contactor x is closed. D4-D9 then clamp the other two relay drives\n'
        '(hardware interlock, independent of firmware).',
        'J2 and J3 keep the Rev A pin order. ' + (
            'ESP32 pins are the same as Rev A, so firmware pin numbers do not change.' if VARIANT == 'esp32' else
            'Blue Pill: USART3 PB11/PB10 = GSM, USART1 PA10/PA9 = PZEM, USART2 PA2/PA3 = debug (J5).\n'
            'If GSM or PZEM does not answer, swap the TX/RX wires in that JST lead.'),
    ]
    return c

SCH_LAYOUT = {
    'Power': (20, 30, 140),
    'Relay drive': (20, 130, 140),
    'MCU': (20, 175, 140),
    'Isolated feedback': (175, 30, 140),
    'Feedback filter': (330, 30, 125),
    'Hardware interlock': (330, 130, 125),
    'GSM modem': (330, 190, 125),
    'PZEM-004T': (330, 265, 125),
}

HV_NETS = []
PWR_NETS = ['+5V', '+5V_MCU', 'GND', '3V3']
NETCLASSES = {
    'Default': dict(clearance=0.2, track_width=0.3),
    'PWR': dict(clearance=0.25, track_width=0.6, via_diameter=0.9, via_drill=0.45),
}
TEXTS = [('FB-B', 11, 12.2, 0.9), ('FB-Y', 16.08, 12.2, 0.9), ('FB-R', 21.16, 12.2, 0.9), ('COM', 26.24, 12.2, 0.9),
         ('ISOLATED', 5, 58.5, 1.0)]
ISO = [(0.5, 68.5), (0.5, 57.5), (20.2, 57.5), (20.2, 13), (31, 13), (31, 0.5)]
GND_POLY = [(31, 0.5), (111.5, 0.5), (111.5, 68.5), (0.5, 68.5), (0.5, 57.5), (20.2, 57.5), (20.2, 13), (31, 13)]
ZONES = [('GND', 'B', GND_POLY), ('GND', 'F', GND_POLY, dict(priority=0))]

RULES = """
(rule "GND thermal spokes"
  (condition "A.Type == 'Pad' && B.Type == 'Zone'")
  (constraint min_resolved_spokes 1))
"""
