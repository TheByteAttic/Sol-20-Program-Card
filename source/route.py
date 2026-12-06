# Copyright (c) 2026 by The Byte Attic B.V.
"""PathFinder routing driver:  python3 route.py [iters]      -> layout_S.json
                               python3 route.py --place     -> placement + power pre-routes only"""
import json, sys, time, pickle
from router import PFRouter, TRACE_W
from design import NETS, POWER

def signal_order():
    bus = [f'IA{i}' for i in range(16)] + [f'ID{i}' for i in range(8)]
    s100 = [n for n in NETS if n.startswith(('A', 'DO', 'DI')) and n[1:].lstrip('OI').isdigit()]
    rest = [n for n in NETS if n not in bus and n not in s100 and n not in POWER]
    return s100 + bus + rest + ['+8V', 'VCC', 'GND']

def layout_dict(r, widths):
    tracks, vias = r.geometry(widths)
    return dict(variant='S', outline=r.poly,
                pads=[dict(ref=p.ref, pin=p.pin, net=p.net, x=p.x, y=p.y, hole=p.hole, size=p.size, shape=p.shape,
                           layers=list(p.lay)) for p in r.pads],
                tracks=[dict(net=t.net, layer=t.layer, pts=t.pts, w=t.w) for t in tracks],
                vias=[dict(net=v.net, x=v.x, y=v.y) for v in vias])

def main(iters=40, place_only=False):
    r = PFRouter('S')
    widths = {}
    t0 = time.time()
    if not place_only:
        r.snapshot = lambda rr: json.dump(layout_dict(rr, widths), open('snap_S.json', 'w'))
        ok = r.run(signal_order(), widths, iters=iters)
        if ok:
            ok = r.polish(signal_order(), widths)
    else:
        ok = False; r.paths = {}
    d = layout_dict(r, widths)
    d['ok'] = bool(ok)
    print(f'{"OK" if ok else "NOT ROUTED"} in {time.time() - t0:.0f}s: {len(d["tracks"])} tracks, {len(d["vias"])} vias')
    json.dump(d, open('layout_S.json' if not place_only else 'place_S.json', 'w'))
    return ok

if __name__ == '__main__':
    if '--place' in sys.argv:
        main(place_only=True)
    else:
        main(int(sys.argv[1]) if len(sys.argv) > 1 else 40)
