# Copyright (c) 2026 by The Byte Attic B.V.
"""
Sol-20 Program Card: S-100 static-RAM card (48 KB, 0000-BFFF) with an ATmega1284P that copies a program
from a socketed AT28C64B EEPROM into the SRAM at power-up while it holds the 8080 in WAIT.

Frame: x to the right, y up, viewed from the component (top) side, edge fingers at the bottom,
pin 1 (component side) at the left.  The body is 10.000 x 5.125 in: it runs from y = -EXT up to y = H,
and the finger tab adds 0.300 in below that.  The whole board is shifted right by X0 so that the 0.125 in finger pitch lands on the 0.635 mm
(25 mil) routing grid.  All dimensions mm.

Retro rules: through-hole only, 0.45 mm signal tracks, 1.5 mm +5 V / GND rails, 1.6 / 0.8 mm vias,
round 1.65 mm DIP pads, all ICs in rows with the notch to the left, +5 V rail above each row on the
component side, GND rail below each row on the solder side (row A: component side, see below).
"""
import math
IN = 25.4
X0 = 0.3175                 # frame offset: puts finger centres on the 0.635 mm grid
BOARD_W = 255.0             # router grid extent in x
W, H = 10.0 * IN, 5.0 * IN  # 254.0 wide; y = H (127.0) is the top edge
EXT = 0.125 * IN            # 3.175: the body continues this far below y = 0, so it is 5.125 in (130.175 mm) from the
                            # finger root to the top edge and 5.425 in (137.8 mm) overall: the IEEE-696 height, and what
                            # a Processor Technology 32KRA-1 from a Sol-20 measures with a ruler (130-130.5 / 138 mm)
                            # (the routing of record in layout_S.json predates this: its 43 finger stubs were
                            # lengthened by EXT; a fresh route.py run gives an equivalent, not identical, layout)
TAB_D = 0.3 * IN            # 7.62 finger tab depth
# Finger geometry (measured 1977 PolyMorphic card, J. Winans' S-100 footprint, IEEE-696 tab 6.350-6.360 in):
# connector centre 0.300 in left of the board centre -> pin 1 at 1.6375 in, pin 50 at 7.7625 in from the left edge;
# tab 6.350 in wide (1.525 .. 7.875 in), centred on the contacts (the connector slot is 6.375 in)
TAB_L, TAB_R = 1.525 * IN, 7.875 * IN
PITCH = 0.125 * IN
PIN1_X = X0 + 1.6375 * IN                # 41.91
# finger copper: 1.7 mm wide (the 32KRA-1's contacts measure about 1.65 mm), 0.80 mm back from the tab edge (clear of
# the 45 deg bevel), 0.6 mm onto the body
FING_W, FING_Y0, FING_Y1 = 1.7, -EXT - TAB_D + 0.80, -EXT + 0.6

def finger_x(k):
    """x of finger k (1..50 component side, 51..100 solder side; 51 is behind 1)."""
    return PIN1_X + ((k - 1) % 50) * PITCH

OUTLINE = [(X0, -EXT), (X0 + TAB_L, -EXT), (X0 + TAB_L, -EXT - TAB_D), (X0 + TAB_R, -EXT - TAB_D), (X0 + TAB_R, -EXT),
           (X0 + W, -EXT), (X0 + W, H), (X0, H)]
NPTH = [(X0 + 0.25 * IN, H - 0.2 * IN, 3.2), (X0 + W - 0.25 * IN, H - 0.2 * IN, 3.2)]   # ejector holes
KEEPOUT = [(6.0, 27.0, 46.5, 64.5)]      # router keep-out (x0, y0, x1, y1): the silkscreen title block
KEEPOUT_TOP = [(56.6, 43.9, 70.4, 65.3)]  # component side only: under the metal can of X1
VIA_YMIN = 3.0                           # no vias closer to the finger area

# ---------------------------------------------------------------- footprints
HOLE, PAD = 0.9, 1.65
def dip(n, row_sp):
    """DIP, long axis horizontal, notch LEFT: pin 1 bottom-left, 1..n/2 left->right on the bottom row,
    n/2+1..n right->left on the top row."""
    half = n // 2; span = (half - 1) * 2.54
    out = [(i + 1, -span / 2 + i * 2.54, -row_sp / 2, HOLE, PAD, 'rect' if i == 0 else 'circle') for i in range(half)]
    out += [(half + i + 1, span / 2 - i * 2.54, row_sp / 2, HOLE, PAD, 'circle') for i in range(half)]
    return out
def inline(n, pitch=2.54, hole=HOLE, pad=PAD, vertical=False, sq=True):
    out = []
    for i in range(n):
        d = (i - (n - 1) / 2) * pitch
        out.append((i + 1, 0 if vertical else d, -d if vertical else 0, hole, pad, 'rect' if (i == 0 and sq) else 'circle'))
    return out
def two(pitch, vertical=False, hole=HOLE, pad=PAD, sq=False):
    return inline(2, pitch, hole, pad, vertical, sq)
def hdr2x3():      # ISP: odd pins on the lower row (1,3,5 left->right), even pins above
    return [(1, -2.54, -1.27, 1.0, 1.7, 'rect'), (2, -2.54, 1.27, 1.0, 1.7, 'circle'),
            (3, 0, -1.27, 1.0, 1.7, 'circle'), (4, 0, 1.27, 1.0, 1.7, 'circle'),
            (5, 2.54, -1.27, 1.0, 1.7, 'circle'), (6, 2.54, 1.27, 1.0, 1.7, 'circle')]
def tact6():       # 6x6 mm tactile switch, mounted so the internally linked pin pairs (6.5 mm) run vertically:
    return [(1, -2.25, -3.25, 1.0, 1.8, 'circle'), (2, -2.25, 3.25, 1.0, 1.8, 'circle'),     # 1-2 linked
            (3, 2.25, -3.25, 1.0, 1.8, 'circle'), (4, 2.25, 3.25, 1.0, 1.8, 'circle')]       # 3-4 linked
END_GAP = 0.35     # the four end contacts (1, 50, 51, 100) are widened outwards to this distance from the tab's side edge,
                   # as on original S-100 cards; 0.3 mm is the closest copper JLCPCB allows to a routed edge
def finger(k):
    L = FING_Y1 - FING_Y0
    i, xc = (k - 1) % 50, finger_x(k)
    if i == 0:
        x0, x1 = X0 + TAB_L + END_GAP, xc + FING_W / 2
    elif i == 49:
        x0, x1 = xc - FING_W / 2, X0 + TAB_R - END_GAP
    else:
        return [(k, 0, 0, 0, (FING_W, L), 'smd')]
    return [(k, round((x0 + x1) / 2 - xc, 4), 0, 0, (round(x1 - x0, 4), L), 'smd')]

# ---------------------------------------------------------------- parts
PARTS = {}
def part(ref, pads, x, y, body, value, desc, side='top', rot=0, mpn=''):
    PARTS[ref] = dict(ref=ref, pads=pads, x=round(x, 4), y=round(y, 4), side=side, body=body, value=value,
                      desc=desc, rot=rot, mpn=mpn)

# ---------------------------------------------------------------- placement
# Row A (y 22.86): S-100 buffers U4-U7 centred over their contacts, glue logic U10/U11 left, U8 right.
# Row C (y 100.33): memories U2/U3/U12 and glue logic U9.
# Between them a 39-lane solder-side bus band.  The ATmega sits in that band turned 90 degrees, with its
# pins on the lane pitch: each right-hand pin runs straight onto its lane, each left-hand pin steps once
# under the socket into the gap lane below it.  Left zone: controls, headers, pull resistors.
YA, YC = 34.29, 105.41
MCU_X, MCU_Y0 = 80.01, 92.71          # U1 centre x; y of pin row 0 (pins 1 and 40)
def dip_v(n, col_sp):
    """DIP turned 90 degrees: notch at the top, pin 1 top-left, 1..n/2 down the left column,
    n/2+1..n up the right column."""
    half = n // 2; span = (half - 1) * 2.54
    out = [(i + 1, -col_sp / 2, span / 2 - i * 2.54, HOLE, PAD, 'rect' if i == 0 else 'circle') for i in range(half)]
    out += [(half + i + 1, col_sp / 2, -span / 2 + i * 2.54, HOLE, PAD, 'circle') for i in range(half)]
    return out
part('U10', dip(14, 7.62), 74.93, YA, (19.0, 5.2), '74AHCT04', 'inverters; use AHCT, the type the card was tested with (74LS04 and 74HC14 were tried and do not work)', mpn='SN74AHCT04N')
part('U11', dip(14, 7.62), 97.79, YA, (19.0, 5.2), '74AHCT08', 'PHANTOM gating, strobe merge (AHCT, the type the card was tested with)', mpn='SN74AHCT08N')
part('U4', dip(20, 7.62), 126.365, YA, (25.4, 5.2), '74HCT244', 'address buffer A -> IA (8 bits, see netlist)', mpn='SN74HCT244N')
part('U5', dip(20, 7.62), 156.845, YA, (25.4, 5.2), '74HCT244', 'address buffer A -> IA (8 bits, see netlist)', mpn='SN74HCT244N')
part('U6', dip(20, 7.62), 187.325, YA, (25.4, 5.2), '74HCT244', 'data-out buffer DO0-7 -> ID0-7', mpn='SN74HCT244N')
# U7 is LS, not HCT: the Sol-PC ties every DIO line to +5 V through 330R and to ground through 680R (sense-switch
# network R64-R79, drawing X-16), so a low needs about 13 mA per line and 104 mA for a 00 byte.  LS244 sinks 24 mA.
part('U7', dip(20, 7.62), 217.805, YA, (25.4, 5.2), '74LS244', 'data-in driver ID0-7 -> DI0-7 (24 mA: the Sol terminates DIO with 330R/680R)', mpn='SN74LS244N')
part('U8', dip(14, 7.62), 241.30, YA, (19.0, 5.2), '74HCT20', 'read / write strobe decode', mpn='CD74HCT20E')
part('U2', dip(28, 15.24), 110.49, YC, (36.0, 12.8), 'AS6C62256', 'SRAM bank 0, 0000-7FFF', mpn='AS6C62256-55PCN')
part('U3', dip(28, 15.24), 151.13, YC, (36.0, 12.8), 'AS6C62256', 'SRAM bank 1, 8000-BFFF', mpn='AS6C62256-55PCN')
part('U12', dip(28, 15.24), 191.77, YC, (36.0, 12.8), 'AT28C64B', 'program EEPROM (DIP-28 socket)', mpn='AT28C64B-15PU')
part('U9', dip(14, 7.62), 223.52, YC, (19.0, 5.2), '74HCT00', 'address decode, DO enable, strobe-gate latch', mpn='SN74HCT00N')
part('U1', dip_v(40, 15.24), MCU_X, MCU_Y0 - 9.5 * 2.54, (12.8, 51.5), 'ATmega1284(P)', 'loader MCU (DIP-40 socket); the first card has the 1284-PU, the ATmega1284P-PU also fits (untested)', mpn='ATMEGA1284-PU')
# decoupling: 100 nF disc in the gap to the left of each IC, U1: beside pins 10/11
# Vishay K series: ...TH5 = formed leads on 5.0 mm (the 5.08 mm footprints), ...TL2 = straight leads on 2.5 mm (the 2.54 mm ones)
CAPX = {'U10': 63.50, 'U11': 86.36, 'U4': 111.125, 'U5': 141.605, 'U6': 172.085, 'U7': 202.565, 'U8': 232.41,
        'U2': 90.17, 'U3': 130.81, 'U12': 171.45, 'U9': 212.09}
YROW = {u: YA for u in ('U10', 'U11', 'U4', 'U5', 'U6', 'U7', 'U8')}
YROW.update({u: YC for u in ('U2', 'U3', 'U12', 'U9')})
DECAP = {}
for k, (u, x) in enumerate(CAPX.items()):
    ref = f'C{k + 1}'
    if u == 'U8':      # no room for a gap capacitor at the right-hand end (card-guide margin): C7 lies above U8 pin 14
        part(ref, two(2.54), 232.41, YA + 9.525, (4.2, 2.6), '100n', 'decoupling U8', mpn='K104K15X7RF5TL2')
        continue
    DECAP[ref] = u
    part(ref, two(5.08, vertical=True), x, YROW[u], (2.6, 6.6), '100n', f'decoupling {u}', mpn='K104K15X7RF5TH5')
part('C12', two(2.54, vertical=True), 68.58, MCU_Y0 - 9.5 * 2.54, (2.6, 4.2), '100n', 'decoupling U1', mpn='K104K15X7RF5TL2')
# power: Traco TSR 1-2450 from the +8 V bus, bulk caps
# TSR 1 (Traco outline drawing, third-angle, checked on the datasheet): 11.7 x 7.5 mm; the pin row is 2.0 mm behind the
# FRONT face (the face with the dot and the pin numbers 1 2 3 left to right) and 5.5 mm in front of the rear face.
# Pin 1 (+Vin) is at the left, so the front faces the fingers and the body extends 5.5 mm away from them.
PS1_DY = 1.75
part('PS1', [(pn, dx, dy - PS1_DY, h, pd, sh) for (pn, dx, dy, h, pd, sh) in inline(3)], 43.815, 17.78 + PS1_DY, (11.7, 7.5), 'TSR 1-2450', '+8 V -> +5 V 1 A switching regulator', mpn='TSR 1-2450')
part('C14', two(2.54, vertical=True, sq=True), 34.29, 16.51, (5.6, 5.6), '22u/35V', 'input bulk, electrolytic 5 mm', mpn='EEU-FC1V220')
part('C15', two(2.54, vertical=True, sq=True), 53.34, 16.51, (5.6, 5.6), '22u/16V', 'output bulk, electrolytic 5 mm, 16 V or more (the 35 V part of C14 is used)', mpn='EEU-FC1V220')
# RDY hold: Q1 pulls PRDY (72) or XRDY (3) low, selected by JP1; PHANTOM* pull-up R6
part('R6', two(10.16, vertical=True), 62.23, 15.24, (2.5, 7.2), '10k', 'PHANTOM* pull-up', mpn='MFR-25FBF52-10K')
part('JP1', inline(3, hole=1.0, pad=1.7), 81.28, 12.70, (7.9, 2.6), 'XRDY|PRDY', 'RDY line select: 1-2 = XRDY (pin 3), 2-3 = PRDY (pin 72)', mpn='PREC003SAAN-RC')
part('Q1', inline(3, 2.54, 0.8, 1.5, sq=False), 90.17, 12.70, (5.0, 3.8), '2N3904', 'RDY open-collector driver (E-B-C)', mpn='2N3904TA')
part('R7', two(10.16), 93.98, 17.78, (7.2, 2.5), '4k7', 'Q1 base', mpn='MFR-25FBF52-4K7')
part('R8', two(10.16), 93.98, 22.86, (7.2, 2.5), '10k', 'Q1 base pull-down', mpn='MFR-25FBF52-10K')
# U1 clock: full-size 14-pin DIP can oscillator (4 leads: 1 NC/EN, 7 GND, 8 OUT, 14 +5 V), left of the MCU
def osc14():
    # full-size 14-DIP can, turned like dip_v (pins counted anticlockwise seen from the component side):
    # pin 1 (EN, tied high) top-left, 7 (GND) bottom-left, 8 (OUT) bottom-right, 14 (+5 V) top-right
    return [(1, -3.81, 7.62, HOLE, PAD, 'rect'), (7, -3.81, -7.62, HOLE, PAD, 'circle'),
            (8, 3.81, -7.62, HOLE, PAD, 'circle'), (14, 3.81, 7.62, HOLE, PAD, 'circle')]
part('X1', osc14(), 63.50, 54.61, (13.2, 20.9), 'MXO45 16MHz', '16 MHz 5 V HCMOS/TTL oscillator, full-size DIP-14 can (some distributors list it as MXO45-3C-16M000000)', mpn='MXO45-3C-16M0000')
# C20: glitch filter on the WR input of U8 (pin 12).  The first cards corrupted their RAM in the Sol until 470 pF was
# soldered from U8 pin 12 to U8 pin 7: bursts of about 1 V on the idle-low WR line were read as write strobes.
part('C20', two(2.54), 240.03, 42.545, (4.2, 2.6), '470p', 'glitch filter on the WR input of U8 (required)', mpn='K471K15X7RF5TL2')
part('C13', two(2.54, vertical=True), 50.80, 48.26, (2.6, 4.2), '100n', 'decoupling X1', mpn='K104K15X7RF5TL2')
part('C19', two(2.54, vertical=True), 90.805, MCU_Y0 - 9.5 * 2.54, (2.6, 4.2), '100n', 'decoupling U1 AVCC (pins 30/31)', mpn='K104K15X7RF5TL2')
# left zone: pull resistors and reset parts (vertical, 0.4 in)
LZ = [('R1', two(10.16, vertical=True), '10k', 'U1 /RESET pull-up', 'MFR-25FBF52-10K'),
      ('D1', two(10.16, vertical=True, sq=True), '1N4148', '/RESET clamp to +5 V', '1N4148'),
      ('C18', two(5.08, vertical=True), '100n', 'DTR -> /RESET (auto-reset)', 'K104K15X7RF5TH5'),
      ('R3', two(10.16, vertical=True), '10k', '/MOE pull-up', 'MFR-25FBF52-10K'),
      ('R4', two(10.16, vertical=True), '10k', '/MWE pull-up', 'MFR-25FBF52-10K'),
      ('R2', two(10.16, vertical=True), '1k', 'BUSMODE pull-down (card off the bus until the MCU runs); 1k for a clean edge', 'MFR-25FBF52-1K'),
      ('R9', two(10.16, vertical=True), '1k', 'LED1 series', 'MFR-25FBF52-1K'),
      ('R10', two(10.16, vertical=True), '1k', 'LED2 series', 'MFR-25FBF52-1K')]
for k, (ref, fp, val, desc, mpn) in enumerate(LZ):
    body = (2.0, 4.2) if ref == 'D1' else ((2.6, 6.6) if ref == 'C18' else (2.5, 7.2))
    part(ref, fp, 13.97 + k * 4.445, 77.47, body, val, desc, mpn=mpn)
# row C right: EEPROM-pin pull-ups and the IA15 / nECS pull resistors
for k, (ref, val, desc) in enumerate([('R12', '1k', 'U12 pin 1 pull-up (RDY/BSY, VPP)'), ('R13', '1k', 'U12 pin 26 pull-up (NC, A13)'),
                                      ('R14', '1k', 'U12 pin 27 pull-up (/WE, A14)'), ('R5', '10k', 'IA15 pull-down (bank 0 for the MCU); keep 10k: IA15 must fall slowly after the buffers release'),
                                      ('R11', '10k', '/ECS (EEPROM select) pull-up')]):
    part(ref, two(10.16, vertical=True), 236.22 + k * 3.175, YC, (2.5, 7.2), val, desc,
         mpn='MFR-25FBF52-1K' if val == '1k' else 'MFR-25FBF52-10K')
# top edge, left: user interface and programming headers (reachable with the card in the Sol)
YT = 121.92
part('LED1', two(2.54, sq=True), 19.05, YT, (5.8, 5.8), 'WP7113GD', 'LOADED (green)', mpn='WP7113GD')
part('LED2', two(2.54, sq=True), 27.305, YT, (5.8, 5.8), 'WP7113ID', 'HOLD (red)', mpn='WP7113ID')
part('SW1', tact6(), 38.1, YT, (6.2, 6.2), '1825910-6', 'RELOAD: reload the program image', mpn='1825910-6')
part('JP2', inline(2, hole=1.0, pad=1.7), 46.355, YT, (5.2, 2.6), 'FTDI 5V', 'link: power the card from the FTDI adapter', mpn='PREC002SAAN-RC')
# J2: Samtec SSW-106-xx-x-S-RA right-angle socket.  Tail row 1.52 mm behind the 8.51 mm housing, so the mating
# face is 10.03 mm in front of the pin row: pin row at y 117.475 -> face 0.5 mm beyond the top edge.
J2_ROW = 117.475
J2_DY = 5.325                                  # outline (clipped 0.4 mm inside the board edge) centre above the pin row
part('J2', [(pn, dx, dy - J2_DY, h, pd, sh) for (pn, dx, dy, h, pd, sh) in inline(6, hole=1.0, pad=1.7)], 57.785, J2_ROW + J2_DY,
     (15.75, 7.6), 'FTDI', 'serial / bootloader: GND CTS VCC TXO RXI DTR (right-angle socket, opening at the top edge)',
     mpn='SSW-106-02-S-S-RA')
part('J3', hdr2x3(), 71.12, YT, (7.9, 5.2), 'ISP', 'AVR ISP', mpn='TSW-103-07-G-D')
# S-100 edge fingers
for k in range(1, 101):
    part(f'P{k}', finger(k), finger_x(k), (FING_Y0 + FING_Y1) / 2, (0, 0), '', f'S-100 pin {k}',
         side='top' if k <= 50 else 'bot')

# ---------------------------------------------------------------- nets
NETS = {}
def net(name, *conns):
    NETS.setdefault(name, []).extend(conns)
S100 = {1: '+8V', 51: '+8V', 50: 'GND', 100: 'GND', 3: 'XRDY', 72: 'PRDY', 67: 'nPHANTOM', 45: 'SOUT', 47: 'SMEMR',
        77: 'nPWR', 78: 'PDBIN',
        79: 'A0', 80: 'A1', 81: 'A2', 31: 'A3', 30: 'A4', 29: 'A5', 82: 'A6', 83: 'A7', 84: 'A8', 34: 'A9',
        37: 'A10', 87: 'A11', 33: 'A12', 85: 'A13', 86: 'A14', 32: 'A15',
        36: 'DO0', 35: 'DO1', 88: 'DO2', 89: 'DO3', 38: 'DO4', 39: 'DO5', 40: 'DO6', 90: 'DO7',
        95: 'DI0', 94: 'DI1', 41: 'DI2', 42: 'DI3', 91: 'DI4', 92: 'DI5', 93: 'DI6', 43: 'DI7'}
for k, n in S100.items():
    net(n, (f'P{k}', k))
# 74HCT244 channel map: inputs (2,4,6,8,11,13,15,17) -> outputs (18,16,14,12,9,7,5,3)
CH = [(2, 18), (4, 16), (6, 14), (8, 12), (11, 9), (13, 7), (15, 5), (17, 3)]
S100_PIN = {n: k for k, n in S100.items() if n not in ('+8V', 'GND')}
def _pin_xy(ref, pin):
    p = PARTS[ref]
    for (pp, dx, dy, *_r) in p['pads']:
        if pp == pin:
            return p['x'] + dx, p['y'] + dy
FAN_Y0 = 3.175                                  # top of the finger stubs / escape vias
_ENTRY_XS = None
def esc_dx(k):
    """Escape direction of component-side contact k: right (+1.905), or left when the right-hand
    column is a buffer entry column and the contact to the left is unused."""
    global _ENTRY_XS
    if _ENTRY_XS is None:
        xs = []
        for u in ('U4', 'U5', 'U6', 'U7', 'U8', 'U10'):
            for (pp, dx, dy, *_r) in PARTS[u]['pads']:
                x = PARTS[u]['x'] + dx
                xs += [x, x + 1.27]
        _ENTRY_XS = xs
    x = finger_x(k)
    if any(abs(x + 1.905 - e) < 0.5 for e in _ENTRY_XS) and (k - 1) not in S100 and \
            not any(abs(x - 1.905 - e) < 0.5 for e in _ENTRY_XS):
        return -1.905
    return 1.905
def stub_x(net):
    k = S100_PIN[net]
    if net in ('SMEMR',):                       # TOP_DIRECT: no escape jog
        return finger_x(k)
    return finger_x(k) + (esc_dx(k) if k <= 50 else 0.0)
# bus-side entry of every 244 channel: (x, kind) - 'pin' = bottom-row pin entered from below,
# 'gap' = top-row pin reached through the gap to its right, under the IC body
H1, H2 = CH[:4], CH[4:]
def entries(ref, side):
    """side 0: inputs face the fingers (U4-U6), side 1: outputs face the fingers (U7)."""
    out = []
    for half, chans in ((1, H1), (2, H2)):
        for ch in chans:
            pin = ch[side]; x, y = _pin_xy(ref, pin)
            out.append((x + 1.27, 'gap', half, ch) if y > YA else (x, 'pin', half, ch))
    return out
def plan_fan():
    """Choose which 244 half is an address or a data-out half and which bit goes on which channel,
    so that the solder-side fan from the contacts into the buffers needs the fewest crossings."""
    import itertools
    A = sorted([f'A{i}' for i in range(16)], key=stub_x)
    D = sorted([f'DO{i}' for i in range(8)], key=stub_x)
    halves = [(u, h) for u in ('U4', 'U5', 'U6') for h in (1, 2)]
    ent = {u: entries(u, 0) for u in ('U4', 'U5', 'U6')}
    best = None
    for dsel in itertools.combinations(range(6), 2):
        typ = {halves[k]: ('D' if k in dsel else 'A') for k in range(6)}
        ea = sorted([e for u in ent for e in ent[u] if typ[(u, e[2])] == 'A'], key=lambda e: e[0])
        ed = sorted([e for u in ent for e in ent[u] if typ[(u, e[2])] == 'D'], key=lambda e: e[0])
        pairs = [(stub_x(n), e[0], n, e) for n, e in zip(A, ea)] + [(stub_x(n), e[0], n, e) for n, e in zip(D, ed)]
        cross = sum(1 for a in pairs for b in pairs if a[0] < b[0] and a[1] > b[1])
        cost = cross * 1000 + sum(abs(a[0] - a[1]) for a in pairs)
        if best is None or cost < best[0]:
            best = (cost, typ, pairs)
    _, typ, pairs = best
    di = sorted([f'DI{i}' for i in range(8)], key=stub_x)
    e7 = sorted(entries('U7', 1), key=lambda e: e[0])
    pairs += [(stub_x(n), e[0], n, e) for n, e in zip(di, e7)]
    return typ, pairs
FAN_TYPE, FAN_PAIRS = plan_fan()
FAN_ENTRY = {}                                  # bus net -> (ref, entry)
for (sx, ex, n, e) in FAN_PAIRS:
    ref = next(u for u in ('U4', 'U5', 'U6', 'U7') if e in entries(u, 0 if u != 'U7' else 1))
    FAN_ENTRY[n] = (ref, e)
# control strobes that travel right to U8 join the planned fan (U8 pins 4 = sMEMR, 5 = pDBIN, bottom row)
for n, ref, pin in (('SMEMR', 'U8', 4), ('PDBIN', 'U8', 5), ('nPWR', 'U10', 1)):
    x, y = _pin_xy(ref, pin)
    e = (x, 'pin', 0, (pin, pin))
    FAN_PAIRS.append((stub_x(n), x, n, e)); FAN_ENTRY[n] = (ref, e)
def wire_244s():
    """Netlist of U4-U7 from the fan plan: the channel carrying bus bit X drives / takes internal bit X."""
    inner = lambda n: 'IA' + n[1:] if n.startswith('A') else ('ID' + n[2:])
    for n, (ref, e) in FAN_ENTRY.items():
        if ref in ('U8', 'U10'): continue
        pi, po = e[3]
        if ref == 'U7':
            net(n, (ref, po)); net('ID' + n[2:], (ref, pi))
        else:
            net(n, (ref, pi)); net(inner(n), (ref, po))
    for ref in ('U4', 'U5', 'U6'):
        for h, oe in ((1, 1), (2, 19)):
            net('nABEN' if FAN_TYPE[(ref, h)] == 'A' else 'nDOEN', (ref, oe))
    net('nOEB', ('U7', 1), ('U7', 19))
    for ref in ('U4', 'U5', 'U6', 'U7'):
        net('GND', (ref, 10)); net('VCC', (ref, 20))
wire_244s()
# SRAMs (62256) and EEPROM (28C64): shared internal bus
SRAM_A = {10: 0, 9: 1, 8: 2, 7: 3, 6: 4, 5: 5, 4: 6, 3: 7, 25: 8, 24: 9, 21: 10, 23: 11, 2: 12, 26: 13, 1: 14}
MEM_D = {11: 0, 12: 1, 13: 2, 15: 3, 16: 4, 17: 5, 18: 6, 19: 7}
for ref, ce in (('U2', 'IA15'), ('U3', 'nCE1')):
    for p, a in SRAM_A.items(): net(f'IA{a}', (ref, p))
    for p, d in MEM_D.items(): net(f'ID{d}', (ref, p))
    net(ce, (ref, 20)); net('nSOE', (ref, 22)); net('nSWE', (ref, 27)); net('GND', (ref, 14)); net('VCC', (ref, 28))
for p, a in SRAM_A.items():
    if a <= 12: net(f'IA{a}', ('U12', p))
for p, d in MEM_D.items(): net(f'ID{d}', ('U12', p))
net('nECS', ('U12', 20), ('U12', 22)); net('GND', ('U12', 14)); net('VCC', ('U12', 28))
net('EP1', ('U12', 1), ('R12', 2)); net('EP26', ('U12', 26), ('R13', 2)); net('EP27', ('U12', 27), ('R14', 2))
net('VCC', ('R12', 1), ('R13', 1), ('R14', 1))
# glue logic
net('BUSMODE', ('U9', 9), ('U10', 9), ('U11', 12))
# Strobe gate: GATE = BUSMODE & (GATE | /HOLD).  The read/write decode (U8) opens only when the MCU drops HOLD,
# 5 us after BUSMODE has switched the address/data buffers on, and closes with BUSMODE.  Without it an 8080 that is
# stalled in a write cycle (pWR* stays low through wait states) would strobe the SRAM at a stale address at hand-over.
net('GATE', ('U11', 11), ('U8', 1), ('U8', 9), ('U10', 13)); net('nGATE', ('U10', 12), ('U9', 13))
net('GSET', ('U9', 11), ('U11', 13)); net('HOLD', ('U9', 12))
net('SEL', ('U8', 2), ('U8', 10), ('U11', 3))
net('SMEMR', ('U8', 4), ('U10', 11)); net('PDBIN', ('U8', 5)); net('nOEB', ('U8', 6), ('U11', 4))
net('nSMEMR', ('U10', 10), ('U9', 10))    # DO buffer enabled from status (sMEMR low), not from the read strobe: break-before-make on ID
net('WEB', ('U8', 8), ('U11', 9)); net('WR', ('U8', 12), ('U10', 2)); net('nSOUT', ('U8', 13), ('U10', 4))
net('GND', ('U8', 7)); net('VCC', ('U8', 14))
net('IA15', ('U9', 1), ('U9', 4)); net('IA14', ('U9', 2)); net('LOWMEM', ('U9', 3), ('U11', 1))
net('nIA14', ('U9', 5), ('U10', 6)); net('nCE1', ('U9', 6)); net('nDOEN', ('U9', 8))
net('GND', ('U9', 7)); net('VCC', ('U9', 14))
net('nPWR', ('U10', 1)); net('SOUT', ('U10', 3)); net('IA14', ('U10', 5)); net('nABEN', ('U10', 8))
net('GND', ('U10', 7)); net('VCC', ('U10', 14))
net('nPHANTOM', ('U11', 2)); net('nMOE', ('U11', 5)); net('nSOE', ('U11', 6)); net('nMWE', ('U11', 10)); net('nSWE', ('U11', 8))
net('GND', ('U11', 7)); net('VCC', ('U11', 14))
# MCU
for b in range(8): net(f'ID{b}', ('U1', 1 + b))                 # PB0..PB7 = pins 1..8
for b in range(8): net(f'IA{b}', ('U1', 40 - b))                # PA0..PA7 = pins 40..33
for b in range(7): net(f'IA{8 + b}', ('U1', 22 + b))           # PC0..PC6 = pins 22..28
net('nECS', ('U1', 29))                                          # PC7
net('nRESET', ('U1', 9)); net('VCC', ('U1', 10), ('U1', 30)); net('GND', ('U1', 11), ('U1', 31))
net('XTAL1', ('U1', 13))                                         # U1 pin 12 (XTAL2) unused: external clock
net('RXD', ('U1', 14)); net('TXD', ('U1', 15)); net('nRELOAD', ('U1', 16)); net('HOLD', ('U1', 17))
net('BUSMODE', ('U1', 18)); net('nMWE', ('U1', 19)); net('nMOE', ('U1', 20)); net('LEDOK', ('U1', 21))
# U1 pin 32 AREF: no connection
net('XTAL1', ('X1', 8)); net('VCC', ('X1', 14), ('X1', 1), ('C13', 1)); net('GND', ('X1', 7), ('C13', 2))
net('VCC', ('C19', 2)); net('GND', ('C19', 1))
net('VCC', ('R1', 1)); net('nRESET', ('R1', 2), ('D1', 2), ('C18', 2), ('J3', 5))
net('VCC', ('D1', 1))                                            # D1 cathode (pin 1, square) to +5 V
net('BUSMODE', ('R2', 1)); net('GND', ('R2', 2))
net('VCC', ('R3', 1)); net('nMOE', ('R3', 2))
net('VCC', ('R4', 1)); net('nMWE', ('R4', 2))
net('IA15', ('R5', 1)); net('GND', ('R5', 2))
net('VCC', ('R6', 1)); net('nPHANTOM', ('R6', 2))
net('VCC', ('R11', 1)); net('nECS', ('R11', 2))
net('LEDOK', ('R9', 2)); net('LED1A', ('R9', 1), ('LED1', 2)); net('GND', ('LED1', 1))
net('HOLD', ('R10', 2)); net('LED2A', ('R10', 1), ('LED2', 2)); net('GND', ('LED2', 1))
net('nRELOAD', ('SW1', 1)); net('GND', ('SW1', 3))      # pins 2 / 4: linked inside the switch, unused
net('GND', ('J2', 1)); net('FTDIVCC', ('J2', 3), ('JP2', 1)); net('VCC', ('JP2', 2))
net('RXD', ('J2', 4)); net('TXD', ('J2', 5)); net('DTR', ('J2', 6), ('C18', 1))     # J2 pin 2 (CTS) NC
net('ID6', ('J3', 1)); net('VCC', ('J3', 2)); net('ID7', ('J3', 3)); net('ID5', ('J3', 4)); net('GND', ('J3', 6))
# RDY hold
net('HOLD', ('R7', 1)); net('QB', ('R7', 2), ('R8', 1), ('Q1', 2)); net('GND', ('R8', 2), ('Q1', 1))
net('QC', ('Q1', 3), ('JP1', 2)); net('XRDY', ('JP1', 1)); net('PRDY', ('JP1', 3))
# power
net('+8V', ('PS1', 1), ('C14', 1)); net('GND', ('PS1', 2), ('C14', 2), ('C15', 2)); net('VCC', ('PS1', 3), ('C15', 1))
for ref, u in DECAP.items():
    net('VCC', (ref, 1)); net('GND', (ref, 2))        # pin 1 = upper pad (+5 V rail side)
net('VCC', ('C12', 1)); net('GND', ('C12', 2))
net('GND', ('C7', 1)); net('VCC', ('C7', 2))            # C7: pin 2 above U8 pin 14
net('WR', ('C20', 1)); net('GND', ('C20', 2))           # C20: pin 1 on the WR track just above U8 pin 12

NC_PINS = {('SW1', 2), ('SW1', 4), ('U1', 12), ('U1', 32), ('J2', 2), ('U8', 3), ('U8', 11)}
POWER = {'VCC', 'GND', '+8V'}

def check():
    used = {}
    for n, conns in NETS.items():
        for ref, pin in conns:
            assert ref in PARTS, (n, ref)
            assert pin in [p[0] for p in PARTS[ref]['pads']], (n, ref, pin)
            key = (ref, pin)
            assert key not in used, f'{key} in both {used[key]} and {n}'
            used[key] = n
    for ref, p in PARTS.items():
        if ref.startswith('P') and ref[1:].isdigit():
            continue
        for pd in p['pads']:
            if (ref, pd[0]) not in used and (ref, pd[0]) not in NC_PINS:
                raise AssertionError(f'unconnected {ref} pin {pd[0]}')
    for n, conns in NETS.items():
        if len(conns) < 2:
            raise AssertionError(f'net {n} has a single pin {conns}')
    return used

def part_pose(ref, variant=None):
    p = PARTS[ref]
    return p['x'], p['y'], p['rot']

def placed_pads(variant=None):
    pin2net = check()
    out = []
    for ref, p in PARTS.items():
        px, py, rot = part_pose(ref)
        a = math.radians(rot)
        for (pin, dx, dy, hole, size, shape) in p['pads']:
            rx, ry = dx * math.cos(a) - dy * math.sin(a), dx * math.sin(a) + dy * math.cos(a)
            layers = ('top', 'bot') if shape != 'smd' else (p['side'],)
            out.append((ref, pin, round(px + rx, 4), round(py + ry, 4), hole, size, shape, layers, pin2net.get((ref, pin))))
    return out

def outline(variant=None):
    return OUTLINE

# ---------------------------------------------------------------- pre-routed power (fixed copper)
RAIL = 1.5          # +5 V / GND rails and trunks
PWR8 = 1.5          # +8 V
STUB = 0.8          # rail -> pin stubs
SIG = 0.45          # signal tracks
VIA_D = 1.5         # via copper diameter (0.8 mm drill)
X_VCC, X_GND = 53.34, 57.15          # vertical trunks, both on the component side
YA_V, YA_G = YA + 3.81 + 2.54, YA - 3.81 - 2.54        # row A: +5 V rail (solder side) above, GND rail (component side) below
YC_V, YC_G = YC + 7.62 + 2.54, YC - 7.62 - 2.54        # row C: +5 V rail (component side) above, GND rail (solder side) below
ROW_A = ['U10', 'U11', 'U4', 'U5', 'U6', 'U7', 'U8']
ROW_C = ['U2', 'U3', 'U12', 'U9']
FIXED_VIAS = []     # (net, x, y)

# ---- bus band: lane y per net.  Lanes on pin rows of U1's right column (r) and in the gaps between
# them (g, fed from U1's left column or free for decode signals).
def _r(k): return round(MCU_Y0 - k * 2.54, 4)
def _g(k): return round(MCU_Y0 - k * 2.54 - 1.27, 4)
LANES = {}
for k in range(8):
    LANES[f'IA{k}'] = _r(k); LANES[f'ID{k}'] = _g(k)
# Lane order as fabricated and tested on rev A.  Rev B deliberately keeps it: WR (beside IA14) could only move
# nearer to the read-strobe lanes, and without a ground plane under this channel one lane more or less changes the
# coupling by a few tens of percent at best, in an unknown direction.  C20 at U8 pin 12 is what cures the fault.
LANES.update({'IA15': _r(8), 'nSOE': _g(8), 'nSWE': _r(9), 'nOEB': _g(9), 'SEL': _r(10), 'nSOUT': _g(10),
              'nECS': _r(11), 'WR': _g(11), 'IA14': _r(12), 'LOWMEM': _g(12), 'IA13': _r(13), 'GATE': _g(13),
              'IA12': _r(14), 'nIA14': _g(14), 'IA11': _r(15), 'nDOEN': _g(15), 'IA10': _r(16), 'nSMEMR': _g(16),
              'IA9': _r(17), 'BUSMODE': _g(17), 'IA8': _r(18), 'nMWE': _g(18), 'nMOE': _g(19)})
# long nets between the two ends of row A (and U9): they get a lane too, instead of weaving under the row-A ICs.
# g(10), g(11), g(13), g(16) are free under U1 (left-column pins GND, XTAL2, RXD, HOLD have no lane of their own).
LONG_LANES = {'WR', 'nSOUT', 'GATE', 'nSMEMR', 'SEL', 'nOEB'}
BUS_LANES = list(LANES)

def _pads():
    return {(t[0], t[1]): t for t in placed_pads()}

def _segd(px, py, a, b):
    (x1, y1), (x2, y2) = a, b
    dx, dy = x2 - x1, y2 - y1; L2 = dx * dx + dy * dy
    t = 0 if L2 == 0 else max(0, min(1, ((px - x1) * dx + (py - y1) * dy) / L2))
    return math.hypot(px - (x1 + t * dx), py - (y1 + t * dy))

def _ssd(a1, a2, b1, b2):
    import itertools
    def cross(o, a, b): return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    d1, d2, d3, d4 = cross(b1, b2, a1), cross(b1, b2, a2), cross(a1, a2, b1), cross(a1, a2, b2)
    if (d1 > 0) != (d2 > 0) and (d3 > 0) != (d4 > 0) and 0 not in (d1, d2, d3, d4):
        return 0.0
    return min(_segd(*a1, b1, b2), _segd(*a2, b1, b2), _segd(*b1, a1, a2), _segd(*b2, a1, a2))

def bus_routes():
    """Deterministic bus wiring: U1 pins onto their lanes, a vertical component-side drop from every
    other IC pin of a lane net to one via on its lane, the lanes themselves.  A drop that would clash
    with anything is left to the router (reported)."""
    pads = _pads()
    out = []; vias = []; skipped = []
    xL, xR = MCU_X - 7.62, MCU_X + 7.62
    attach = {n: [] for n in LANES}
    def spans(n):
        refs = {r for (r, p) in NETS[n]}
        return 'U1' in refs or (refs & set(ROW_A) and refs & set(ROW_C)) or n in LONG_LANES

    # U1: right-column pins sit on their lane, left-column pins step under the socket into the gap lane
    for (ref, pin), t in pads.items():
        if ref != 'U1' or t[8] not in LANES or not spans(t[8]): continue
        n, x, y = t[8], t[2], t[3]
        if abs(x - xR) < 0.01:
            attach[n].append(x)
        else:
            out.append((n, 'bot', [(x, y), (x + 1.27, y - 1.27)], SIG))
            attach[n].append(x + 1.27)
    # obstacles for the drops: pads (top copper) and top-layer drops / vias placed so far
    top_pads = [(t[2], t[3], (t[5] / 2 if t[6] != 'smd' else max(t[5]) / 2), t[8]) for t in pads.values() if 'top' in t[7]]
    placed_segs = []      # (a, b, net) top layer
    placed_vias = [(x, y, n) for (n, x, y) in FIXED_VIAS]
    def ok_path(n, pts, via):
        for (kx0, ky0, kx1, ky1) in KEEPOUT_TOP:          # no component-side copper under the oscillator can
            for a, b in zip(pts, pts[1:]):
                if min(a[0], b[0]) < kx1 and max(a[0], b[0]) > kx0 and min(a[1], b[1]) < ky1 and max(a[1], b[1]) > ky0: return False
        for a, b in zip(pts, pts[1:]):
            for (px, py, r, pn) in top_pads:
                if pn != n and _segd(px, py, a, b) < r + 0.20 + SIG / 2 - 1e-6: return False
            for (c, d, m) in placed_segs:
                if m != n and _ssd(a, b, c, d) < SIG + 0.20 - 1e-6: return False
            for (vx, vy, m) in placed_vias:
                if m != n and _segd(vx, vy, a, b) < VIA_D / 2 + 0.20 + SIG / 2 - 1e-6: return False
        vx, vy = via
        for (px, py, r, pn) in top_pads:
            if pn != n and math.hypot(px - vx, py - vy) < r + 0.20 + VIA_D / 2 - 1e-6: return False
        for (wx, wy, m) in placed_vias:
            if math.hypot(wx - vx, wy - vy) < VIA_D + 0.20 - 1e-6 and (m != n or (wx, wy) != (vx, vy)): return False
        for (c, d, m) in placed_segs:
            if m != n and _segd(vx, vy, c, d) < VIA_D / 2 + 0.20 + SIG / 2 - 1e-6: return False
        return True
    cand = []
    for n in LANES:
        if not spans(n): continue
        per_ic = {}
        for (ref, pin) in NETS[n]:
            if ref in ROW_A + ROW_C:
                per_ic.setdefault(ref, []).append(pin)
        for ref, pins in per_ic.items():          # one drop per IC: the pin nearest to the lane
            pin = min(pins, key=lambda p: abs(pads[(ref, p)][3] - LANES[n]))
            cand.append((n, ref, pin))
    order = sorted(cand, key=lambda k: (k[0] not in ('WR', 'nSOUT'), abs(pads[(k[1], k[2])][3] - LANES[k[0]])))
    for (n, ref, pin) in order:
        L = LANES[n]; _, _, x, y = pads[(ref, pin)][:4]
        rowA = ref in ROW_A
        far = (y < YA) if rowA else (y > YC)          # pin row facing away from the bus band
        cands = []
        if not far:
            cands.append([(x, y), (x, L)])
        for g in (1.27, -1.27):
            sy = 1.27 if rowA else -1.27
            if far:
                cands.append([(x, y), (x + g, y + sy), (x + g, L)])
            else:
                cands.append([(x, y), (x, y + (2.54 if rowA else -2.54)), (x + g, y + (3.81 if rowA else -3.81)), (x + g, L)])
        for pts in cands:
            via = pts[-1]
            if ok_path(n, pts, via):
                out.append((n, 'top', [(round(a, 4), round(b, 4)) for a, b in pts], SIG))
                for a, b in zip(pts, pts[1:]): placed_segs.append((a, b, n))
                placed_vias.append((via[0], via[1], n)); vias.append((n, round(via[0], 4), round(via[1], 4)))
                attach[n].append(via[0])
                break
        else:
            skipped.append((n, ref, pin))
    for n, xs in attach.items():
        if len(xs) >= 1 and spans(n):
            L = LANES[n]
            x0, x1 = min(xs), max(xs)
            if x1 - x0 > 0.01:
                out.append((n, 'bot', [(round(x0, 4), L), (round(x1, 4), L)], SIG))
    FIXED_VIAS.extend(vias)
    bus_routes.skipped = skipped
    return out

ESC_Y0, ESC_DX = 1.27, 1.905
def escapes():
    """Edge-finger escapes: every used component-side contact goes up, jogs 45 degrees right by 1.905 mm
    and drops to the solder side through a via, so all bus signals leave the connector on the solder side
    in an orderly comb (solder-side contacts simply run straight up)."""
    out = []
    for k, n in S100.items():
        if n in ('+8V', 'GND'):
            continue
        x = finger_x(k)
        if n not in FAN_ENTRY or n in TOP_DIRECT:   # control contact: straight stub (router / fan continues in line)
            out.append((n, 'top' if k <= 50 else 'bot', [(round(x, 4), FING_Y1 - 0.3), (round(x, 4), ESC_Y0 + ESC_DX)], SIG))
            continue
        if k <= 50:
            dxe = esc_dx(k)
            vx, vy = x + dxe, ESC_Y0 + ESC_DX
            out.append((n, 'top', [(round(x, 4), FING_Y1 - 0.3), (round(x, 4), ESC_Y0), (round(vx, 4), round(vy, 4))], SIG))
            FIXED_VIAS.append((n, round(vx, 4), round(vy, 4)))
        else:
            out.append((n, 'bot', [(round(x, 4), FING_Y1 - 0.3), (round(x, 4), ESC_Y0 + ESC_DX)], SIG))
    return out

def power_routes():
    out = []
    def T(net, layer, pts, w=RAIL):
        out.append((net, layer, [(round(x, 4), round(y, 4)) for x, y in pts], w))
    pads = _pads()
    P = lambda r, n: (pads[(r, n)][2], pads[(r, n)][3])
    # +8 V: finger 1 (top) straight up into PS1 pin 1; finger 51 (bottom) joins through a via
    x8 = finger_x(1); px, py = P('PS1', 1)
    T('+8V', 'top', [(x8, FING_Y1 - 0.3), (x8, py - 1.905), (px, py - 1.27), (px, py)], PWR8)
    T('+8V', 'bot', [(x8, FING_Y1 - 0.3), (x8, 3.81)], PWR8)
    FIXED_VIAS.append(('+8V', x8, 3.81))
    T('+8V', 'top', [(px, py), P('C14', 1)], PWR8)
    # GND: PS1 / C14- / C15- on the solder side at y 11.43, up through a via into the GND trunk
    gx, gy = P('PS1', 2); YG = 11.43; c14 = P('C14', 2); c15 = P('C15', 2)
    T('GND', 'bot', [(gx, gy), (gx, YG)])
    T('GND', 'bot', [c14, (c14[0], YG), (X_GND, YG)])
    T('GND', 'bot', [c15, (c15[0], YG)])
    FIXED_VIAS.append(('GND', X_GND, YG))
    T('GND', 'top', [(X_GND, YG), (X_GND, YC_G)])
    # +5 V: PS1 pin 3 -> C15+ -> VCC trunk
    vx, vy = P('PS1', 3)
    T('VCC', 'top', [(vx, vy), (X_VCC, vy), (X_VCC, YC_V)])   # trunk (component side)
    # row A: GND rail on the component side (from the trunk), +5 V rail on the solder side (via at the trunk)
    xa_end = max(P(u, 7 if PARTS[u]['value'] in ('74AHCT04', '74AHCT08', '74HCT20', '74HCT00') else 10)[0] for u in ROW_A) + 0.0
    T('GND', 'top', [(X_GND, YA_G), (xa_end, YA_G)])
    xf = finger_x(50)
    FIXED_VIAS.append(('GND', xf, YA_G))
    T('GND', 'bot', [(xf, YA_G), (xf, FING_Y1 - 0.3)])
    T('GND', 'top', [(xf, FING_Y1 - 0.3), (xf, ESC_Y0 + ESC_DX)], STUB)
    FIXED_VIAS.append(('GND', xf, ESC_Y0 + ESC_DX))
    FIXED_VIAS.append(('VCC', X_VCC, YA_V))
    T('VCC', 'bot', [(X_VCC, YA_V), (P('U8', 14)[0], YA_V)])
    # row C: +5 V rail on the component side, GND rail on the solder side (via at the trunk)
    XC0 = 88.9
    FIXED_VIAS.append(('VCC', X_VCC, YC_V)); FIXED_VIAS.append(('VCC', XC0, YC_V))
    T('VCC', 'bot', [(X_VCC, YC_V), (XC0, YC_V)])
    T('VCC', 'top', [(XC0, YC_V), (P('R11', 1)[0], YC_V)])
    T('VCC', 'bot', [P('R1', 1), P('R4', 1)], STUB)          # left bank: R1, D1, R3, R4 pull-ups on one straight line
    FIXED_VIAS.append(('GND', X_GND, YC_G))
    T('GND', 'bot', [(X_GND, YC_G), (P('U9', 7)[0], YC_G)])
    # X1 and its decoupling cap C13, straight onto the two trunks
    x1g, x1v, x1e = P('X1', 7), P('X1', 14), P('X1', 1)
    T('GND', 'top', [(X_GND, x1g[1]), x1g], STUB)
    T('VCC', 'bot', [(X_VCC, x1v[1]), x1e, x1v], STUB); FIXED_VIAS.append(('VCC', X_VCC, x1v[1]))
    c13v, c13g = P('C13', 1), P('C13', 2)
    T('VCC', 'bot', [c13v, (X_VCC, c13v[1])], STUB); FIXED_VIAS.append(('VCC', X_VCC, c13v[1]))
    T('GND', 'bot', [c13g, (X_GND, c13g[1])], STUB); FIXED_VIAS.append(('GND', X_GND, c13g[1]))
    # IC power pins
    for u in ROW_A + ROW_C:
        rowA = u in ROW_A
        for ref, pin in NETS['VCC']:
            if ref == u:
                x, y = P(u, pin); T('VCC', 'bot' if rowA else 'top', [(x, y), (x, YA_V if rowA else YC_V)], STUB)
        for ref, pin in NETS['GND']:
            if ref == u:
                x, y = P(u, pin)
                if (rowA and y < YA) or (not rowA and y < YC):
                    T('GND', 'top' if rowA else 'bot', [(x, y), (x, YA_G if rowA else YC_G)], STUB)
    # decoupling caps: upper pad to the +5 V rail, lower pad to the GND rail
    for ref, u in DECAP.items():
        rowA = u in ROW_A
        (x1, y1), (x2, y2) = P(ref, 1), P(ref, 2)
        T('VCC', 'bot' if rowA else 'top', [(x1, y1), (x1, YA_V if rowA else YC_V)], STUB)
        T('GND', 'top' if rowA else 'bot', [(x2, y2), (x2, YA_G if rowA else YC_G)], STUB)
    # U1: pin 10 (+5 V) to the trunk on the solder side, pin 11 (GND) to its trunk on the component side;
    # pins 30/31 joined to 10/11 under the socket; C12 sits on both stubs
    a10, a11, a30, a31 = P('U1', 10), P('U1', 11), P('U1', 30), P('U1', 31)
    ym = (a10[1] + a11[1]) / 2
    T('VCC', 'bot', [a10, (X_VCC, a10[1])], STUB); FIXED_VIAS.append(('VCC', X_VCC, a10[1]))
    T('GND', 'top', [a11, (X_GND, a11[1])], STUB)
    T('VCC', 'bot', [a10, (a10[0] + 1.27, ym), (a30[0] - 1.27, ym), a30], STUB)
    T('GND', 'top', [a11, (a11[0] + 1.27, ym), (a31[0] - 1.27, ym), a31], STUB)
    # X1 pin 14 straight to C12 / U1 pin 10 (short decoupling loop for the oscillator)
    xl = 66.04
    T('VCC', 'bot', [(xl, P('X1', 14)[1]), (xl, a10[1])], STUB)
    # C7 (U8): GND up through the gap between U7 and U8, +5 V straight up from U8 pin 14
    c7g, c7v, u14 = P('C7', 1), P('C7', 2), P('U8', 14)
    T('GND', 'top', [(c7g[0], YA_G), c7g], STUB)
    T('VCC', 'bot', [(u14[0], YA_V), c7v], STUB)
    # C20 (U8 pin 12): its ground pad returns to U8 pin 7 round the end of the IC, on the solder side
    c20g, u7 = P('C20', 2), P('U8', 7)
    # (0.65 mm wide, 1.55 mm right of the pin column: 0.4 mm from U8's pads and 3.5 mm from the board edge;
    #  0.65 and not 0.6 so that the 0.6 mm aperture in the copper Gerbers is the ground pour and nothing else)
    T('GND', 'bot', [c20g, (u7[0] + 0.28, c20g[1]), (u7[0] + 1.55, c20g[1] - 1.27), (u7[0] + 1.55, u7[1] + 1.55), u7], 0.65)
    return out

FAN_TRACK0, FAN_PITCH = 4.445, 1.27
FAN_EXTRA = 0
STROBE_TRACK = {'nPWR': 0, 'SMEMR': 0, 'PDBIN': 1}   # control strobes on the two lowest tracks
TOP_DIRECT = {'SMEMR'}        # component-side contact runs straight up to its (lowest) track, no escape via
def fan_routes():
    """Two-layer channel routing of the finger fan: every bit runs up its stub on the solder side,
    turns through a via onto its own component-side horizontal track, and drops back through a via
    above its buffer pin, then up into the pin (or through the gap and under the body into a top-row
    pin).  Horizontals (component side) and verticals (solder side) never meet on the same layer, so
    tracks only have to avoid overlapping each other: interval colouring, deepest signals lowest."""
    pairs = sorted(FAN_PAIRS)
    y_max = YA_G - 0.75 - 0.20 - VIA_D / 2      # vias stay clear of the row-A GND rail (component side)
    ntr = int((y_max - FAN_TRACK0) / FAN_PITCH) + 1 + FAN_EXTRA
    sig = {n: (sx, ex) for (sx, ex, n, e) in pairs}
    # column constraints: a stub (lower vertical, below its track) and an entry (upper vertical, above its
    # track) in the same column need the stub's track at least two tracks below the entry's track
    after = {n: set() for n in sig}            # n -> nets that must be at least 2 tracks above n
    for a, (sa, ea) in sig.items():
        for b, (sb, eb) in sig.items():
            if a != b and abs(sa - eb) < 1.0:
                after[a].add(b)
    indeg = {n: 0 for n in sig}
    for a in after:
        for b in after[a]: indeg[b] += 1
    order = []; ready = sorted([n for n in sig if indeg[n] == 0], key=lambda n: min(sig[n]))
    while ready:
        n = ready.pop(0); order.append(n)
        for b in after[n]:
            indeg[b] -= 1
            if indeg[b] == 0: ready.append(b)
    if len(order) != len(sig): raise RuntimeError('fan: cyclic column constraints')
    occ = [[] for _ in range(ntr)]
    where = {}
    for n, k in STROBE_TRACK.items():
        sx, ex = sig[n]; occ[k].append((min(sx, ex) - 0.95, max(sx, ex) + 0.95)); where[n] = k
    for n in order:
        if n in STROBE_TRACK: continue
        sx, ex = sig[n]; a, b = min(sx, ex) - 0.95, max(sx, ex) + 0.95
        lo = max([where[m] + 2 for m in sig if n in after[m] and m in where] + [2])
        esc = [(x, y) for (m, x, y) in FIXED_VIAS if abs(y - FAN_Y0) < 0.01]
        def vias_ok(k):
            yk = FAN_TRACK0 + k * FAN_PITCH
            return all(math.hypot(vx - ex_, vy - yk) >= VIA_D + 0.2 for (vx, vy) in esc for ex_ in (sx, ex))
        for k in range(lo, ntr):
            if all(b < c or a > dd for (c, dd) in occ[k]) and vias_ok(k):
                occ[k].append((a, b)); where[n] = k; break
        else:
            raise RuntimeError(f'fan: out of tracks at {n}')
    out = []
    for (sx, ex, n, e) in pairs:
        ref, ent = FAN_ENTRY[n]
        y = round(FAN_TRACK0 + where[n] * FAN_PITCH, 4)
        px, py = _pin_xy(ref, ent[3][1 if ref == 'U7' else 0])  # (U8 entries carry (pin, pin))
        if n in TOP_DIRECT:
            out.append((n, 'top', [(round(sx, 4), FAN_Y0), (round(sx, 4), y), (round(ex, 4), y)], SIG))
            FIXED_VIAS.append((n, round(ex, 4), y))
        else:
            out.append((n, 'bot', [(round(sx, 4), FAN_Y0), (round(sx, 4), y)], SIG))
            out.append((n, 'top', [(round(sx, 4), y), (round(ex, 4), y)], SIG))
            FIXED_VIAS.append((n, round(sx, 4), y)); FIXED_VIAS.append((n, round(ex, 4), y))
        up = [(round(ex, 4), y)]
        up += [(px, py)] if ent[1] == 'pin' else [(round(ex, 4), round(py - 1.27, 4)), (px, py)]
        out.append((n, 'bot', up, SIG))
    fan_routes.skipped = []
    fan_routes.ntracks = (ntr, max(where.values()) + 1)
    return out

def preroutes(variant=None):
    FIXED_VIAS.clear()
    out = power_routes() + escapes() + bus_routes() + fan_routes()
    pads = placed_pads()
    bad = []
    for (n, layer, pts, w) in out:
        for (ref, pin, x, y, hole, size, shape, layers, pn) in pads:
            if pn == n or layer not in layers: continue
            for a, b in zip(pts, pts[1:]):
                if shape == 'smd':
                    hw, hh = size[0] / 2, size[1] / 2
                    dmin = 9e9
                    for k in range(41):
                        px = a[0] + (b[0] - a[0]) * k / 40; py = a[1] + (b[1] - a[1]) * k / 40
                        dmin = min(dmin, math.hypot(max(abs(px - x) - hw, 0), max(abs(py - y) - hh, 0)))
                    hit = dmin < w / 2 + 0.2 - 1e-6
                else:
                    hit = _segd(x, y, a, b) < size / 2 + w / 2 + 0.2 - 1e-6
                if hit:
                    bad.append((n, layer, ref, pin)); break
    if bad:
        raise RuntimeError(f'fixed copper touches foreign pads: {bad[:8]}')
    return out

def overlap_check(margin=0.2):
    items = []
    for (ref, pin, x, y, hole, size, shape, layers, net_) in placed_pads():
        hw, hh = (size[0] / 2, size[1] / 2) if shape == 'smd' else (size / 2, size / 2)
        for L in layers:
            items.append((ref, L, x - hw, y - hh, x + hw, y + hh, 'pad'))
    for ref, p in PARTS.items():
        if ref.startswith('P') and ref[1:].isdigit():
            continue
        x, y, rot = part_pose(ref)
        w, h = p['body']
        items.append((ref, 'body', x - w / 2, y - h / 2, x + w / 2, y + h / 2, 'body'))
    bad = set()
    for i in range(len(items)):
        for j in range(i + 1, len(items)):
            a, b = items[i], items[j]
            if a[0] == b[0]: continue
            if a[6] == 'pad' and b[6] == 'pad' and a[1] != b[1]: continue
            if a[2] < b[4] + margin and b[2] < a[4] + margin and a[3] < b[5] + margin and b[3] < a[5] + margin:
                if a[6] == 'body' and b[6] == 'body':
                    bad.add((a[0], b[0], 'bodies'))
                elif a[6] == 'body' or b[6] == 'body':
                    if {a[0], b[0]} & set(DECAP):    # caps sit in the gaps: their own pads only
                        pass
                    bad.add((a[0], b[0], 'pad/body'))
                else:
                    bad.add((a[0], b[0], 'pads'))
    return sorted(bad)

if __name__ == '__main__':
    used = check()
    print(len(PARTS), 'parts', len(NETS), 'nets', len(used), 'connections')
    print('overlaps:', overlap_check())
    pr = preroutes()
    print(len(pr), 'pre-routed tracks,', len(FIXED_VIAS), 'fixed vias; bus drops left to the router:', bus_routes.skipped,
          '; fan tracks (available, used):', fan_routes.ntracks)
