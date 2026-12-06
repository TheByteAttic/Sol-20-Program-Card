# Copyright (c) 2026 by The Byte Attic B.V.
"""Net-label schematic of the Sol-20 Program Card as a 2-page A3 PDF (matplotlib), drawn from design.NETS."""
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from matplotlib.backends.backend_pdf import PdfPages
from design import NETS, PARTS, S100

PIN2NET = {(r, p): n for n, cs in NETS.items() for (r, p) in cs}
COPY = 'Copyright (C) 2026 by The Byte Attic B.V.  Released under the MIT licence.'

N244 = {1: '/1OE', 2: '1A1', 3: '2Y4', 4: '1A2', 5: '2Y3', 6: '1A3', 7: '2Y2', 8: '1A4', 9: '2Y1', 10: 'GND',
        11: '2A1', 12: '1Y4', 13: '2A2', 14: '1Y3', 15: '2A3', 16: '1Y2', 17: '2A4', 18: '1Y1', 19: '/2OE', 20: 'VCC'}
N00 = {1: '1A', 2: '1B', 3: '1Y', 4: '2A', 5: '2B', 6: '2Y', 7: 'GND', 8: '3Y', 9: '3A', 10: '3B', 11: '4Y', 12: '4A', 13: '4B', 14: 'VCC'}
N04 = {1: '1A', 2: '1Y', 3: '2A', 4: '2Y', 5: '3A', 6: '3Y', 7: 'GND', 8: '4Y', 9: '4A', 10: '5Y', 11: '5A', 12: '6Y', 13: '6A', 14: 'VCC'}
N20 = {1: '1A', 2: '1B', 3: 'NC', 4: '1C', 5: '1D', 6: '1Y', 7: 'GND', 8: '2Y', 9: '2A', 10: '2B', 11: 'NC', 12: '2C', 13: '2D', 14: 'VCC'}
NRAM = {1: 'A14', 2: 'A12', 3: 'A7', 4: 'A6', 5: 'A5', 6: 'A4', 7: 'A3', 8: 'A2', 9: 'A1', 10: 'A0', 11: 'IO0', 12: 'IO1', 13: 'IO2',
        14: 'GND', 15: 'IO3', 16: 'IO4', 17: 'IO5', 18: 'IO6', 19: 'IO7', 20: '/CE', 21: 'A10', 22: '/OE', 23: 'A11', 24: 'A9',
        25: 'A8', 26: 'A13', 27: '/WE', 28: 'VCC'}
NEE = dict(NRAM); NEE.update({1: 'RDY/BSY (VPP)', 26: 'NC (A13)', 27: '/WE (/PGM, A14)'})
NMCU = {1: 'PB0', 2: 'PB1', 3: 'PB2', 4: 'PB3', 5: 'PB4', 6: 'PB5 MOSI', 7: 'PB6 MISO', 8: 'PB7 SCK', 9: '/RESET', 10: 'VCC',
        11: 'GND', 12: 'XTAL2', 13: 'XTAL1', 14: 'PD0 RXD', 15: 'PD1 TXD', 16: 'PD2', 17: 'PD3', 18: 'PD4', 19: 'PD5', 20: 'PD6',
        21: 'PD7', 22: 'PC0', 23: 'PC1', 24: 'PC2', 25: 'PC3', 26: 'PC4', 27: 'PC5', 28: 'PC6', 29: 'PC7', 30: 'AVCC', 31: 'GND',
        32: 'AREF', 33: 'PA7', 34: 'PA6', 35: 'PA5', 36: 'PA4', 37: 'PA3', 38: 'PA2', 39: 'PA1', 40: 'PA0'}
PINNAMES = {'U4': N244, 'U5': N244, 'U6': N244, 'U7': N244, 'U8': N20, 'U9': N00, 'U10': N04, 'U11': {**N00},
            'U2': NRAM, 'U3': NRAM, 'U12': NEE, 'U1': NMCU,
            'PS1': {1: '+VIN', 2: 'GND', 3: '+VOUT'}, 'Q1': {1: 'E', 2: 'B', 3: 'C'},
            'J2': {1: 'GND', 2: 'CTS', 3: 'VCC', 4: 'TXO', 5: 'RXI', 6: 'DTR'},
            'J3': {1: 'MISO', 2: 'VCC', 3: 'SCK', 4: 'MOSI', 5: '/RST', 6: 'GND'}, 'SW1': {1: '', 2: '', 3: '', 4: ''},
            'JP1': {1: 'XRDY', 2: 'COM', 3: 'PRDY'}, 'JP2': {1: 'FTDI', 2: '+5V'}, 'X1': {1: 'EN (NC)', 7: 'GND', 8: 'OUT', 14: 'VCC'}}

def col(n):
    return '#7b241c' if n in ('GND', 'VCC', '+8V') else ('#888' if n == 'NC' else '#1a5276')

def draw_ic(ax, ref, x, y, w, left, right, title=None, pitch=0.40, fs=6.3):
    n = max(len(left), len(right))
    h = (n + 1) * pitch
    ax.add_patch(Rectangle((x, y - h), w, h, fill=False, lw=1.1))
    p = PARTS[ref]
    ax.text(x + w / 2, y + 0.12, title or f'{ref}  {p["value"]}', ha='center', va='bottom', fontsize=7.6, weight='bold')
    names = PINNAMES.get(ref, {})
    for side, pins in (('L', left), ('R', right)):
        for k, pin in enumerate(pins):
            py = y - (k + 1) * pitch
            net = PIN2NET.get((ref, pin), 'NC')
            if side == 'L':
                ax.plot([x - 0.8, x], [py, py], 'k', lw=0.8)
                ax.text(x + 0.07, py, f'{pin} {names.get(pin, "")}', ha='left', va='center', fontsize=fs)
                ax.text(x - 0.88, py, net, ha='right', va='center', fontsize=fs + 0.4, color=col(net))
            else:
                ax.plot([x + w, x + w + 0.8], [py, py], 'k', lw=0.8)
                ax.text(x + w - 0.07, py, f'{names.get(pin, "")} {pin}', ha='right', va='center', fontsize=fs)
                ax.text(x + w + 0.88, py, net, ha='left', va='center', fontsize=fs + 0.4, color=col(net))
    return h

def frame(fig, title, page):
    ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, 42); ax.set_ylim(0, 29.7); ax.axis('off')
    ax.add_patch(Rectangle((0.5, 0.5), 41, 28.7, fill=False, lw=1.2))
    ax.text(21, 28.65, title, ha='center', fontsize=13, weight='bold')
    ax.text(21, 28.15, 'net-label schematic: pins carrying the same label are connected.  Signals whose name starts with n are active low.',
            ha='center', fontsize=8.5)
    ax.text(41.2, 0.75, f'{COPY}    sheet {page}/2', ha='right', va='bottom', fontsize=7.5)
    return ax

def main(out='schematic.pdf'):
    with PdfPages(out) as pdf:
        # ---------------- sheet 1: bus interface + logic
        fig = plt.figure(figsize=(16.54, 11.69))
        ax = frame(fig, 'Sol-20 Program Card, rev B  -  S-100 interface and address decode', 1)
        used = sorted(S100)
        top = [k for k in used if k <= 50]; bot = [k for k in used if k > 50]
        ax.add_patch(Rectangle((2.6, 27.4 - (max(len(top), len(bot)) + 1) * 0.40), 4.6, (max(len(top), len(bot)) + 1) * 0.40, fill=False, lw=1.1))
        ax.text(4.9, 27.52, 'S-100 edge (used pins)', ha='center', va='bottom', fontsize=7.6, weight='bold')
        for k, pin in enumerate(top):
            py = 27.4 - (k + 1) * 0.40
            ax.text(2.67, py, f'{pin}', ha='left', va='center', fontsize=6.3)
            ax.plot([2.6 - 0.8, 2.6], [py, py], 'k', lw=0.8); ax.text(1.72, py, S100[pin], ha='right', va='center', fontsize=6.7, color=col(S100[pin]))
        for k, pin in enumerate(bot):
            py = 27.4 - (k + 1) * 0.40
            ax.text(7.13, py, f'{pin}', ha='right', va='center', fontsize=6.3)
            ax.plot([7.2, 8.0], [py, py], 'k', lw=0.8); ax.text(8.08, py, S100[pin], ha='left', va='center', fontsize=6.7, color=col(S100[pin]))
        ax.text(2.0, 13.2, 'pins 1-50 component side, 51-100 solder side.\nGND only on pins 50 and 100 (20/53/70 are\nnot ground on the Sol / early S-100).', fontsize=6.5, va='top')
        ins = [2, 4, 6, 8, 11, 13, 15, 17, 1, 19, 10]; outs = [18, 16, 14, 12, 9, 7, 5, 3, 20]
        for k, u in enumerate(('U4', 'U5', 'U6', 'U7')):
            draw_ic(ax, u, 12.4 + (k % 2) * 7.6, 27.4 - (k // 2) * 6.2, 2.6, ins, outs, f'{u}  {PARTS[u]["value"]}')
        ax.text(12.4, 15.95, 'Bit-to-channel order of U4-U6 (and U4/U5/U6 half enables) is chosen so the edge-contact\n'
                'fan-in needs no crossings; any bit may use any channel, since each IA/ID line is the same bit.', fontsize=6.5, va='top')
        logic = [('U8', [1, 2, 4, 5, 9, 10, 12, 13, 3, 11, 7], [6, 8, 14]), ('U9', [1, 2, 4, 5, 9, 10, 12, 13, 7], [3, 6, 8, 11, 14]),
                 ('U10', [1, 3, 5, 9, 11, 13, 7], [2, 4, 6, 8, 10, 12, 14]), ('U11', [1, 2, 4, 5, 9, 10, 12, 13, 7], [3, 6, 8, 11, 14])]
        for k, (u, L, R) in enumerate(logic):
            draw_ic(ax, u, 12.4 + (k % 2) * 7.6, 14.2 - (k // 2) * 5.6, 2.6, L, R)
        txt = ['Decode (all on the card-side bus, IA = buffered address, ID = card data bus):',
               '  LOWMEM = /(IA15 & IA14)              (U9a)     card answers 0000-BFFF',
               '  SEL    = LOWMEM & nPHANTOM           (U11a)    Sol drives PHANTOM* low for the first',
               '                                                 4 fetches after reset (ROM jump)',
               '  GATE   = BUSMODE & (GATE | /HOLD)   (U11d, U9d, U10f)  strobe gate: opens when the MCU',
               '           drops HOLD (address / data buffers already on), closes with BUSMODE',
               '  nOEB   = /(GATE & SEL & sMEMR & pDBIN)  (U8a)  read: SRAM /OE and U7 enable',
               '  WEB    = /(GATE & SEL & /pWR & /sOUT)   (U8b)  memory write',
               '  nDOEN  = /(BUSMODE & /sMEMR)  (U9c, U10e)  U6 drives ID except in memory-read cycles',
               '           (status, not strobe: break-before-make on ID)',
               '  nABEN  = /BUSMODE                    (U10d)    U4/U5 drive IA in bus mode',
               '  nSOE   = nOEB & nMOE,  nSWE = WEB & nMWE   (U11b/c)  bus or MCU strobes',
               '  U2 /CE = IA15 (0000-7FFF);  U3 /CE = nCE1 = /(IA15 & /IA14)  (U9b) (8000-BFFF)',
               '',
               'BUSMODE low (R2, MCU in reset or loading): S-100 buffers off, bus strobes gated off,',
               'IA15 held low by R5 so the MCU sees bank 0.',
               '',
               'Logic family: 74HCT and 74AHCT (TTL-level inputs from the 8080 bus; the pull',
               'resistors on BUSMODE and the strobes need CMOS inputs).  U7 is 74LS244: the Sol',
               'terminates every DIO line with 330R to +5 V and 680R to ground, so a low needs',
               'about 13 mA.  U4-U6 stay HCT.',
               '',
               'C20 (470 pF, sheet 2) sits between WR at U8 pin 12 and GND: in the Sol the idle',
               'WR line carried noise bursts that U8 took for write strobes.  Required.',
               'U10 must be a 74AHCT04: a 74LS04 and a 74HC14 were tried and fail.']
        assert max(len(t) for t in txt) <= 88, 'note runs off the sheet'
        for k, t in enumerate(txt):
            ax.text(27.7, 27.0 - k * 0.46, t, fontsize=7.2, family='monospace', va='top')
        pdf.savefig(fig); plt.close(fig)
        # ---------------- sheet 2: memories, MCU, power, misc
        fig = plt.figure(figsize=(16.54, 11.69))
        ax = frame(fig, 'Sol-20 Program Card, rev B  -  memories, loader MCU, power', 2)
        ramL = [10, 9, 8, 7, 6, 5, 4, 3, 25, 24, 21, 23, 2, 26, 1, 20, 22, 27]
        ramR = [11, 12, 13, 15, 16, 17, 18, 19, 28, 14]
        draw_ic(ax, 'U2', 2.6, 27.4, 2.7, ramL, ramR, 'U2  AS6C62256  bank 0')
        draw_ic(ax, 'U3', 10.6, 27.4, 2.7, ramL, ramR, 'U3  AS6C62256  bank 1')
        draw_ic(ax, 'U12', 18.6, 27.4, 3.2, ramL, ramR, 'U12  AT28C64B-15PU (socket)')
        mL = [40, 39, 38, 37, 36, 35, 34, 33, 22, 23, 24, 25, 26, 27, 28, 29, 9, 13, 12, 32]
        mR = [1, 2, 3, 4, 5, 6, 7, 8, 14, 15, 16, 17, 18, 19, 20, 21, 10, 30, 11, 31]
        draw_ic(ax, 'U1', 30.0, 27.4, 3.3, mL, mR, 'U1  ATmega1284(P)-PU (socket)')
        y0 = 17.2
        draw_ic(ax, 'PS1', 2.6, y0, 2.4, [1], [3, 2], 'PS1  TSR 1-2450')
        draw_ic(ax, 'Q1', 10.0, y0, 1.6, [2], [3, 1], 'Q1  2N3904')
        draw_ic(ax, 'JP1', 15.6, y0, 2.4, [1, 3], [2], 'JP1  RDY select')
        draw_ic(ax, 'J2', 21.5, y0, 1.6, [1, 2, 3], [4, 5, 6], 'J2  FTDI (SSW-106 RA)')
        draw_ic(ax, 'J3', 27.3, y0, 2.4, [1, 3, 5], [2, 4, 6], 'J3  ISP')
        draw_ic(ax, 'JP2', 33.5, y0, 1.6, [1], [2], 'JP2  FTDI 5V')
        draw_ic(ax, 'SW1', 38.6, y0, 1.4, [1, 2], [3, 4], 'SW1  RELOAD')
        draw_ic(ax, 'X1', 33.5, y0 - 2.4, 2.4, [1, 7], [14, 8], 'X1  MXO45 16 MHz osc.')
        # two-terminal parts as a table
        rows = []
        for ref in sorted((r for r in PARTS if r[0] in 'RCD' or r.startswith('LED')), key=lambda r: (r.rstrip('0123456789'), int(''.join(c for c in r if c.isdigit())))):
            p = PARTS[ref]
            n1, n2 = PIN2NET.get((ref, 1), 'NC'), PIN2NET.get((ref, 2), 'NC')
            rows.append(f'{ref:5s} {p["value"]:9s} 1:{n1:9s} 2:{n2:9s} {p["desc"]}')
        ax.text(2.0, 12.6, 'Two-terminal parts (pin 1 = square pad / + / cathode for D1, LEDs: pin 1 = cathode):', fontsize=7.4, weight='bold')
        for k, t in enumerate(rows):
            c, r = divmod(k, 18)
            ax.text(2.0 + c * 20.0, 12.1 - r * 0.46, t, fontsize=6.6, family='monospace', va='top')
        pdf.savefig(fig); plt.close(fig)
    print('wrote', out)

if __name__ == '__main__':
    main()
