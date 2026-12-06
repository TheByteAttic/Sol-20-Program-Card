# Source

The Python that generated and checked the board. Nothing here is needed to build a card: the finished
files are in [`hardware/`](../hardware/).

    ./build.sh

rebuilds the Gerbers, the KiCad board, the renders, the schematic and the BOM from the routing of
record, and stops at the first failed check. It needs Python 3 with numpy, scipy, Pillow, matplotlib
and scikit-image.

| File | Role |
|------|------|
| `design.py` | netlist, parts, placement, board outline, pre-routed power tracks |
| `layout_S.routed.json` | **the routing of record**: rev A's routing with C20 added |
| `cleanup.py` | tidies the routing (no right angles, no stubs) and adds teardrops |
| `pour.py` | ground pours on both sides and the stitching vias |
| `export.py` | Gerbers, Excellon drill files, KiCad board, silkscreen |
| `check.py` | reads the Gerbers back: connectivity, shorts, clearance, drill against pads |
| `drc.py` | JLCPCB's 2-layer design rules, measured on the Gerbers |
| `render.py` | renders, track views and the 1:1 fit-check PDF |
| `schematic.py`, `bom.py` | schematic PDF and bill of materials, from the netlist |
| `simulate.py` | logic simulation of the decode, the hand-over and the loader |
| `layout_S.json` | the final layout, including the pour: output of the build |
| `route.py`, `router.py`, `router2.py`, `board.py`, `preview.py`, `place_S.json`, `snap_S.json` | the autorouter that produced the first layout, and its intermediate files |

**Do not run `route.py`.** A fresh autoroute gives a different board that nobody has reviewed.
`layout_S.routed.json` is the routing of rev A, the board that was fabricated and tested, with C20
added.

![Top-layer tracks](../hardware/images/tracks-top-layer.png)
