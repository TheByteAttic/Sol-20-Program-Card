# Copyright (c) 2026 by The Byte Attic B.V.
"""Gerber (RS-274X), Excellon drill, and KiCad .kicad_pcb export from layout_<variant>.json."""
import json, math, os, sys, zipfile
import numpy as np
from matplotlib.textpath import TextPath
from matplotlib.font_manager import FontProperties
from design import PARTS, part_pose, NETS, NPTH
VIA_D, VIA_DRILL = 1.5, 0.8

SILK_W = 0.20          # silkscreen line width (JLCPCB minimum 0.153 mm)
TEXT_W = 0.20          # outline stroke added around filled glyphs
MASK_EXP = 0.05
SILK_PAD_CLEAR = 0.15  # silkscreen to solder-mask opening
FONT = FontProperties(family='DejaVu Sans', weight='bold')            # titles and IC labels (>= 1.6 mm)
FONT_SMALL = FontProperties(family='DejaVu Sans', weight='normal')    # smaller text: open counters, no blobs
SMALL_H, TEXT_W_SMALL = 1.6, 0.16

# ----------------------------------------------------------------- text as filled glyphs
def _glyph(ch, h):
    tp = TextPath((0, 0), ch, size=h * 1.4, prop=FONT if h >= SMALL_H else FONT_SMALL)
    polys = [[tuple(p) for p in q] for q in tp.to_polygons() if len(q) >= 3]
    return polys

def _contains(outer, pt):
    x, y = pt; inside = False
    for (x1, y1), (x2, y2) in zip(outer, outer[1:] + outer[:1]):
        if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1):
            inside = not inside
    return inside

def text_glyphs(s, x, y, h=1.0, mirror=False, rot=0, tracking=None):
    """Text s centred at (x, y), cap height ~h, as a list of glyphs; each glyph is
    (outer_polygon, [hole_polygons]).  Characters are laid out one by one with extra
    tracking so neighbouring letters keep a printable gap."""
    if tracking is None:       # outline stroke of both neighbours + a printable gap
        tracking = (TEXT_W if h >= SMALL_H else TEXT_W_SMALL) + max(0.15, 0.04 * h)
    glyphs = []; cursor = 0.0
    for ch in s:
        if ch == ' ':
            cursor += 0.45 * h; continue
        polys = _glyph(ch, h)
        xs = [p[0] for q in polys for p in q]
        if not xs:
            continue
        x0, x1 = min(xs), max(xs)
        shifted = [[(px - x0 + cursor, py) for (px, py) in q] for q in polys]
        # classify contours: a contour inside another one of the same glyph is a hole
        outers, holes = [], {}
        for i, q in enumerate(shifted):
            parents = [j for j, r in enumerate(shifted) if j != i and _contains(r, q[0])]
            if len(parents) % 2 == 1:
                holes.setdefault(max(parents, key=lambda j: -len(shifted[j])), []).append(q)
            else:
                outers.append(i)
        for i in outers:
            glyphs.append((shifted[i], holes.get(i, [])))
        cursor += (x1 - x0) + tracking
    if not glyphs:
        return []
    xs = [p[0] for g in glyphs for p in g[0]]; ys = [p[1] for g in glyphs for p in g[0]]
    cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    a = math.radians(rot)
    def tf(q):
        out = []
        for (px, py) in q:
            px, py = px - cx, py - cy
            if mirror:
                px = -px
            out.append((x + px * math.cos(a) - py * math.sin(a), y + px * math.sin(a) + py * math.cos(a)))
        return out
    return [(tf(o), [tf(hh) for hh in hs]) for (o, hs) in glyphs]

def text_strokes(s, x, y, h=1.0, mirror=False, rot=0):
    """Outline polylines of the text (kept for callers that only need the outline)."""
    out = []
    for o, hs in text_glyphs(s, x, y, h, mirror, rot):
        out.append(o + [o[0]])
        for hh in hs:
            out.append(hh + [hh[0]])
    return out

def _bbox(pts, grow=0.0):
    xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
    return (min(xs) - grow, min(ys) - grow, max(xs) + grow, max(ys) + grow)

def _boxes_overlap(a, b):
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]

# ----------------------------------------------------------------- silkscreen content
class SilkPlacer:
    """Collision-aware placement of silkscreen text: a label must not touch a solder-mask
    opening (pads, both sides for through-hole), another part's body outline, another
    label, or the board edge on its layer."""
    def __init__(self, d):
        from board import point_in_poly
        self.pip = point_in_poly
        self.outline = d['outline']
        self.keep = {'top': [], 'bot': []}       # (bbox, tag)
        for p in d['pads']:
            if p['shape'] == 'smd':
                hw, hh = p['size'][0] / 2, p['size'][1] / 2; layers = p['layers']
            else:
                hw = hh = p['size'] / 2; layers = ('top', 'bot')
            g = MASK_EXP + SILK_PAD_CLEAR
            for L in layers:
                self.keep[L].append(((p['x'] - hw - g, p['y'] - hh - g, p['x'] + hw + g, p['y'] + hh + g), 'pad:' + p['ref']))
        for vv in d['vias']:
            if vv.get('stitch'): continue        # pour.py puts stitching vias clear of the finished silkscreen
            r = vv.get('d', VIA_D) / 2 + SILK_PAD_CLEAR
            for L in ('top', 'bot'):
                self.keep[L].append(((vv['x'] - r, vv['y'] - r, vv['x'] + r, vv['y'] + r), 'via'))
        self.texts = {'top': [], 'bot': []}
        self.warnings = []
    def add_lines(self, layer, pl, w, tag):
        for (x1, y1), (x2, y2) in zip(pl, pl[1:]):
            self.keep[layer].append(((min(x1, x2) - w / 2, min(y1, y2) - w / 2, max(x1, x2) + w / 2, max(y1, y2) + w / 2), tag))
    def add_body(self, layer, box, ref):
        self.keep[layer].append((box, 'body:' + ref))
    def inside(self, box, margin=0.35):
        x0, y0, x1, y1 = box
        for (x, y) in ((x0 - margin, y0 - margin), (x1 + margin, y0 - margin), (x1 + margin, y1 + margin), (x0 - margin, y1 + margin),
                       ((x0 + x1) / 2, y0 - margin), ((x0 + x1) / 2, y1 + margin)):
            if not self.pip(x, y, self.outline):
                return False
        return True
    def conflicts(self, layer, box, own=None):
        out = []
        for b, tag in self.keep[layer]:
            if tag == 'body:' + str(own):
                continue
            if _boxes_overlap(box, b):
                out.append(tag)
        for b, tag in self.texts[layer]:
            if _boxes_overlap(box, b):
                out.append('text:' + tag)
        if not self.inside(box):
            out.append('edge')
        return out
    def place(self, layer, s, candidates, h, mirror, own=None, gap=0.12, strict=False):
        """candidates: list of (x, y, rot).  Returns glyphs of the first collision-free
        candidate (or the least-conflicting one, with a warning)."""
        best = None
        for (x, y, rot) in candidates:
            gl = text_glyphs(s, x, y, h, mirror, rot)
            box = _bbox([p for g in gl for p in g[0]], TEXT_W / 2 + gap)
            c = self.conflicts(layer, box, own)
            hard = list(c)                               # vias are hard keep-outs for text too
            score = 100 * len(hard) + len(c)
            if score == 0:
                best = (0, gl, box, c, hard); break
            if best is None or score < best[0]:
                best = (score, gl, box, c, hard)
        n, gl, box, c, hard = best
        if hard and strict:
            return None
        if hard:
            self.warnings.append(f'{layer} "{s}": no clean position, conflicts {hard}')
        self.texts[layer].append((box, s))
        return gl

def _seg_rect_interval(p, q, r):
    """Parameter interval [t0, t1] of segment p->q inside axis-aligned rect r, or None."""
    (x1, y1), (x2, y2) = p, q
    t0, t1 = 0.0, 1.0
    for (pp, qq) in ((-(x2 - x1), x1 - r[0]), (x2 - x1, r[2] - x1), (-(y2 - y1), y1 - r[1]), (y2 - y1, r[3] - y1)):
        if abs(pp) < 1e-12:
            if qq < 0: return None
            continue
        t = qq / pp
        if pp < 0:
            t0 = max(t0, t)
        else:
            t1 = min(t1, t)
        if t0 > t1: return None
    return (t0, t1)

def clip_polyline(pl, rects, min_len=0.25):
    """Remove the parts of polyline pl that fall inside any of the rects."""
    out = []; cur = []
    for p, q in zip(pl, pl[1:]):
        L = math.hypot(q[0] - p[0], q[1] - p[1])
        if L < 1e-9: continue
        ivals = sorted(i for i in (_seg_rect_interval(p, q, r) for r in rects) if i)
        merged = []
        for a, b in ivals:
            if merged and a <= merged[-1][1]:
                merged[-1] = (merged[-1][0], max(merged[-1][1], b))
            else:
                merged.append((a, b))
        t = 0.0
        pieces = []
        for a, b in merged:
            if a > t: pieces.append((t, a))
            t = max(t, b)
        if t < 1.0: pieces.append((t, 1.0))
        for a, b in pieces:
            pa = (p[0] + (q[0] - p[0]) * a, p[1] + (q[1] - p[1]) * a)
            pb = (p[0] + (q[0] - p[0]) * b, p[1] + (q[1] - p[1]) * b)
            if cur and abs(cur[-1][0] - pa[0]) < 1e-9 and abs(cur[-1][1] - pa[1]) < 1e-9:
                cur.append(pb)
            else:
                if len(cur) > 1: out.append(cur)
                cur = [pa, pb]
    if len(cur) > 1: out.append(cur)
    # drop slivers
    keep = []
    for c in out:
        if sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(c, c[1:])) >= min_len:
            keep.append(c)
    return keep

def place_beside(sp, layer, s, ref, x, y, w, h, mirror, v):
    """Label a passive: candidates are the four sides of the body (label parallel to the
    body's long axis first), at 1.0 mm then 0.8 mm cap height, then a ring of nearby spots."""
    # first choice: inside the body outline, along its long axis (period style: legend on the part outline)
    for lab_h in (1.3, 1.15, 1.0, 0.9):
        gl = text_glyphs(s, 0, 0, lab_h)
        bx = _bbox([p for g in gl for p in g[0]])
        tw, th = bx[2] - bx[0] + 2 * TEXT_W, bx[3] - bx[1] + 2 * TEXT_W
        rot = 0 if w >= h else 90
        L, Wd = (w, h) if rot == 0 else (h, w)
        if tw <= L - 0.6 and th <= Wd - 0.5:          # inside the outline (pad clearance checked below)
            g2 = sp.place(layer, s, [(x, y, rot)], lab_h, mirror, own=ref, strict=True)
            if g2 is not None:
                return g2
    for lab_h in (1.3, 1.1):
        gl = text_glyphs(s, 0, 0, lab_h)
        bx = _bbox([p for g in gl for p in g[0]])
        tw, th = bx[2] - bx[0], bx[3] - bx[1]
        o = 0.5 + TEXT_W
        below = (x, y - h / 2 - o - th / 2, 0); above = (x, y + h / 2 + o + th / 2, 0)
        left = (x - w / 2 - o - tw / 2, y, 0); right = (x + w / 2 + o + tw / 2, y, 0)
        rleft = (x - w / 2 - o - th / 2, y, 90); rright = (x + w / 2 + o + th / 2, y, 90)
        rbelow = (x, y - h / 2 - o - tw / 2, 90); rabove = (x, y + h / 2 + o + tw / 2, 90)
        if w >= h:
            cands = [below, above, left, right, rleft, rright, rbelow, rabove]
        else:
            cands = [rleft, rright, below, above, left, right, rbelow, rabove]
        if v == 'L':
            cands[0], cands[1] = cands[1], cands[0]
        ring = []
        for r in (2.4, 3.0, 3.6):
            for k in range(12):
                a = 2 * math.pi * k / 12
                ring.append((x + r * math.cos(a), y + r * math.sin(a), 0))
        cands += ring
        gl = sp.place(layer, s, cands, lab_h, mirror, own=ref, strict=True)
        if gl is not None:
            return gl
    return sp.place(layer, s, cands, 1.0, mirror, own=ref)

def _is_finger(ref):
    return ref.startswith('P') and ref[1:].isdigit()

def silk_items(d):
    """Return {'top': [item], 'bot': [item]} with item = ('line', polyline, width) or
    ('fill', outer, holes, stroke_width)."""
    if '_silk_items' in d:
        return d['_silk_items']
    items = {'top': [], 'bot': []}
    sp = SilkPlacer(d)
    def add(layer, pl, w=SILK_W):
        items[layer].append(('line', pl, w))
    def add_text(layer, glyphs):
        if not glyphs: return
        bx = _bbox([p for o, hs in glyphs for p in o])
        tw = TEXT_W if min(bx[2] - bx[0], bx[3] - bx[1]) >= SMALL_H * 0.98 else TEXT_W_SMALL
        for o, hs in glyphs:
            items[layer].append(('fill', o, hs, tw))
    def rect(x0, y0, x1, y1):
        return [(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)]
    def circle(cx, cy, r, n=24, a0=0.0, a1=2 * math.pi):
        return [(cx + r * math.cos(t), cy + r * math.sin(t)) for t in np.linspace(a0, a1, n)]
    bodies = {}
    for ref, p in PARTS.items():
        if _is_finger(ref): continue
        x, y, rot = part_pose(ref)
        w, h = p['body']
        bodies[ref] = (x, y, w, h)
        sp.add_body('top', (x - w / 2, y - h / 2, x + w / 2, y + h / 2), ref)
    pending = []
    pads_of = {}
    for t in d['pads']:
        pads_of.setdefault(t['ref'], []).append(t)
    for ref, (x, y, w, h) in bodies.items():
        p = PARTS[ref]
        x0, y0, x1, y1 = x - w / 2, y - h / 2, x + w / 2, y + h / 2
        if ref.startswith('U'):
            add('top', rect(x0, y0, x1, y1))
            if w >= h:
                add('top', circle(x0, y, 1.0, 13, -math.pi / 2, math.pi / 2))      # DIP notch, left end
            else:
                add('top', circle(x, y1, 1.0, 13, math.pi, 2 * math.pi))           # DIP notch, top end
            label = f'{ref}  {p["value"]}'
            if w >= h:     # centred between the notch and the right end, with equal margins
                lo, hi = x0 + 1.0 + 0.7, x1 - 0.7
                xc = (lo + hi) / 2
                cands = [(xc + dx, y + dy, 0) for dy in (0, 0.6, -0.6, 1.2, -1.2) for dx in (0, 1.27, -1.27, 2.54, -2.54, 3.81, -3.81)]
            else:
                lo, hi = y0 + 0.7, y1 - 1.0 - 0.7
                cands = [(x + dx, y + dy, 90) for dx in (0, 0.6, -0.6, 1.2, -1.2) for dy in (0, 2.54, -2.54, 5.08, -5.08, 7.62, -7.62)]
            gl = None
            for th in ((1.9, 1.7, 1.5) if min(w, h) > 10 else (1.5, 1.4, 1.3, 1.2, 1.1, 1.0)):
                bx = _bbox([q for g in text_glyphs(label, 0, 0, th) for q in g[0]])
                tw_ = bx[2] - bx[0] + TEXT_W
                if tw_ > hi - lo: continue          # must fit inside with the margins
                cc = [c for c in cands if c[0] - tw_ / 2 >= lo - 0.01 and c[0] + tw_ / 2 <= hi + 0.01] if w >= h else \
                     [c for c in cands if c[1] - tw_ / 2 >= lo - 0.01 and c[1] + tw_ / 2 <= hi + 0.01]
                gl = sp.place('top', label, cc, th, False, own=ref, strict=True) if cc else None
                if gl is not None: break
            if gl is None:
                gl = sp.place('top', f'{ref}  {p["value"]}', cands, 1.2, False, own=ref)
            add_text('top', gl)
            continue
        if ref == 'PS1':
            add('top', rect(x0, y0, x1, y1))
            add_text('top', sp.place('top', 'PS1 TSR 1-2450', [(x, y1 + 1.6, 0), (x, y0 - 1.6, 0)], 1.0, False, own=ref))
            pin = {t['pin']: t for t in pads_of[ref]}
            add('top', [(x0, y0 + 0.55), (x1, y0 + 0.55)])                     # front face of the module (dot, pin numbers)
            add_text('top', sp.place('top', 'IN', [(pin[1]['x'] - 0.6, pin[1]['y'] + 2.7, 0)], 1.0, False, own=ref, strict=True) or [])
            add_text('top', sp.place('top', 'OUT', [(pin[3]['x'] + 0.9, pin[3]['y'] + 2.7, 0)], 1.0, False, own=ref, strict=True) or [])
            add_text('top', sp.place('top', 'FRONT', [(x + ddx, y0 - 1.25 + ddy, 0) for ddy in (0, -0.4) for ddx in (1.3, 2.5, 3.5, -3.0)], 0.9, False, gap=0.15, strict=True) or [])
            continue
        if ref in ('C14', 'C15', 'LED1', 'LED2'):
            r = w / 2
            add('top', circle(x, y, r, 40))
            p1 = next(t for t in pads_of[ref] if t['pin'] == 1)
            if ref.startswith('C'):
                add_text('top', sp.place('top', '+', [(p1['x'] + 1.9, p1['y'], 0), (p1['x'] - 1.9, p1['y'], 0)], 1.0, False, own=ref))
            else:   # LED: flat on the cathode (pin 1) side
                add('top', [(x - r * 0.7, y - r * 0.72), (x - r * 0.7, y + r * 0.72)])
        elif ref == 'Q1':
            r = 2.75; yf = y - 1.55                                         # TO-92: round back, flat front (-y)
            a0 = math.asin((yf - y) / r)
            add('top', circle(x, y, r, 40, a0, math.pi - a0) + [(x - r * math.cos(a0), yf), (x + r * math.cos(a0), yf)])
        elif ref == 'D1':
            add('top', rect(x0, y0, x1, y1))
            add('top', [(x0, y1 - 0.8), (x1, y1 - 0.8)], 0.35)                       # cathode band (pin 1, upper)
        elif ref == 'X1':        # can outline with the pin-1 corner cut, and a pin-1 dot outside the can
            c = 1.6
            add('top', [(x0 + c, y1), (x1, y1), (x1, y0), (x0, y0), (x0, y1 - c), (x0 + c, y1)])
            add('top', circle(x0 - 1.0, y1 - 0.2, 0.35, 16) , 0.35)
        else:
            add('top', rect(x0, y0, x1, y1))
        if ref.startswith('J') or ref.startswith('JP'):
            p1 = next(t for t in pads_of[ref] if t['pin'] == 1)
        pending.append((ref, x, y, w, h))
    # functional legends
    def legend(s, cands, h=1.0):
        gl = sp.place('top', s, cands, h, False, gap=0.2)
        add_text('top', gl)
    sx, sy = PARTS['SW1']['x'], PARTS['SW1']['y']
    legend('RELOAD', [(sx, sy - 5.3 + ddy, 0) for ddy in (0, -0.3)], 1.3)
    legend('LOADED', [(PARTS['LED1']['x'] + 0.6, PARTS['LED1']['y'] - 4.6, 0)], 1.2)
    legend('HOLD', [(PARTS['LED2']['x'] + 0.6, PARTS['LED2']['y'] - 4.6, 0)], 1.2)
    legend('FTDI 5V', [(PARTS['JP2']['x'] + ddx, PARTS['JP2']['y'] + ddy, 0) for ddy in (-3.2, -3.6, 3.0) for ddx in (0, 1.27, -1.27, 2.54)], 1.1)
    from design import J2_ROW
    jx2, jy2 = PARTS['J2']['x'], J2_ROW          # J2 pin row: name the two end pins below them
    legend('GND', [(jx2 - 6.35 + ddx, jy2 - 2.3 + ddy, 0) for ddx in (0, -0.4, 0.4, -0.8, -1.2, -1.6) for ddy in (0, -0.3, 0.3)], 1.0)
    legend('DTR', [(jx2 + 6.35 + ddx, jy2 - 2.3 + ddy, 0) for ddy in (0, -0.3, 0.3) for ddx in (0, 0.4, -0.4)], 1.0)
    jx, jy = PARTS['JP1']['x'], PARTS['JP1']['y']
    legend('XRDY', [(jx - 2.54 + ddx, jy + ddy, 0) for ddy in (-2.9, 2.9, -2.5) for ddx in (0, -1.27, 1.27, -2.54, -3.81)], 1.0)
    legend('PRDY', [(jx + 2.54 + ddx, jy + ddy, 0) for ddy in (2.9, -2.9, 3.3) for ddx in (0, 1.27, -1.27, 2.54, -2.54)], 1.0)
    from design import EXT
    legend('PIN 1', [(PARTS['P1']['x'] - 3.6, 2.4 - EXT, 0)], 1.2)
    legend('50', [(PARTS['P50']['x'] + 3.4, 2.4 - EXT, 0)], 1.2)
    # title block (component side, empty lower-left area) and the copyright line along the top edge
    tx = 26.0
    legend('SOL-20', [(tx + ddx, 60.5 + ddy, 0) for ddy in (0, 0.5, -0.5, 1.0, -1.0) for ddx in (0, 1.5, -1.5, 3.0, -3.0)], 4.2)
    legend('PROGRAM CARD', [(tx + ddx, 53.0 + ddy, 0) for ddy in (0, 0.5, -0.5, 1.0, -1.0) for ddx in (0, 1.5, -1.5, 3.0, -3.0)], 3.0)
    legend('48K STATIC RAM + PROGRAM LOADER', [(tx + ddx, 47.0 + ddy, 0) for ddy in (0, 0.5, -0.5, 1.0, -1.0) for ddx in (0, 1.5, -1.5, 3.0, -3.0)], 1.45)
    legend('RAM 0000-BFFF   BOOT: EX 0000', [(tx + ddx, 43.6 + ddy, 0) for ddy in (0, 0.5, -0.5, 1.0, -1.0) for ddx in (0, 1.5, -1.5, 3.0, -3.0)], 1.45)
    legend('THE BYTE ATTIC', [(tx + ddx, 36.5 + ddy, 0) for ddy in (0, 0.5, -0.5, 1.0, -1.0) for ddx in (0, 1.5, -1.5, 3.0, -3.0)], 2.6)
    legend('REV B  2026', [(tx + ddx, 31.5 + ddy, 0) for ddy in (0, 0.5, -0.5, 1.0, -1.0) for ddx in (0, 1.5, -1.5, 3.0, -3.0)], 1.8)
    legend('Copyright (C) 2026 by The Byte Attic B.V. All rights reserved.',
           [(160.0, 124.4, 0), (165.0, 124.4, 0), (155.0, 124.4, 0)], 1.4)
    for ref, dy in (('LED1', -7.4), ('LED2', -9.1), ('SW1', -7.9)):
        q = PARTS[ref]
        add_text('top', sp.place('top', f'{ref} {q["value"]}', [(q['x'] + 0.6 + ddx, q['y'] + dy + ddy, 0) for ddy in (0, -0.4, 0.4) for ddx in (0, 1.0, -1.0, 2.0)], 1.0, False, gap=0.15))
    q = PARTS['Q1']            # below the flat face first, then to the right; never across its own outline
    add_text('top', sp.place('top', f'Q1 {q["value"]}', [(q['x'] + ddx, q['y'] - 3.4 + ddy, 0) for ddy in (0, -0.4, -0.8) for ddx in (0, 1.0, -1.0, 2.0, -2.0, 3.0)] +
                             [(q['x'] + 8.2 + ddx, q['y'] + ddy, 0) for ddy in (0, -0.6, 0.6) for ddx in (0, 0.8)], 1.3, False, gap=0.15))
    pending = [t for t in pending if t[0] not in ('LED1', 'LED2', 'SW1', 'Q1')]
    for (ref, x, y, w, h) in pending:
        val = PARTS[ref]['value']
        lab = ref if ref.startswith('JP') else f'{ref} {val}'.replace('|', '/')
        add_text('top', place_beside(sp, 'top', lab, ref, x, y, w, h, False, 'S'))
    # solder side: finger numbers and a small legend
    def blegend(s, cands, h=1.0):
        add_text('bot', sp.place('bot', s, cands, h, True, gap=0.2))
    blegend('51', [(PARTS['P51']['x'] - 3.0, 2.4, 0)], 1.2)
    blegend('100', [(PARTS['P100']['x'] + 3.8, 2.4, 0)], 1.2)
    blegend('SOL-20 PROGRAM CARD  REV B  - SOLDER SIDE', [(160.0, 124.4, 0), (165.0, 124.4, 0)], 1.4)
    # clip every silkscreen line against the solder-mask openings of its layer (pads + expansion + clearance)
    for L in ('top', 'bot'):
        g = SILK_W / 2 + 0.03
        rects = [(b[0] - g, b[1] - g, b[2] + g, b[3] + g) for (b, tag) in sp.keep[L] if tag.startswith('pad:')]
        rects += [(vv['x'] - 0.65, vv['y'] - 0.65, vv['x'] + 0.65, vv['y'] + 0.65) for vv in d['vias']]      # via holes (0.8 mm)
        clipped = []
        for it in items[L]:
            if it[0] != 'line':
                clipped.append(it); continue
            for pl in clip_polyline(it[1], rects):
                clipped.append(('line', pl, it[2]))
        items[L] = clipped
    for wmsg in sp.warnings:
        print('SILK WARNING:', wmsg)
    d['_silk_warnings'] = sp.warnings
    d['_silk_boxes'] = [(L, b, s) for L in ('top', 'bot') for (b, s) in sp.texts[L]]
    d['_silk_items'] = items
    return items

# ----------------------------------------------------------------- gerber writer
class Gerber:
    def __init__(self, fn, function, polarity='Positive'):
        self.f = open(fn, 'w')
        self.aps = {}
        self.body = []
        self.fn = fn
        self.function = function
    def ap(self, kind, *dims):
        key = (kind,) + tuple(round(x, 4) for x in dims)
        if key not in self.aps:
            self.aps[key] = 10 + len(self.aps)
        return self.aps[key]
    def fmt(self, v):
        return f'{int(round(v * 1e6)):d}'
    def line(self, pts, w):
        code = self.ap('C', w)
        self.body.append(f'D{code}*')
        x0, y0 = pts[0]
        self.body.append(f'X{self.fmt(x0)}Y{self.fmt(y0)}D02*')
        for (x, y) in pts[1:]:
            self.body.append(f'X{self.fmt(x)}Y{self.fmt(y)}D01*')
    def region(self, pts):
        self.body.append('G36*')
        x0, y0 = pts[0]
        self.body.append(f'X{self.fmt(x0)}Y{self.fmt(y0)}D02*')
        for (x, y) in pts[1:] + [pts[0]]:
            self.body.append(f'X{self.fmt(x)}Y{self.fmt(y)}D01*')
        self.body.append('G37*')
    def flash(self, x, y, kind, *dims):
        code = self.ap(kind, *dims)
        self.body.append(f'D{code}*')
        self.body.append(f'X{self.fmt(x)}Y{self.fmt(y)}D03*')
    def close(self):
        f = self.f
        f.write('%TF.GenerationSoftware,s100card,export.py,1.0*%\n')
        f.write(f'%TF.FileFunction,{self.function}*%\n')
        f.write('%TF.FilePolarity,Positive*%\n' if 'Profile' not in self.function else '')
        f.write('%FSLAX46Y46*%\n%MOMM*%\n%LPD*%\n')
        for key, code in self.aps.items():
            if key[0] == 'C':
                f.write(f'%ADD{code}C,{key[1]:.4f}*%\n')
            elif key[0] == 'R':
                f.write(f'%ADD{code}R,{key[1]:.4f}X{key[2]:.4f}*%\n')
            elif key[0] == 'O':
                f.write(f'%ADD{code}O,{key[1]:.4f}X{key[2]:.4f}*%\n')
        f.write('G01*\n')
        f.write('\n'.join(self.body) + '\n')
        f.write('M02*\n')
        f.close()

def write_gerbers(d, outdir, name):
    os.makedirs(outdir, exist_ok=True)
    layers = {
        'F_Cu': Gerber(f'{outdir}/{name}-F_Cu.gbr', 'Copper,L1,Top'),
        'B_Cu': Gerber(f'{outdir}/{name}-B_Cu.gbr', 'Copper,L2,Bot'),
        'F_Mask': Gerber(f'{outdir}/{name}-F_Mask.gbr', 'Soldermask,Top'),
        'B_Mask': Gerber(f'{outdir}/{name}-B_Mask.gbr', 'Soldermask,Bot'),
        'F_SilkS': Gerber(f'{outdir}/{name}-F_Silkscreen.gbr', 'Legend,Top'),
        'B_SilkS': Gerber(f'{outdir}/{name}-B_Silkscreen.gbr', 'Legend,Bot'),
        'Edge': Gerber(f'{outdir}/{name}-Edge_Cuts.gbr', 'Profile,NP'),
    }
    cu = {'top': layers['F_Cu'], 'bot': layers['B_Cu']}
    mask = {'top': layers['F_Mask'], 'bot': layers['B_Mask']}
    for t in d['tracks']:
        cu[t['layer']].line(t['pts'], t['w'])
    for v in d['vias']:
        for L in ('top', 'bot'):
            cu[L].flash(v['x'], v['y'], 'C', VIA_D)
        # vias tented: no mask opening
    for p in d['pads']:
        for L in p['layers']:
            if p['shape'] == 'smd':                     # gold fingers: one common mask opening per side (below)
                w, h = p['size']
                cu[L].flash(p['x'], p['y'], 'R', w, h)
            elif p['shape'] == 'rect':
                s = p['size']
                cu[L].flash(p['x'], p['y'], 'R', s, s)
                mask[L].flash(p['x'], p['y'], 'R', s + 2 * MASK_EXP, s + 2 * MASK_EXP)
            else:
                s = p['size']
                cu[L].flash(p['x'], p['y'], 'C', s)
                mask[L].flash(p['x'], p['y'], 'C', s + 2 * MASK_EXP)
    # finger tab: the whole contact area is free of solder mask (JLCPCB gold-finger rule)
    from design import finger_x, FING_W, FING_Y1, TAB_D, EXT, X0, TAB_L, TAB_R
    fx0, fx1 = X0 + TAB_L - 0.5, X0 + TAB_R + 0.5        # the whole width of the tab
    fy0, fy1 = -EXT - TAB_D - 0.5, FING_Y1 + MASK_EXP
    for L in ('top', 'bot'):
        mask[L].flash((fx0 + fx1) / 2, (fy0 + fy1) / 2, 'R', fx1 - fx0, fy1 - fy0)
    # teardrops (filled regions)
    for td in d.get('teardrops', []):
        cu[td['layer']].region([tuple(p) for p in td['pts']])
    # ground pours (pour.py): plain line draws with one round aperture - an outline stroke and overlapping fill rows
    pour = d.get('pour', {})
    for L, pr in pour.get('layers', {}).items():
        for pl in pr['contours']:
            cu[L].line(pl, pour['w'])
        for (y, xa, xb) in pr['rows']:
            cu[L].line([(xa, y), (xb, y)], pour['w'])
    # silkscreen
    items = silk_items(d)
    for L, g in (('top', layers['F_SilkS']), ('bot', layers['B_SilkS'])):
        for it in items[L]:
            if it[0] == 'line':
                g.line(it[1], it[2])
            else:                       # filled glyph: region + outline stroke, holes cleared
                _, outer, holes, w = it
                g.region(outer)
                g.line(outer + [outer[0]], w)
                for hh in holes:
                    g.body.append('%LPC*%'); g.region(hh); g.body.append('%LPD*%')
                    g.line(hh + [hh[0]], w)
    # outline
    poly = d['outline'] + [d['outline'][0]]
    layers['Edge'].line(poly, 0.1)
    for g in layers.values():
        g.close()
    # drill (Excellon, plated)
    drills = {}
    for p in d['pads']:
        if p['shape'] != 'smd':
            drills.setdefault(round(p['hole'], 2), []).append((p['x'], p['y']))
    for v in d['vias']:
        drills.setdefault(VIA_DRILL, []).append((v['x'], v['y']))
    with open(f'{outdir}/{name}-PTH.drl', 'w') as f:
        f.write('M48\n; DRILL file {s100card export.py} - Copyright (c) 2026 by The Byte Attic B.V.\n; FORMAT={-:-/ absolute / metric / decimal}\n')
        f.write('; #@! TF.FileFunction,Plated,1,2,PTH\nFMAT,2\nMETRIC\n')
        tools = sorted(drills)
        for i, dia in enumerate(tools):
            f.write(f'T{i+1}C{dia:.3f}\n')
        f.write('%\nG90\nG05\n')
        for i, dia in enumerate(tools):
            f.write(f'T{i+1}\n')
            for (x, y) in drills[dia]:
                f.write(f'X{x:.4f}Y{y:.4f}\n')
        f.write('T0\nM30\n')
    with open(f'{outdir}/{name}-NPTH.drl', 'w') as f:
        f.write('M48\n; DRILL file {s100card export.py} - Copyright (c) 2026 by The Byte Attic B.V.\n; FORMAT={-:-/ absolute / metric / decimal}\n')
        f.write('; #@! TF.FileFunction,NonPlated,1,2,NPTH\nFMAT,2\nMETRIC\n')
        tools = sorted({round(h[2], 2) for h in NPTH})
        for i, dia in enumerate(tools):
            f.write(f'T{i+1}C{dia:.3f}\n')
        f.write('%\nG90\nG05\n')
        for i, dia in enumerate(tools):
            f.write(f'T{i+1}\n')
            for (x, y, dd) in NPTH:
                if round(dd, 2) == dia:
                    f.write(f'X{x:.4f}Y{y:.4f}\n')
        f.write('T0\nM30\n')
    return layers

# ----------------------------------------------------------------- KiCad export
def kicad_pcb(d, fn):
    """Minimal KiCad 8 board file: footprints with pads, tracks, vias, outline, silkscreen."""
    v = d['variant']
    netnames = [''] + sorted(NETS.keys())
    nid = {n: i for i, n in enumerate(netnames)}
    K = lambda y: -y          # KiCad y axis points down
    out = ['(kicad_pcb (version 20240108) (generator "s100card") (generator_version "8.0")',
           '  (general (thickness 1.6) (legacy_teardrops no))',
           '  (paper "A4")',
           '  (layers (0 "F.Cu" signal) (31 "B.Cu" signal) (34 "B.Paste" user) (35 "F.Paste" user)',
           '   (36 "B.SilkS" user "B.Silkscreen") (37 "F.SilkS" user "F.Silkscreen") (38 "B.Mask" user) (39 "F.Mask" user)',
           '   (44 "Edge.Cuts" user) (46 "B.CrtYd" user "B.Courtyard") (47 "F.CrtYd" user "F.Courtyard") (48 "B.Fab" user) (49 "F.Fab" user))',
           '  (setup (pad_to_mask_clearance 0.05) (pcbplotparams (layerselection 0x00010fc_ffffffff) (plot_on_all_layers_selection 0x0000000_00000000)))']
    for i, n in enumerate(netnames):
        out.append(f'  (net {i} "{n}")')
    # footprints
    pads_by_ref = {}
    for p in d['pads']:
        pads_by_ref.setdefault(p['ref'], []).append(p)
    for ref, plist in pads_by_ref.items():
        part = PARTS[ref]
        x, y, rot = part_pose(ref, v)
        layer = 'F.Cu' if part['side'] == 'top' else 'B.Cu'
        out.append(f'  (footprint "s100card:{ref}" (layer "{layer}") (at {x:.4f} {K(y):.4f})')
        out.append(f'    (property "Reference" "{ref}" (at 0 0) (layer "{"F.Fab" if part["side"] == "top" else "B.Fab"}") hide (effects (font (size 0.8 0.8) (thickness 0.12)) {"(justify mirror)" if part["side"] == "bot" else ""}))')
        out.append(f'    (property "Value" "{part["value"]}" (at 0 0) (layer "{"F.Fab" if part["side"] == "top" else "B.Fab"}") hide (effects (font (size 0.8 0.8) (thickness 0.12))))')
        for p in plist:
            dx, dy = p['x'] - x, -(p['y'] - y)
            net = p['net']
            nets = f'(net {nid[net]} "{net}")' if net else ''
            if p['shape'] == 'smd':
                w, h = p['size']
                lay = '"F.Cu" "F.Paste" "F.Mask"' if part['side'] == 'top' else '"B.Cu" "B.Paste" "B.Mask"'
                out.append(f'    (pad "{p["pin"]}" smd rect (at {dx:.4f} {dy:.4f}) (size {w} {h}) (layers {lay}) {nets})')
            else:
                shp = 'rect' if p['shape'] == 'rect' else 'circle'
                out.append(f'    (pad "{p["pin"]}" thru_hole {shp} (at {dx:.4f} {dy:.4f}) (size {p["size"]} {p["size"]}) (drill {p["hole"]}) (layers "*.Cu" "*.Mask") {nets})')
        out.append('  )')
    # tracks / vias
    for t in d['tracks']:
        L = 'F.Cu' if t['layer'] == 'top' else 'B.Cu'
        for (x1, y1), (x2, y2) in zip(t['pts'], t['pts'][1:]):
            out.append(f'  (segment (start {x1:.4f} {K(y1):.4f}) (end {x2:.4f} {K(y2):.4f}) (width {t["w"]}) (layer "{L}") (net {nid[t["net"]]}))')
    for vv in d['vias']:
        out.append(f'  (via (at {vv["x"]:.4f} {K(vv["y"]):.4f}) (size 1.5) (drill 0.8) (layers "F.Cu" "B.Cu") (net {nid[vv["net"]]}))')
    # outline
    poly = d['outline']
    for (x1, y1), (x2, y2) in zip(poly, poly[1:] + poly[:1]):
        out.append(f'  (gr_line (start {x1:.4f} {K(y1):.4f}) (end {x2:.4f} {K(y2):.4f}) (layer "Edge.Cuts") (stroke (width 0.1) (type solid)))')
    from design import finger_x, FING_W, FING_Y1, TAB_D, EXT     # finger area: one solder-mask window per side
    from design import X0, TAB_L, TAB_R
    fx0, fx1, fy0, fy1 = X0 + TAB_L - 0.5, X0 + TAB_R + 0.5, -EXT - TAB_D - 0.5, FING_Y1 + MASK_EXP
    for L in ('F.Mask', 'B.Mask'):
        pts = ' '.join(f'(xy {x:.4f} {K(y):.4f})' for (x, y) in ((fx0, fy0), (fx1, fy0), (fx1, fy1), (fx0, fy1)))
        out.append(f'  (gr_poly (pts {pts}) (layer "{L}") (stroke (width 0) (type solid)) (fill solid))')
    for td in d.get('teardrops', []):
        L = 'F.Cu' if td['layer'] == 'top' else 'B.Cu'
        pts = ' '.join(f'(xy {x:.4f} {K(y):.4f})' for (x, y) in td['pts'])
        out.append(f'  (gr_poly (pts {pts}) (layer "{L}") (width 0) (fill solid))')
    # ground pours: the same strokes as in the Gerbers, as GND segments (not a KiCad zone: nothing to refill)
    pour = d.get('pour', {})
    for layer, pr in pour.get('layers', {}).items():
        L = 'F.Cu' if layer == 'top' else 'B.Cu'
        seg = lambda x1, y1, x2, y2: out.append(f'  (segment (start {x1:.4f} {K(y1):.4f}) (end {x2:.4f} {K(y2):.4f}) (width {pour["w"]}) (layer "{L}") (net {nid["GND"]}))')
        for pl in pr['contours']:
            for (x1, y1), (x2, y2) in zip(pl, pl[1:]):
                seg(x1, y1, x2, y2)
        for (y, xa, xb) in pr['rows']:
            seg(xa, y, xb, y)
    # silkscreen strokes
    items = silk_items(d)
    for Lname, L in (('top', 'F.SilkS'), ('bot', 'B.SilkS')):
        for it in items[Lname]:
            if it[0] == 'line':
                pl, w = it[1], it[2]
                for (x1, y1), (x2, y2) in zip(pl, pl[1:]):
                    out.append(f'  (gr_line (start {x1:.4f} {K(y1):.4f}) (end {x2:.4f} {K(y2):.4f}) (layer "{L}") (stroke (width {w}) (type solid)))')
            else:
                _, outer, holes, w = it
                pts = ' '.join(f'(xy {x:.4f} {K(y):.4f})' for (x, y) in outer)
                out.append(f'  (gr_poly (pts {pts}) (layer "{L}") (stroke (width {w}) (type solid)) (fill {"none" if holes else "solid"}))')
                for hh in holes:
                    pts = ' '.join(f'(xy {x:.4f} {K(y):.4f})' for (x, y) in hh)
                    out.append(f'  (gr_poly (pts {pts}) (layer "{L}") (stroke (width {w}) (type solid)) (fill none))')
    for k, (x, y, dd) in enumerate(NPTH):
        out.append(f'  (footprint "s100card:H{k+1}" (layer "F.Cu") (at {x:.4f} {K(y):.4f})')
        out.append(f'    (property "Reference" "H{k+1}" (at 0 0) (layer "F.Fab") hide (effects (font (size 0.8 0.8) (thickness 0.12))))')
        out.append(f'    (pad "" np_thru_hole circle (at 0 0) (size {dd} {dd}) (drill {dd}) (layers "*.Cu" "*.Mask")))')
    out.append('  (gr_text "Copyright (C) 2026 by The Byte Attic B.V. Released under the MIT licence." (at 127 10) (layer "F.Fab") (effects (font (size 1 1) (thickness 0.15))))')
    out.append(')')
    open(fn, 'w').write('\n'.join(out))

if __name__ == '__main__':
    d = json.load(open('layout_S.json'))
    name = 's100-program-card'
    outdir = 'gerber'
    write_gerbers(d, outdir, name)
    kicad_pcb(d, f'{name}.kicad_pcb')
    with zipfile.ZipFile(f'{name}-gerbers.zip', 'w', zipfile.ZIP_DEFLATED) as z:
        for fn in sorted(os.listdir(outdir)):
            z.write(f'{outdir}/{fn}', fn)
    print('wrote', outdir, name)
