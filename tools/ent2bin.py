#!/usr/bin/env python3
# Copyright (c) 2026 by The Byte Attic B.V.
"""Convert a SOLOS/CUTER "ENter" listing into the EEPROM image for the card's AT28C64B (U12).

    python3 ent2bin.py targ.ent targ_28c64.bin            # 8 KB image for an AT28C64B / 27C64
    python3 ent2bin.py targ.ent targ_27c256.bin --size 32768   # same 8 KB block repeated 4x

EEPROM layout (8 KB block):
    0000 ...         program bytes, exactly as they go into Sol memory (offset 0 = load address)
    1FF0  'S','O','L','1'   magic
    1FF4  load address      (little-endian word)
    1FF6  length in bytes   (little-endian word, <= 1FF0)
    1FF8  16-bit byte sum of the program bytes (little-endian word)
    1FFA  name, 6 ASCII bytes (padded with spaces)
Unused bytes are FF.  On a 27C128/27C256/27C512 the card's pull-ups hold the extra address pins high,
so the block is replicated to fill the device and the top copy is the one that gets read.

For TARGET (Processor Technology GAMEPAC 1, S. Dompier, v2.4) the game's own checksum (routine at
0D1F: sum over 0000-0E14 compared with the word at 0E16) is re-computed, so a typing error in the
listing is caught before the EEPROM is programmed.
"""
import re, sys, argparse

BLOCK = 0x2000
HDR = 0x1FF0

def parse(fn):
    """One program block: an optional 'EN aaaa' line, then 'aaaa: b b b ...' lines.  Bytes are one or two hex
    digits separated by blanks; a '/' ends the listing (the rest of that line is ignored, and a data line
    after it is an error).  Anything else on a data line is an error, so a stray character cannot silently
    drop or add a byte."""
    data = {}
    load = None
    ended = False
    for n, line in enumerate(open(fn), 1):
        s = line.strip()
        m = re.match(r'EN\s+([0-9A-Fa-f]{1,4})\s*$', s, re.I)
        if m:
            if load is not None:
                raise SystemExit(f'line {n}: second EN line; one program block per listing')
            load = int(m.group(1), 16); continue
        m = re.match(r'([0-9A-Fa-f]{4}):(.*)', s)
        if not m:
            if s:
                raise SystemExit(f'line {n}: not understood: {s[:40]!r}')
            continue
        if ended:
            raise SystemExit(f'line {n}: data after the "/" that ends the listing')
        ended = '/' in m.group(2)
        a = int(m.group(1), 16)
        for i, tok in enumerate(m.group(2).split('/')[0].split()):
            if not re.fullmatch(r'[0-9A-Fa-f]{1,2}', tok):
                raise SystemExit(f'line {n}: {tok!r} is not a hex byte')
            if a + i in data:
                raise SystemExit(f'line {n}: address {a + i:04X} given twice')
            data[a + i] = int(tok, 16)
    if not data:
        raise SystemExit('no data lines found')
    lo, hi = min(data), max(data)
    missing = [a for a in range(lo, hi + 1) if a not in data]
    if missing:
        raise SystemExit(f'listing has gaps, first missing byte at {missing[0]:04X}')
    if load is not None and load != lo:
        raise SystemExit(f'EN address {load:04X} does not match first data address {lo:04X}')
    return lo, bytes(data[a] for a in range(lo, hi + 1))

def target_checksum(img):
    """The 8080 loop at 0D3F: D += m; E = ~((m ^ E) - E) - E, over 0000..0E14."""
    d = e = 0
    for a in range(0x0000, 0x0E15):
        m = img[a]
        d = (d + m) & 0xFF
        e = ((~(((m ^ e) - e) & 0xFF)) - e) & 0xFF
    return d, e

def build(base, img, name):
    if len(img) > HDR:
        raise SystemExit(f'program is {len(img)} bytes; at most {HDR} fit in front of the header')
    if base + len(img) > 0x8000:
        raise SystemExit(f'program ends at {base + len(img) - 1:04X}; the loader only fills 0000-7FFF')
    blk = bytearray(b'\xff' * BLOCK)
    blk[:len(img)] = img
    s = sum(img) & 0xFFFF
    if len(name) > 6:
        raise SystemExit(f'--name {name!r} is longer than 6 characters')
    nm = (name.upper().encode('ascii') + b'      ')[:6]
    blk[HDR:HDR + 16] = (b'SOL1' + base.to_bytes(2, 'little') + len(img).to_bytes(2, 'little') +
                         s.to_bytes(2, 'little') + nm)
    return bytes(blk), s

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('listing'); ap.add_argument('out')
    ap.add_argument('--size', type=int, default=BLOCK, help='device size in bytes (8192, 16384, 32768, 65536)')
    ap.add_argument('--name', default='TARGET')
    a = ap.parse_args()
    base, img = parse(a.listing)
    print(f'program {base:04X}-{base + len(img) - 1:04X}, {len(img)} bytes')
    if base == 0 and len(img) > 0x0E19 and img[0x0E18:0x0E1A] == b'\x23\x7e':
        d, e = target_checksum(img)
        ok = (d, e) == (img[0x0E17], img[0x0E16])
        print(f'TARGET checksum: computed {d:02X}{e:02X}, stored {img[0x0E17]:02X}{img[0x0E16]:02X} -> {"OK" if ok else "MISMATCH"}')
        if not ok:
            raise SystemExit('checksum mismatch: the listing has a typing error')
    blk, s = build(base, img, a.name)
    if a.size <= 0 or a.size % BLOCK:
        raise SystemExit('--size must be a multiple of 8192')
    open(a.out, 'wb').write(blk * (a.size // BLOCK))
    print(f'sum16 {s:04X}; wrote {a.out} ({a.size} bytes)')

if __name__ == '__main__':
    main()
