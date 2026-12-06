# Copyright (c) 2026 by The Byte Attic B.V.
"""Board renders from the Gerber/drill files (what the fab sees) + per-layer track views + a 1:1 outline PDF.
    python3 render.py      -> ../hardware/images/*.png, fit-check-1to1.pdf"""
import json, os
import numpy as np
from PIL import Image, ImageDraw
import check
from check import parse_gerber, parse_drill, Raster

OUT = '../hardware/images'
NAME = 's100-program-card'

def main():
    os.makedirs(OUT, exist_ok=True)
    check.RES = 0.04
    d = json.load(open('layout_S.json')); poly = d['outline']
    xs = [p[0] for p in poly]; ys = [p[1] for p in poly]
    R = Raster(min(xs), min(ys), max(xs), max(ys))
    L = {}
    for suf in ('B_Cu', 'F_Cu', 'F_Silkscreen', 'B_Silkscreen', 'F_Mask', 'B_Mask'):
        aps, items = parse_gerber(f'gerber/{NAME}-{suf}.gbr')
        L[suf] = np.array(R.draw_items(aps, items), bool)
    board = Image.new('1', (R.W, R.H), 0); ImageDraw.Draw(board).polygon([R.px(x, y) for x, y in poly], fill=1)
    board = np.array(board, bool)
    holes = parse_drill(f'gerber/{NAME}-PTH.drl') + parse_drill(f'gerber/{NAME}-NPTH.drl')
    hm = Image.new('1', (R.W, R.H), 0); dr = ImageDraw.Draw(hm)
    for (x, y, dia) in holes:
        cx, cy = R.px(x, y); rr = dia / 2 / check.RES; dr.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], fill=1)
    hm = np.array(hm, bool)
    gold = (212, 175, 55)
    for side, cu, other, silk, mask, flip in (('top', 'F_Cu', 'B_Cu', 'F_Silkscreen', 'F_Mask', False),
                                             ('bottom', 'B_Cu', 'F_Cu', 'B_Silkscreen', 'B_Mask', True)):
        a = np.full((R.H, R.W, 3), (245, 245, 245), np.uint8)
        a[board] = (18, 92, 52)                                   # green mask over bare laminate
        a[board & L[other]] = (24, 104, 60)                       # far-side copper faintly visible
        a[board & L[cu]] = (44, 140, 80)                          # copper under mask
        a[L[cu] & L[mask]] = gold                                 # ENIG pads / gold fingers
        a[L[silk] & ~L[mask]] = (250, 250, 250)
        a[hm] = (30, 30, 30)
        im = Image.fromarray(a)
        if flip: im = im.transpose(Image.FLIP_LEFT_RIGHT)
        im.resize((im.width // 2, im.height // 2), Image.LANCZOS).save(f'{OUT}/render-{side}.png')
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    from matplotlib.patches import Circle, Rectangle, Polygon
    W = max(xs) - min(xs); H = max(ys) - min(ys)
    for Lr, col in (('top', '#c0392b'), ('bot', '#2471a3')):
        fig, ax = plt.subplots(figsize=(W / 12, H / 12))
        ax.add_patch(Polygon(poly, closed=True, fill=False, lw=1, ec='k'))
        for p in d['pads']:
            if Lr not in p['layers']: continue
            if p['shape'] == 'smd': w, h = p['size']; ax.add_patch(Rectangle((p['x'] - w / 2, p['y'] - h / 2), w, h, fc='#d4ac0d', ec='none'))
            elif p['shape'] == 'rect': s = p['size']; ax.add_patch(Rectangle((p['x'] - s / 2, p['y'] - s / 2), s, s, fc='#d4ac0d', ec='none'))
            else: ax.add_patch(Circle((p['x'], p['y']), p['size'] / 2, fc='#d4ac0d', ec='none'))
        for t in d['tracks']:
            if t['layer'] != Lr: continue
            px, py = zip(*t['pts']); ax.plot(px, py, color=col, lw=t['w'] * 4.4, solid_capstyle='round', solid_joinstyle='round')
        for td in d.get('teardrops', []):
            if td['layer'] == Lr: ax.add_patch(Polygon(td['pts'], closed=True, fc=col, ec='none'))
        for vv in d['vias']:
            ax.add_patch(Circle((vv['x'], vv['y']), 0.8, fc=col, ec='none')); ax.add_patch(Circle((vv['x'], vv['y']), 0.4, fc='w', ec='none', zorder=5))
        for p in d['pads']:
            if p['shape'] != 'smd': ax.add_patch(Circle((p['x'], p['y']), p['hole'] / 2, fc='w', ec='none', zorder=5))
        ax.set_xlim(min(xs) - 1, max(xs) + 1); ax.set_ylim(min(ys) - 1, max(ys) + 1); ax.set_aspect('equal'); ax.axis('off')
        fig.savefig(f'{OUT}/tracks-{"top" if Lr == "top" else "bottom"}-layer.png', dpi=110, bbox_inches='tight'); plt.close(fig)
    # 1:1 fit check: outline, fingers, ejector holes, on A4 landscape at true scale
    from design import NPTH, finger_x, FING_W, FING_Y0, FING_Y1, PIN1_X, PARTS
    fig = plt.figure(figsize=(297 / 25.4, 210 / 25.4))
    ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(127.3 - 148.5, 127.3 + 148.5); ax.set_ylim(60 - 105, 60 + 105); ax.axis('off'); ax.set_aspect('equal')
    ax.add_patch(Polygon(poly, closed=True, fill=False, lw=0.6, ec='k'))
    for k in range(1, 51):
        (_pn, fdx, _dy, _h, (fw, fl), _sh) = PARTS[f'P{k}']['pads'][0]
        ax.add_patch(Rectangle((finger_x(k) + fdx - fw / 2, FING_Y0), fw, fl, fill=False, lw=0.4))
    for (x, y, dd) in NPTH:
        ax.add_patch(Circle((x, y), dd / 2, fill=False, lw=0.4))
    ax.text(127, 60, 'Sol-20 Program Card - 1:1 outline (print at 100 % / actual size, A4 landscape)\n'
            'lay a real S-100 card on top: the finger tab and contacts must coincide\n'
            '10 mm scale bar below must measure 10 mm', ha='center', fontsize=9)
    ax.plot([100, 110], [40, 40], 'k', lw=2); ax.text(105, 37, '10 mm', ha='center', va='top', fontsize=8)
    ax.text(PIN1_X, -10, 'pin 1', ha='center', fontsize=7)
    fig.savefig(f'{OUT}/fit-check-1to1.pdf'); plt.close(fig)
    print('renders written')

if __name__ == '__main__':
    main()
