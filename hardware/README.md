# Hardware

Board files for the Sol-20 Program Card, **rev B**. The step-by-step build guide is in the
[main README](../README.md#build-one-step-by-step).

Rev B has **not been manufactured**. It is the tested rev A board plus a footprint for C20 and ground
pours on both sides; see [Rev A to rev B](../README.md#rev-a-to-rev-b).

| File | What it is |
|------|-----------|
| `s100-program-card-gerbers.zip` | Gerbers and Excellon drill files (plated and non-plated): upload this to JLCPCB |
| `s100-program-card.kicad_pcb` | the same board as a KiCad 8 file, for viewing; the Gerbers are the reference |
| `schematic.pdf` | net-label schematic, 2 sheets |
| `bom.csv` | bill of materials with manufacturer part numbers |
| `images/` | the renders and track views below, and `fit-check-1to1.pdf` |
| `rev-A/` | **outdated** Gerbers of the board that was built and tested |

JLCPCB settings: 2 layers, FR-4, 1.6 mm, 1 oz, ENIG, gold fingers, 45° finger chamfer. Board size
254 x 137.79 mm.

## Rev B, component side

![Rev B component side](images/render-top.png)

## Rev B, solder side

![Rev B solder side](images/render-bottom.png)

The lighter green is copper under the solder mask: tracks and the ground pour. Most of the black dots
in the pour are stitching vias; the others are the vias of the routing.

## Tracks only

| Component side | Solder side |
|---|---|
| ![Top-layer tracks](images/tracks-top-layer.png) | ![Bottom-layer tracks](images/tracks-bottom-layer.png) |

## The card as built (rev A)

![The first card](../docs/images/card-angle.jpg)

Before ordering, print `images/fit-check-1to1.pdf` at 100 % and lay one of your Sol's S-100 cards on
it.
