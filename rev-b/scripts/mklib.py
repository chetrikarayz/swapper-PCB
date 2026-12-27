"""Generate the project library: Swapper.kicad_sym and Swapper.pretty/*.kicad_mod.

Custom parts: HLK-20M05, B0505S-1W, ESP32-DevKitC (38 pin), STM32 Blue Pill.
"""
import os, uuid
from sexp import Sym, dump

OUT = os.environ.get('LIBOUT', '/work/rev-b/lib')

# ---------------------------------------------------------------- symbols
def box_symbol(name, ref, left, right, top=(), bottom=(), width=None, descr='', fp=''):
    """left/right/top/bottom: lists of (number, name, etype). Pin spacing 2.54."""
    P = 2.54
    n = max(len(left), len(right), 1)
    h = (n + 1) * P
    w = width or max(10.16, P * (max(len(top), len(bottom), 1) + 1))
    w = round(w / P) * P
    y0 = (n - 1) * P / 2
    y0 = round(y0 / P) * P
    pins = []
    for i, (num, nm, et) in enumerate(left):
        if num is None:
            continue
        pins.append([Sym('pin'), Sym(et), Sym('line'), [Sym('at'), -w / 2 - P, y0 - i * P, 0],
                     [Sym('length'), P], [Sym('name'), nm, [Sym('effects'), [Sym('font'), [Sym('size'), 1.016, 1.016]]]],
                     [Sym('number'), num, [Sym('effects'), [Sym('font'), [Sym('size'), 1.016, 1.016]]]]])
    for i, (num, nm, et) in enumerate(right):
        if num is None:
            continue
        pins.append([Sym('pin'), Sym(et), Sym('line'), [Sym('at'), w / 2 + P, y0 - i * P, 180],
                     [Sym('length'), P], [Sym('name'), nm, [Sym('effects'), [Sym('font'), [Sym('size'), 1.016, 1.016]]]],
                     [Sym('number'), num, [Sym('effects'), [Sym('font'), [Sym('size'), 1.016, 1.016]]]]])
    top_y = y0 + P
    bot_y = y0 - n * P
    for i, (num, nm, et) in enumerate(top):
        x = -((len(top) - 1) * P) / 2 + i * P
        pins.append([Sym('pin'), Sym(et), Sym('line'), [Sym('at'), x, top_y + P, 270],
                     [Sym('length'), P], [Sym('name'), nm, [Sym('effects'), [Sym('font'), [Sym('size'), 1.016, 1.016]]]],
                     [Sym('number'), num, [Sym('effects'), [Sym('font'), [Sym('size'), 1.016, 1.016]]]]])
    for i, (num, nm, et) in enumerate(bottom):
        x = -((len(bottom) - 1) * P) / 2 + i * P
        pins.append([Sym('pin'), Sym(et), Sym('line'), [Sym('at'), x, bot_y - P, 90],
                     [Sym('length'), P], [Sym('name'), nm, [Sym('effects'), [Sym('font'), [Sym('size'), 1.016, 1.016]]]],
                     [Sym('number'), num, [Sym('effects'), [Sym('font'), [Sym('size'), 1.016, 1.016]]]]])
    def prop(k, v, y, hide=False):
        e = [Sym('effects'), [Sym('font'), [Sym('size'), 1.27, 1.27]]]
        if hide:
            e.append([Sym('hide'), Sym('yes')])
        return [Sym('property'), k, v, [Sym('at'), 0, y, 0], e]
    sym = [Sym('symbol'), name,
           [Sym('exclude_from_sim'), Sym('no')], [Sym('in_bom'), Sym('yes')], [Sym('on_board'), Sym('yes')],
           prop('Reference', ref, top_y + 1.27 + (P if top else 0)),
           prop('Value', name, bot_y - 1.27 - (P if bottom else 0)),
           prop('Footprint', fp, bot_y - 3.81, True),
           prop('Datasheet', '', bot_y - 6.35, True),
           prop('Description', descr, bot_y - 8.89, True),
           [Sym('symbol'), name + '_0_1',
            [Sym('rectangle'), [Sym('start'), -w / 2, top_y], [Sym('end'), w / 2, bot_y],
             [Sym('stroke'), [Sym('width'), 0.254], [Sym('type'), Sym('default')]],
             [Sym('fill'), [Sym('type'), Sym('background')]]]],
           [Sym('symbol'), name + '_1_1'] + pins]
    return sym

ESP_LEFT = ['3V3', 'EN', 'GPIO36', 'GPIO39', 'GPIO34', 'GPIO35', 'GPIO32', 'GPIO33', 'GPIO25', 'GPIO26',
            'GPIO27', 'GPIO14', 'GPIO12', 'GND', 'GPIO13', 'GPIO9', 'GPIO10', 'GPIO11', '5V']
ESP_RIGHT = ['GPIO6', 'GPIO7', 'GPIO8', 'GPIO15', 'GPIO2', 'GPIO0', 'GPIO4', 'GPIO16', 'GPIO17', 'GPIO5',
             'GPIO18', 'GPIO19', 'GND', 'GPIO21', 'GPIO3', 'GPIO1', 'GPIO22', 'GPIO23', 'GND']  # pins 20..38
BP_ROW1 = ['PB12', 'PB13', 'PB14', 'PB15', 'PA8', 'PA9', 'PA10', 'PA11', 'PA12', 'PA15', 'PB3', 'PB4', 'PB5',
           'PB6', 'PB7', 'PB8', 'PB9', '5V', 'GND', '3V3']          # pins 1..20
BP_ROW2 = ['VBAT', 'PC13', 'PC14', 'PC15', 'PA0', 'PA1', 'PA2', 'PA3', 'PA4', 'PA5', 'PA6', 'PA7', 'PB0', 'PB1',
           'PB10', 'PB11', 'NRST', '3V3', 'GND', 'GND']             # pins 21..40 (21 opposite 1)

def esp_pins():
    left = [(str(i + 1), n, 'passive') for i, n in enumerate(ESP_LEFT)]
    right = [(str(20 + i), n, 'passive') for i, n in enumerate(ESP_RIGHT)]
    return left, right

def bp_pins():
    r1 = [(str(i + 1), n, 'passive') for i, n in enumerate(BP_ROW1)]
    r2 = [(str(21 + i), n, 'passive') for i, n in enumerate(BP_ROW2)]
    return r2, r1

def symbols():
    s = [Sym('kicad_symbol_lib'), [Sym('version'), 20241209], [Sym('generator'), 'swapper_mklib'],
         [Sym('generator_version'), '9.0']]
    s.append(box_symbol('HLK-20M05', 'PS',
                        [('1', 'AC', 'passive'), ('2', 'AC', 'passive')],
                        [('4', '+Vo', 'passive'), ('3', '-Vo', 'passive')], width=15.24,
                        descr='Hi-Link 20 W AC-DC module, 5 V 4 A, 85-264 VAC / 120-350 VDC input',
                        fp='Swapper:HLK-20M05'))
    s.append(box_symbol('B0505S-1W', 'U',
                        [('2', 'Vin', 'passive'), ('1', 'GND', 'passive')],
                        [('4', '+Vo', 'passive'), ('3', '0V', 'passive')], width=12.7,
                        descr='1 W isolated DC-DC 5 V to 5 V, SIP-4 (Mornsun B0505S-1WR3 pinout)',
                        fp='Swapper:B0505S_SIP4'))
    l, r = esp_pins()
    s.append(box_symbol('ESP32-DevKitC-38', 'A', l, r, width=17.78,
                        descr='ESP32-DevKitC (38 pin, 25.4 mm row spacing) plug-in module',
                        fp='Swapper:ESP32-DevKitC-38_Socket'))
    l, r = bp_pins()
    s.append(box_symbol('STM32-BluePill', 'A', l, r, width=17.78,
                        descr='STM32F103C8T6 "Blue Pill" plug-in module (2x20, 15.24 mm row spacing)',
                        fp='Swapper:BluePill_Socket'))
    os.makedirs(OUT, exist_ok=True)
    open(os.path.join(OUT, 'Swapper.kicad_sym'), 'w').write(dump(s) + '\n')

# ---------------------------------------------------------------- footprints
def fp_text(kind, text, x, y, layer, size=1.0, hide=False):
    return (f'\t(property "{kind}" "{text}" (at {x} {y} 0) (layer "{layer}")'
            f'{" (hide yes)" if hide else ""} (uuid "{uuid.uuid4()}")\n'
            f'\t\t(effects (font (size {size} {size}) (thickness {size*0.15:.3f}))))\n')

def gr_text(text, x, y, layer, size=0.8):
    return (f'\t(fp_text user "{text}" (at {x:.3f} {y:.3f} 0) (layer "{layer}") (uuid "{uuid.uuid4()}")\n'
            f'\t\t(effects (font (size {size} {size}) (thickness {size*0.15:.3f}))))\n')

def rect(x1, y1, x2, y2, layer, w=0.12):
    return (f'\t(fp_rect (start {x1:.3f} {y1:.3f}) (end {x2:.3f} {y2:.3f}) (stroke (width {w}) (type solid))'
            f' (fill no) (layer "{layer}") (uuid "{uuid.uuid4()}"))\n')

def line(x1, y1, x2, y2, layer, w=0.12):
    return (f'\t(fp_line (start {x1:.3f} {y1:.3f}) (end {x2:.3f} {y2:.3f}) (stroke (width {w}) (type solid))'
            f' (layer "{layer}") (uuid "{uuid.uuid4()}"))\n')

def tht(num, x, y, size, drill, shape=None):
    shape = shape or ('rect' if str(num) == '1' else 'circle')
    return (f'\t(pad "{num}" thru_hole {shape} (at {x:.3f} {y:.3f}) (size {size} {size}) (drill {drill})'
            f' (layers "*.Cu" "*.Mask") (remove_unused_layers no) (uuid "{uuid.uuid4()}"))\n')

def footprint(name, descr, body, pads, extra='', ref_at=(0, -2), val_at=(0, 2), crt_margin=0.5, crtyd=None):
    x1, y1, x2, y2 = body
    s = f'(footprint "{name}"\n\t(version 20241229)\n\t(generator "swapper_mklib")\n\t(generator_version "9.0")\n'
    s += '\t(layer "F.Cu")\n'
    s += f'\t(descr "{descr}")\n'
    s += fp_text('Reference', 'REF**', ref_at[0], ref_at[1], 'F.SilkS')
    s += fp_text('Value', name, val_at[0], val_at[1], 'F.Fab')
    s += fp_text('Footprint', '', 0, 0, 'F.Fab', hide=True)
    s += '\t(attr through_hole)\n'
    s += rect(x1, y1, x2, y2, 'F.Fab', 0.1)
    s += rect(x1 - 0.11, y1 - 0.11, x2 + 0.11, y2 + 0.11, 'F.SilkS', 0.12)
    if crtyd:
        for (a, b, c2, d) in crtyd:
            s += rect(a, b, c2, d, 'F.CrtYd', 0.05)
    else:
        s += rect(x1 - crt_margin, y1 - crt_margin, x2 + crt_margin, y2 + crt_margin, 'F.CrtYd', 0.05)
    s += extra
    s += ''.join(pads)
    s += ')\n'
    return s

def footprints():
    d = os.path.join(OUT, 'Swapper.pretty')
    os.makedirs(d, exist_ok=True)
    # HLK-20M05: 57 x 33 x 22.5, pins 1.0 mm. Pin1 (0,0), pin2 (0,9), pin3 (51,-9), pin4 (51,18)
    pads = [tht(1, 0, 0, 2.5, 1.3), tht(2, 0, 9, 2.5, 1.3), tht(3, 51, -9, 2.5, 1.3), tht(4, 51, 18, 2.5, 1.3)]
    extra = gr_text('AC', 3.0, 4.5, 'F.SilkS', 1.2) + gr_text('-Vo', 47.5, -9, 'F.SilkS', 1.0) + \
        gr_text('+Vo', 47.5, 18, 'F.SilkS', 1.0) + gr_text('HLK-20M05', 25.5, 4.5, 'F.Fab', 2.0)
    open(os.path.join(d, 'HLK-20M05.kicad_mod'), 'w').write(
        footprint('HLK-20M05', 'Hi-Link HLK-20M05 AC-DC module 57x33x22.5 mm (pins per Hi-Link drawing)',
                  (-3, -12, 54, 21), pads, extra, ref_at=(25.5, 0), val_at=(25.5, 9)))
    # B0505S SIP-4, 2.54 pitch, body 11.6 x 6 x 10.2 (Mornsun B0505S-1WR3)
    pads = [tht(i + 1, i * 2.54, 0, 1.6, 0.9) for i in range(4)]
    extra = gr_text('GND Vin 0V +Vo', 3.81, 3.6, 'F.Fab', 0.7)
    open(os.path.join(d, 'B0505S_SIP4.kicad_mod'), 'w').write(
        footprint('B0505S_SIP4', 'Isolated DC-DC 1 W SIP-4 2.54 mm, 11.6 x 6 mm body (B0505S-1WR3)',
                  (-2.0, -2.0, 9.62, 2.0), pads, extra, ref_at=(3.81, -3.2), val_at=(3.81, 3.2)))
    # ESP32-DevKitC 38 pin. Pin1 (0,0) .. pin19 (0,45.72); pin20 (25.4,45.72) .. pin38 (25.4,0)
    pads = []
    extra = ''
    for i in range(19):
        pads.append(tht(i + 1, 0, i * 2.54, 1.7, 1.0))
        pads.append(tht(20 + i, 25.4, (18 - i) * 2.54, 1.7, 1.0))
        extra += gr_text(ESP_LEFT[i], 3.2, i * 2.54, 'F.SilkS', 0.7)
        extra += gr_text(ESP_RIGHT[i], 22.2, (18 - i) * 2.54, 'F.SilkS', 0.7)
    extra += gr_text('USB', 12.7, 52.5, 'F.SilkS', 1.2) + gr_text('ANTENNA END', 12.7, -6.0, 'F.SilkS', 1.0)
    open(os.path.join(d, 'ESP32-DevKitC-38_Socket.kicad_mod'), 'w').write(
        footprint('ESP32-DevKitC-38_Socket', 'Socket for ESP32-DevKitC (38 pin, 2x19, 25.4 mm row spacing), board 28 x 55 mm',
                  (-1.3, -7.7, 26.7, 54.0), pads, extra, ref_at=(12.7, 20), val_at=(12.7, 26),
                  crtyd=[(-1.6, -1.6, 1.6, 47.3), (23.8, -1.6, 27.0, 47.3)]))
    # Blue Pill: row1 (pins1-20) at x=0, row2 (21-40) at x=15.24, y = 0..48.26
    pads = []
    extra = ''
    for i in range(20):
        pads.append(tht(i + 1, 0, i * 2.54, 1.7, 1.0))
        pads.append(tht(21 + i, 15.24, i * 2.54, 1.7, 1.0))
        extra += gr_text(BP_ROW1[i].replace('P', '', 1) if BP_ROW1[i].startswith('P') else BP_ROW1[i], -2.9, i * 2.54, 'F.SilkS', 0.7)
        extra += gr_text(BP_ROW2[i].replace('P', '', 1) if BP_ROW2[i].startswith('P') else BP_ROW2[i], 18.2, i * 2.54, 'F.SilkS', 0.7)
    extra += gr_text('MATCH PIN LABELS', 7.62, -3.0, 'F.SilkS', 0.8)
    open(os.path.join(d, 'BluePill_Socket.kicad_mod'), 'w').write(
        footprint('BluePill_Socket', 'Socket for STM32 Blue Pill (2x20, 15.24 mm row spacing), board 22.8 x 53 mm',
                  (-3.78, -2.37, 19.02, 50.63), pads, extra, ref_at=(7.62, 20), val_at=(7.62, 26),
                  crtyd=[(-1.6, -1.6, 1.6, 49.9), (13.64, -1.6, 16.84, 49.9)]))

if __name__ == '__main__':
    symbols()
    footprints()
    print('lib written to', OUT)
