#!/bin/sh
# Copyright (c) 2026 by The Byte Attic B.V.
# Rebuilds every generated file from the routing of record (layout_S.routed.json): Gerbers, KiCad board,
# renders, schematic, BOM.  Stops at the first failed check.  Needs Python 3 with numpy, scipy, Pillow,
# matplotlib and scikit-image.  Do NOT run route.py first: a fresh autoroute gives a different, unreviewed board.
set -e
cd "$(dirname "$0")"
cp layout_S.routed.json layout_S.json
python3 cleanup.py S          # tidy the routing, add teardrops
python3 pour.py               # ground pours and stitching vias
mkdir -p gerber
python3 export.py             # Gerbers, drill files, KiCad board
python3 check.py              # connectivity and clearance, read back from the Gerbers
python3 drc.py S              # JLCPCB design rules, read back from the Gerbers
python3 render.py             # ../hardware/images
python3 schematic.py
python3 bom.py
python3 simulate.py
mv schematic.pdf s100-program-card-gerbers.zip s100-program-card.kicad_pcb ../hardware/
rm -rf gerber __pycache__
