# Copyright (c) 2026 by The Byte Attic B.V.
"""Ground pours on both sides of the board, and the vias that stitch them together (rev B).

    python3 pour.py        layout_S.json -> layout_S.json    (run after cleanup.py, before export.py)

The routing is not touched.  The pour is added around it and is deliberately timid:

  * it keeps 0.5 mm from the copper of every other net and 0.6 mm from EVERY pad, ground pads included, so no
    pad is ever buried in the pour and soldering is exactly as on rev A.  The pour joins the ground net only
    where it flows over the existing GND tracks and vias, and through the stitching vias;
  * no pour feature is narrower than 1 mm; it stays 2 mm from the top and bottom edges, 3.5 mm from the
    side edges (the card-guide strips), 1 mm above the gold fingers, and out from under the DC-DC converter (both sides) and the oscillator can (component side);
  * a piece of pour is kept only if it lies on a ground track or via, or at least two stitching vias tie it
    to pieces that are kept (C20's own ground track counts: two small pieces beside U8 hang on it);
  * stitching vias are ordinary vias (1.5 mm pad, 0.8 mm drill, tented), on the 1.27 mm grid, at least 1 mm
    from the copper of any other net, clear of all silkscreen, not under any part except the DIP ICs, and not
    below y = 3 mm (the finger area), like every other via on the board;
  * the pour is written to the Gerbers as plain 0.6 mm line draws (an outline stroke plus a hatch of
    overlapping rows that fills it solid): the same constructs as the tracks, no polygons, no clear polarity.

Everything is computed on a 0.05 mm raster; check.py and drc.py then verify the result from the Gerbers.
"""
import copy, io, json, contextlib
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage
from skimage import measure
with contextlib.redirect_stdout(io.StringIO()):
    import design, export
from design import PARTS, NPTH, KEEPOUT_TOP, FING_Y1

RES = 0.05           # mm per pixel
CLEAR = 0.50         # pour to copper of another net
PAD_CLEAR = 0.60     # pour to any pad (GND pads too)
NPTH_CLEAR = 1.00    # pour to the edge of the ejector holes
EDGE = 2.00          # pour to board edge
SIDE = 3.50          # pour to the left and right edges: the card-guide strips stay bare, as on rev A
FINGER_GAP = 1.00    # pour starts this far above the top of the gold fingers
SLACK = 0.15         # added to every distance inside this script: covers the raster and the outline simplification
KEEP_M = 0.50        # pour stays this far outside the PS1 body (both sides) and the X1 keep-out (component side)
MIN_W = 1.00         # narrowest pour feature
AP = 0.60            # aperture the pour is painted with
ROW = 0.40           # pitch of the fill rows (aperture 0.6: rows overlap by 0.2)
MIN_AREA = 1.5       # mm2 of centre locus; smaller scraps are dropped
VIA_D = export.VIA_D
VIA_ROOM = VIA_D / 2 + 0.5     # a stitching via needs pour this far round its centre, on both sides
LATTICE, FILL_IN, LAST = 7.62, 5.08, 2.54   # stitching: regular lattice, then fill-in, then one via per isolated piece
SILK_GAP = 0.40      # stitching via pad to silkscreen ink
GRID = 1.27

def main(fn='layout_S.json'):
    d = json.load(open(fn))
    d.pop('pour', None)
    d['vias'] = [v for v in d['vias'] if not v.get('stitch')]
    xs = [p[0] for p in d['outline']]; ys = [p[1] for p in d['outline']]
    M = 3.0                                                  # blank margin round the board in the raster
    xmin, xmax, ymin, ymax = min(xs) - M, max(xs) + M, min(ys) - M, max(ys) + M
    W, H = int(round((xmax - xmin) / RES)) + 1, int(round((ymax - ymin) / RES)) + 1
    PX = lambda x: (x - xmin) / RES
    PY = lambda y: (ymax - y) / RES
    X_ = lambda j: xmin + j * RES
    Y_ = lambda i: ymax - i * RES

    def canvas():
        im = Image.new('1', (W, H), 0)
        return im, ImageDraw.Draw(im)
    def disc(dr, x, y, dia):
        r = dia / 2 / RES
        dr.ellipse([PX(x) - r, PY(y) - r, PX(x) + r, PY(y) + r], fill=1)
    def rect(dr, x, y, w, h):
        dr.rectangle([PX(x - w / 2), PY(y + h / 2), PX(x + w / 2), PY(y - h / 2)], fill=1)
    def stroke(dr, pts, w):
        for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
            L = np.hypot(x2 - x1, y2 - y1)
            if L > 1e-9:
                nx, ny = -(y2 - y1) / L * w / 2, (x2 - x1) / L * w / 2
                dr.polygon([(PX(x1 + nx), PY(y1 + ny)), (PX(x2 + nx), PY(y2 + ny)),
                            (PX(x2 - nx), PY(y2 - ny)), (PX(x1 - nx), PY(y1 - ny))], fill=1)
        for (x, y) in pts:
            disc(dr, x, y, w)
    edt = lambda a: ndimage.distance_transform_edt(a) * RES

    # ---- where pour may go at all
    im, dr = canvas(); dr.polygon([(PX(x), PY(y)) for x, y in d['outline']], fill=1)
    inside = np.array(im, bool)
    edge_d = edt(inside)
    allowed = edge_d >= EDGE + SLACK
    allowed[int(np.floor(PY(FING_Y1 + FINGER_GAP + SLACK))):, :] = False
    allowed[:, :int(np.ceil(PX(min(xs) + SIDE + SLACK)))] = False
    allowed[:, int(np.floor(PX(max(xs) - SIDE - SLACK))) + 1:] = False
    keep, keep_nom = {}, {}
    ps1 = PARTS['PS1']
    for L in ('top', 'bot'):
        for store, m in ((keep, KEEP_M + SLACK), (keep_nom, KEEP_M)):
            im, dr = canvas()
            rect(dr, ps1['x'], ps1['y'], ps1['body'][0] + 2 * m, ps1['body'][1] + 2 * m)
            if L == 'top':
                for (x0, y0, x1, y1) in KEEPOUT_TOP:
                    rect(dr, (x0 + x1) / 2, (y0 + y1) / 2, x1 - x0 + 2 * m, y1 - y0 + 2 * m)
            store[L] = np.array(im, bool)

    # ---- copper that is already there
    other, gnd, dc, lab, seeded = {}, {}, {}, {}, {}
    for L in ('top', 'bot'):
        io_, do = canvas(); ig, dg = canvas()
        for t in d['tracks']:
            if t['layer'] == L:
                stroke(dg if t['net'] == 'GND' else do, [tuple(p) for p in t['pts']], t['w'])
        for td in d.get('teardrops', []):
            if td['layer'] == L:
                (dg if td['net'] == 'GND' else do).polygon([(PX(x), PY(y)) for x, y in td['pts']], fill=1)
        for v in d['vias']:
            disc(dg if v['net'] == 'GND' else do, v['x'], v['y'], VIA_D)
        grow = 2 * (PAD_CLEAR - CLEAR)
        for p in d['pads']:
            if L not in p['layers']: continue
            if p['shape'] == 'smd':
                rect(do, p['x'], p['y'], p['size'][0] + grow, p['size'][1] + grow)
            elif p['shape'] == 'rect':
                rect(do, p['x'], p['y'], p['size'] + grow, p['size'] + grow)
            else:
                disc(do, p['x'], p['y'], p['size'] + grow)
        for (x, y, dd) in NPTH:
            disc(do, x, y, dd + 2 * (NPTH_CLEAR - CLEAR))
        other[L], gnd[L] = np.array(io_, bool), np.array(ig, bool)
        cand = allowed & ~keep[L] & (edt(~other[L]) >= CLEAR + SLACK)
        dc[L] = edt(cand)                                   # room around each point
        c1 = dc[L] >= MIN_W / 2                             # centres of 1 mm discs that fit
        lab[L], n = ndimage.label(c1, structure=np.ones((3, 3)))
        size = np.bincount(lab[L].ravel(), minlength=n + 1)
        small = np.flatnonzero(size < MIN_AREA / RES ** 2)
        lab[L][np.isin(lab[L], small)] = 0
        hits = np.bincount(lab[L][gnd[L]].ravel(), minlength=n + 1)   # centre points lying on GND copper
        seeded[L] = {int(k) for k in np.flatnonzero(hits >= 20) if k}

    # ---- stitching vias
    dd = copy.deepcopy(d)
    items = export.silk_items(dd)
    im, dr = canvas()
    for _L, (x0, y0, x1, y1), _tag in dd['_silk_boxes']:     # whole legends, not just their ink
        rect(dr, (x0 + x1) / 2, (y0 + y1) / 2, x1 - x0, y1 - y0)
    for (x0, y0, x1, y1) in design.KEEPOUT:                  # the title block
        rect(dr, (x0 + x1) / 2, (y0 + y1) / 2, x1 - x0, y1 - y0)
    for ref, pt in PARTS.items():                            # no stitching via under a part, except under the DIP ICs
        if export._is_finger(ref) or (ref[0] == 'U' and ref[1:].isdigit()): continue
        bw, bh = pt['body'] if pt['rot'] % 180 == 0 else pt['body'][::-1]
        rect(dr, pt['x'], pt['y'], bw, bh)
    for L in ('top', 'bot'):
        for it in items[L]:
            if it[0] == 'line':
                stroke(dr, [tuple(p) for p in it[1]], it[2])
            else:
                dr.polygon([(PX(x), PY(y)) for x, y in it[1]], fill=1)
                stroke(dr, [tuple(p) for p in it[1]] + [tuple(it[1][0])], it[3])
    silk_d = edt(~np.array(im, bool))
    im, dr = canvas()
    for v in d['vias']:
        dr.point((round(PX(v['x'])), round(PY(v['y']))), fill=1)
    via_d = edt(~np.array(im, bool))
    room = np.minimum(dc['top'], dc['bot'])
    ok = (room >= VIA_ROOM) & (silk_d >= VIA_D / 2 + SILK_GAP) & (via_d >= 2 * VIA_D)
    ok[int(np.floor(PY(design.VIA_YMIN))) + 1:, :] = False   # as for every other via: none near the finger area
    pts = []
    for kx in range(int(np.ceil(xmin / GRID)), int(xmax / GRID) + 1):
        for ky in range(int(np.ceil(ymin / GRID)), int(ymax / GRID) + 1):
            i, j = int(round(PY(ky * GRID))), int(round(PX(kx * GRID)))
            if 0 <= i < H and 0 <= j < W and ok[i, j]:
                pts.append((kx, ky, float(room[i, j]), int(lab['top'][i, j]), int(lab['bot'][i, j])))
    chosen = []
    def far(kx, ky, dist):
        return all((kx - a) ** 2 + (ky - b) ** 2 >= (dist / GRID) ** 2 - 1e-9 for (a, b, *_r) in chosen)
    n_lat = round(LATTICE / GRID)
    for p in pts:                                            # 1: the regular lattice
        if p[0] % n_lat == 0 and p[1] % n_lat == 0:
            chosen.append(p)
    for p in sorted(pts, key=lambda p: (-p[2], p[0], p[1])):  # 2: fill in where the lattice could not land
        if far(p[0], p[1], FILL_IN):
            chosen.append(p)
    pairs = {}
    for p in chosen: pairs[(p[3], p[4])] = pairs.get((p[3], p[4]), 0) + 1
    for p in sorted(pts, key=lambda p: (-p[2], p[0], p[1])):  # 3: two vias for every pair of pieces that can be joined
        if pairs.get((p[3], p[4]), 0) < 2 and far(p[0], p[1], LAST):
            chosen.append(p); pairs[(p[3], p[4])] = pairs.get((p[3], p[4]), 0) + 1

    # ---- keep only pour that is tied to ground
    # A piece is kept if it lies on a GND track or via, or if at least two stitching vias tie it to kept pieces.
    seed = {(L, k) for L in ('top', 'bot') for k in seeded[L]}
    alive = {(L, int(k)) for L in ('top', 'bot') for k in np.unique(lab[L]) if k > 0}
    while True:
        vias = [p for p in chosen if ('top', p[3]) in alive and ('bot', p[4]) in alive]
        reach, grew = set(seed & alive), True
        while grew:
            grew = False
            for p in vias:
                a, b = ('top', p[3]), ('bot', p[4])
                if (a in reach) != (b in reach):
                    reach |= {a, b}; grew = True
        ties = {}
        for p in vias:
            for n in (('top', p[3]), ('bot', p[4])): ties[n] = ties.get(n, 0) + 1
        nxt = {n for n in reach if n in seed or ties.get(n, 0) >= 2}
        if nxt == alive: break
        alive = nxt
    stitch = [p for p in chosen if ('top', p[3]) in alive and ('bot', p[4]) in alive]
    find = lambda n: n
    grounded = alive
    out = {'w': AP, 'layers': {}}
    report = []
    for L in ('top', 'bot'):
        labels = np.unique(lab[L]); labels = labels[labels > 0]
        kept = [int(k) for k in labels if find((L, int(k))) in grounded]
        c1 = np.isin(lab[L], kept)
        centre = edt(~c1) <= (MIN_W - AP) / 2 + 1e-9         # centre locus of the 0.6 mm strokes
        contours = []
        for c in measure.find_contours(np.pad(centre, 1).astype(np.uint8), 0.5):
            c = measure.approximate_polygon(c - 1.0, tolerance=0.4)
            pl = [(round(X_(col), 4), round(Y_(row), 4)) for row, col in c]
            pl = [q for k, q in enumerate(pl) if k == 0 or q != pl[k - 1]]
            if len(pl) >= 2: contours.append(pl)
        rows = []
        step = int(round(ROW / RES))
        for i in range(0, H, step):
            r = centre[i]
            if not r.any(): continue
            e = np.flatnonzero(np.diff(np.concatenate(([0], r.astype(np.int8), [0]))))
            for a, b in zip(e[::2], e[1::2]):               # run [a, b)
                if b - a >= 3:
                    rows.append((round(Y_(i), 4), round(X_(a), 4), round(X_(b - 1), 4)))
        out['layers'][L] = {'contours': contours, 'rows': rows}
        # ---- self-check on what will actually be painted
        im, dr = canvas()
        for pl in contours: stroke(dr, pl, AP)
        for (y, xa, xb) in rows: stroke(dr, [(xa, y), (xb, y)], AP)
        painted = np.array(im, bool)
        ideal = edt(~c1) <= MIN_W / 2
        gap = edt(~other[L])[painted].min() if painted.any() else 99
        miss = (ndimage.binary_erosion(ideal, iterations=2) & ~painted).sum()
        assert gap >= CLEAR + SLACK - 2 * RES, (L, gap)
        assert not (painted & ~inside).any() and miss == 0, (L, miss)
        ii, jj = np.nonzero(painted)                         # the keep-outs, re-checked on the strokes themselves
        assert edge_d[painted].min() >= EDGE and not (painted & keep_nom[L]).any(), L
        assert X_(jj.min()) >= min(xs) + SIDE and X_(jj.max()) <= max(xs) - SIDE, (L, X_(jj.min()), X_(jj.max()))
        assert Y_(ii.max()) >= FING_Y1 + FINGER_GAP, (L, Y_(ii.max()))
        report.append(f'  {L}: {painted.sum() * RES ** 2 / 100:.0f} cm2 of pour in {len(kept)} pieces '
                      f'({len(labels) - len(kept)} dropped: no way to ground them), '
                      f'{len(contours)} outlines / {sum(len(c) - 1 for c in contours)} segments, {len(rows)} fill rows, '
                      f'{painted.sum() * RES ** 2 / inside.sum() / RES ** 2 * 100:.0f} % of the board')
    for (kx, ky, *_r) in stitch:
        d['vias'].append({'net': 'GND', 'x': round(kx * GRID, 4), 'y': round(ky * GRID, 4), 'stitch': True})
    d['pour'] = out
    json.dump(d, open(fn, 'w'))
    print(f'pour: {len(stitch)} stitching vias ({len(chosen) - len(stitch)} candidates dropped with their pour)')
    print('\n'.join(report))

if __name__ == '__main__':
    main()
