# Rev A Gerbers: outdated

**Do not order these unless you have a reason to.** Use the rev B files one folder up.

`s100-program-card-rev-A-gerbers-OUTDATED.zip` is the board exactly as it was ordered from JLCPCB on
25 November 2026 and tested in a Sol-20. It is kept as the record of what was built. It differs from
rev B in two ways:

* **No footprint for C20.** The card does not work without a 470 pF ceramic capacitor soldered by
  hand on the solder side, directly between U8 pin 12 and U8 pin 7. Without it the card corrupts its
  own RAM. See step 4 of the [build guide](../../README.md#4-solder).
* **No ground pour.**

Rev B only adds to rev A: C20's two pads and its ground track, the ground pours, 173 stitching vias,
and the REV B and C20 legends. No rev A copper or hole was removed or moved.

![The rev A card](../../docs/images/card-top.jpg)
