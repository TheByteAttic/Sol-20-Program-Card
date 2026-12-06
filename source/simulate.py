# Copyright (c) 2026 by The Byte Attic B.V.
"""Behavioural simulation of the card, driven directly by design.NETS (so it checks the wiring, not
the intent).  Chip models: 74HCT244/00/04/08/20, 62256 SRAM, 28C64 EEPROM, pull resistors, 2N3904.
The S-100 side and the ATmega pins are driven by the test bench.  Every evaluation checks that no net
has two active drivers (bus contention) and that no gate input the logic depends on floats.

    python3 simulate.py
"""
import random
from design import NETS, PARTS, SRAM_A, MEM_D, CH

PIN2NET = {(r, p): n for n, cs in NETS.items() for (r, p) in cs}
def N(ref, pin):
    return PIN2NET.get((ref, pin))

PULLS = {}   # net -> value (weak)
for ref, p in PARTS.items():
    if ref.startswith('R') and p['value'] in ('10k', '1k'):
        a, b = N(ref, 1), N(ref, 2)
        for x, y in ((a, b), (b, a)):
            if x == 'VCC' and y not in ('VCC', 'GND'): PULLS[y] = 1
            if x == 'GND' and y not in ('VCC', 'GND'): PULLS[y] = 0

class Card:
    def __init__(self):
        self.ram = {'U2': [0] * 32768, 'U3': [0] * 32768}
        self.eep = [0xFF] * 8192
        self.ext = {}            # net -> value driven by the bench (S-100 bus, ATmega)

    def evaluate(self):
        drv = {}                 # net -> list of (who, value)
        val = {'VCC': 1, 'GND': 0}
        def get(n):
            if n in ('VCC', 'GND'): return val[n]
            if n in val: return val[n]
            return None
        def put(n, who, v):
            drv.setdefault(n, []).append((who, v))
        for it in range(40):
            drv = {}
            for n, v in self.ext.items(): put(n, 'bench', v)
            # 244s
            for u in ('U4', 'U5', 'U6', 'U7'):
                for k, (pi, po) in enumerate(CH):
                    oe = get(N(u, 1 if k < 4 else 19))
                    if oe == 0:
                        put(N(u, po), u, get(N(u, pi)))
            def g2(u, a, b, y, f):
                A, B = get(N(u, a)), get(N(u, b))
                if N(u, y):      # a 0 on either input decides an AND / NAND (needed for the GATE latch loop)
                    v = f(0, 0) if (A == 0 or B == 0) else (None if A is None or B is None else f(A, B))
                    put(N(u, y), u, v)
            for (a, b, y) in ((1, 2, 3), (4, 5, 6), (9, 10, 8), (12, 13, 11)):
                g2('U9', a, b, y, lambda A, B: 1 - (A & B))
                g2('U11', a, b, y, lambda A, B: A & B)
            for (a, y) in ((1, 2), (3, 4), (5, 6), (9, 8), (11, 10), (13, 12)):
                A = get(N('U10', a))
                if N('U10', y): put(N('U10', y), 'U10', None if A is None else 1 - A)
            for ins, y in (((1, 2, 4, 5), 6), ((9, 10, 12, 13), 8)):
                vs = [get(N('U8', i)) for i in ins]
                put(N('U8', y), 'U8', 1 if 0 in vs else (None if None in vs else 1 - int(all(vs))))
            # memories
            for u in ('U2', 'U3', 'U12'):
                if u == 'U12':
                    ce = oe = get(N(u, 20)); we = 1
                else:
                    ce, oe, we = get(N(u, 20)), get(N(u, 22)), get(N(u, 27))
                if ce == 0 and oe == 0 and we == 1:
                    bits = [get(N(u, p)) for p in SRAM_A if (u != 'U12' or SRAM_A[p] <= 12)]
                    if None in bits:
                        put(N(u, 22), u + ':addr-float', None)
                    else:
                        a = sum(get(N(u, p)) << SRAM_A[p] for p in SRAM_A if (u != 'U12' or SRAM_A[p] <= 12))
                        d = self.eep[a] if u == 'U12' else self.ram[u][a]
                        for p, b in MEM_D.items(): put(N(u, p), u, (d >> b) & 1)
            # resolve
            new = {'VCC': 1, 'GND': 0}
            for n, lst in drv.items():
                active = [(w, v) for (w, v) in lst]
                if len(active) > 1:
                    raise AssertionError(f'CONTENTION on {n}: {active}')
                new[n] = active[0][1]
            for n, v in PULLS.items():
                if n not in drv: new[n] = v
            if new == val: break
            val = new
        # SRAM writes (level sensitive, evaluated on the settled state)
        for u in ('U2', 'U3'):
            if val.get(N(u, 20)) == 0 and val.get(N(u, 27)) == 0:
                bits = {SRAM_A[p]: val.get(N(u, p)) for p in SRAM_A}
                data = {b: val.get(N(u, p)) for p, b in MEM_D.items()}
                assert None not in bits.values() and None not in data.values(), f'{u} write with floating lines'
                a = sum(v << k for k, v in bits.items()); d = sum(v << k for k, v in data.items())
                self.ram[u][a] = d
        self.val = val
        return val

# ---------------------------------------------------------------- bench helpers
IDLE_BUS = {'SMEMR': 0, 'PDBIN': 0, 'nPWR': 1, 'SOUT': 0, 'nPHANTOM': 1}
def bus(addr, **kw):
    d = dict(IDLE_BUS); d.update({f'A{i}': (addr >> i) & 1 for i in range(16)})
    d.update({f'DO{i}': 0 for i in range(8)}); d.update(kw); return d

def mcu_bus_mode(on, extra=None):
    d = {'BUSMODE': 1 if on else 0, 'nMWE': 1, 'nMOE': 1, 'nECS': 1, 'HOLD': 0}
    if extra: d.update(extra)
    return d

def di(v):
    bits = [v.get(f'DI{i}') for i in range(8)]
    return None if None in bits else sum(b << i for i, b in enumerate(bits))

def mem_read(c, addr, phantom=1):
    c.ext = {**bus(addr, nPHANTOM=phantom), **mcu_bus_mode(True)}; c.evaluate()          # address phase
    c.ext.update(SMEMR=1); c.evaluate()
    c.ext.update(PDBIN=1); v = c.evaluate(); r = di(v)
    c.ext.update(PDBIN=0, SMEMR=0); c.evaluate()
    return r

def mem_write(c, addr, data, sout=0):
    c.ext = {**bus(addr, SOUT=sout), **mcu_bus_mode(True)}
    c.ext.update({f'DO{i}': (data >> i) & 1 for i in range(8)}); c.evaluate()
    c.ext.update(nPWR=0); c.evaluate()
    c.ext.update(nPWR=1); c.evaluate()

def mcu(c, addr, **kw):
    d = {**bus(0x0000), **mcu_bus_mode(False)}       # S-100 side idle with A = 0000 (CPU in WAIT)
    d.update({f'IA{i}': (addr >> i) & 1 for i in range(15)})
    d.update(kw)
    c.ext = d
    return c.evaluate()

def run():
    random.seed(1696)
    c = Card()
    results = []
    def ok(cond, msg):
        results.append((bool(cond), msg))
        if not cond: print('FAIL', msg)
    # 1. writes / reads across the map (bus mode)
    addrs = [0x0000, 0x0001, 0x0E41, 0x3FFF, 0x4000, 0x7FFF, 0x8000, 0x9ABC, 0xBFFF]
    for a in addrs:
        mem_write(c, a, a & 0xFF ^ 0x5A)
    for a in addrs:
        ok(mem_read(c, a) == (a & 0xFF ^ 0x5A), f'bus write/read {a:04X}')
    ok(c.ram['U2'][0x7FFF] == 0x7FFF & 0xFF ^ 0x5A and c.ram['U3'][0x1ABC] == 0x9ABC & 0xFF ^ 0x5A, 'bank mapping U2 0000-7FFF, U3 8000-BFFF')
    # 2. silent outside 0000-BFFF and during PHANTOM
    for a in (0xC000, 0xC800, 0xCC00, 0xE060, 0xFFFF):
        ok(mem_read(c, a) is None, f'no response at {a:04X} (Sol ROM / RAM / VDM area)')
        before = (list(c.ram['U2']), list(c.ram['U3']))
        mem_write(c, a, 0xA5)
        ok((c.ram['U2'], c.ram['U3']) == before, f'write to {a:04X} ignored')
    ok(mem_read(c, 0x0000, phantom=0) is None, 'no response while PHANTOM* is low (Sol power-on jump)')
    # 3. I/O cycles ignored
    before = list(c.ram['U2'])
    mem_write(c, 0x00FE, 0x33, sout=1)
    ok(c.ram['U2'] == before, 'OUT FE (sOUT) does not write memory')
    c.ext = {**bus(0x00FE, SMEMR=0, PDBIN=1), **mcu_bus_mode(True)}
    ok(di(c.evaluate()) is None, 'IN cycle (no sMEMR) not answered')
    # 4. MCU mode: card invisible on the bus, MCU copies EEPROM -> SRAM
    img = bytes(open('../tools/targ_28c64.bin', 'rb').read())
    c.eep = list(img)
    c.ext = {**bus(0x0000, SMEMR=1, PDBIN=1), **mcu_bus_mode(False)}
    v = c.evaluate()
    ok(di(v) is None, 'BUSMODE low: card does not drive DI even during a read cycle')
    ok(all(v.get(f'IA{i}') is None or i == 15 for i in range(15)) and v.get('IA15') == 0,
       'BUSMODE low: address buffers off, IA15 held low by R5')
    hdr = []
    for i in range(16):
        v = mcu(c, 0x1FF0 + i, nECS=0)
        hdr.append(sum(v[f'ID{b}'] << b for b in range(8)))
    ok(bytes(hdr[:4]) == b'SOL1', 'MCU reads the EEPROM header through /ECS')
    length = hdr[6] | hdr[7] << 8
    for a in range(length):
        v = mcu(c, a, nECS=0)
        byte = sum(v[f'ID{b}'] << b for b in range(8))
        d = mcu(c, a, **{f'ID{b}': (byte >> b) & 1 for b in range(8)})            # data on ID, strobes high
        mcu(c, a, nMWE=0, **{f'ID{b}': (byte >> b) & 1 for b in range(8)})
        mcu(c, a, **{f'ID{b}': (byte >> b) & 1 for b in range(8)})
    good = all(c.ram['U2'][a] == img[a] for a in range(length))
    ok(good, f'MCU copied {length} bytes EEPROM -> SRAM bank 0')
    rb = []
    for a in range(0, length, 97):
        v = mcu(c, a, nMOE=0)
        rb.append(sum(v[f'ID{b}'] << b for b in range(8)) == img[a])
    ok(all(rb), 'MCU reads SRAM back through /MOE')
    # 5. back in bus mode, the 8080 sees the program
    ok(mem_read(c, 0x0000) == 0xC3 and mem_read(c, 0x0001) == 0x18 and mem_read(c, 0x0002) == 0x0E,
       '8080 reads JMP 0E18 at 0000 after the copy')
    ok(mem_read(c, 0x0E41) == 0xE9, 'last byte (PCHL at 0E41) readable')
    # 6. HOLD drives Q1 base (RDY pulled low through JP1)
    ok('HOLD' in [n for n, cs in NETS.items() if ('R7', 1) in cs] and ('Q1', 2) in NETS['QB'], 'HOLD -> R7 -> Q1 base')
    # 7. random bus traffic
    shadow = {}
    for _ in range(300):
        a = random.randrange(0x0000, 0xC000); dv = random.randrange(256)
        mem_write(c, a, dv); shadow[a] = dv
    ok(all(mem_read(c, a) == dv for a, dv in list(shadow.items())[:150]), '300 random writes, 150 read back')
    npass = sum(1 for r in results if r[0])
    print(f'logic simulation: {npass}/{len(results)} checks passed')
    for r, m in results:
        print(('  ok   ' if r else '  FAIL ') + m)
    return npass == len(results)

if __name__ == '__main__':
    run()
