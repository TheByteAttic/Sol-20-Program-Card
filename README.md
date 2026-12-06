# Sol-20 Program Card

An S-100 card for the Processor Technology Sol-20 that makes a program available at power-on, with no
cassette and no serial download. It carries **48 KB of static RAM at 0000-BFFF** and a socketed
**AT28C64B EEPROM** that holds one program, here the game **TARGET** (GAMEPAC 1, Steven Dompier, v2.4,
January 1977). At power-up an **ATmega1284** copies the program from the EEPROM into the RAM while it
holds the 8080 in WAIT. When SOLOS shows its prompt, type

    EX 0000

and TARGET runs. A different EEPROM holds a different program.

![The assembled card](docs/images/card-top.jpg)

| | |
|---|---|
| ![The card in a Sol-20](docs/images/card-in-sol20.jpg) | ![TARGET running from the card](docs/images/target-running.jpg) |

Through-hole parts only, two layers, made to look at home in a 1976 machine. The photos show the
first card, a rev A board. The blue shunt in them is parked on one pin of JP2: JP2 is open.

Copyright (C) 2026 by The Byte Attic B.V. Released under the MIT licence: see `LICENSE`. It covers
everything in this repository, hardware files included. The words "All rights reserved" in the board's
silkscreen predate that decision and do not limit the licence.

## Status: read this first

| Revision | What it is | Proven? |
|----------|-----------|---------|
| **A (outdated)** | The board in the photos. Superseded by rev B and kept only as the record of what was built. | **Built and tested** in a Sol-20 in December 2026: it loads and runs TARGET, RELOAD works, and the game ran unattended in its automatic mode without a fault. It only works with one extra part soldered on by hand: **C20, 470 pF, between U8 pin 12 and U8 pin 7** on the solder side. Without it the card corrupts its own RAM. |
| **B** | Rev A with a footprint for C20 and with ground pours on both sides, stitched together with 173 vias. No rev A copper or hole was removed or moved. | **Not manufactured, not tested.** It passes the same automatic checks rev A passed, its Gerbers load correctly in JLCPCB's online viewer, and a layer-by-layer comparison with the fabricated rev A files shows that copper and holes were only added (see [Rev A to rev B](#rev-a-to-rev-b)). |

**Order rev B.** The rev A Gerbers are outdated: they are in the repository only because rev A is the
board that was actually built and tested, and whoever orders them must add C20 by hand. The circuit,
the parts, the firmware and the EEPROM image are the same for both.

What "tested" covers: one card, in one Sol-20, as the only card in the backplane, at the stock
2.045 MHz clock, with an ATmega1284-PU. Not tested: other S-100 machines, other cards beside it, the
Sol's faster clock options, the ATmega1284P, EPROMs instead of the EEPROM, and the PRDY and JP2 jumper
options.

## Contents

| Path | What it is |
|------|-----------|
| `hardware/s100-program-card-gerbers.zip` | **Rev B** Gerbers and Excellon drill files (plated and non-plated) for JLCPCB |
| `hardware/rev-A/s100-program-card-rev-A-gerbers-OUTDATED.zip` | **Outdated.** Rev A Gerbers, exactly as fabricated and tested: no C20 footprint, no ground pour. For reference; order rev B |
| `hardware/s100-program-card.kicad_pcb` | rev B as a KiCad 8 board, for viewing (the Gerbers are the reference: teardrops are plain polygons and the ground pour is a set of GND track segments, not a KiCad zone, so KiCad's own DRC complains) |
| `hardware/schematic.pdf` | net-label schematic, 2 sheets |
| `hardware/bom.csv` | bill of materials with manufacturer part numbers |
| `hardware/images/` | renders of both sides of rev B, per-layer track views, a 1:1 outline for the fit check |
| `firmware/ProgramLoader/` | ATmega1284 firmware (Arduino IDE + MightyCore) |
| `tools/targ_28c64.bin`, `tools/targ_27c256.bin` | ready-made EEPROM images of TARGET |
| `tools/ent2bin.py`, `tools/targ.ent` | turns a SOLOS `EN` listing into an EEPROM image |
| `tools/memtest.ent` | a 126-byte RAM test for fault-finding (see [Troubleshooting](#troubleshooting)) |
| `source/` | the Python that generated and checked the board; `source/build.sh` rebuilds everything |
| `docs/verification-report.txt` | the hardware test of rev A, the output of the checks on rev B, and what was verified against outside sources |
| `docs/images/` | photos of the first card |

## Build one: step by step

You need a soldering iron, a multimeter, an **Arduino Uno** (used once, as the ISP programmer), a
**5 V USB-serial adapter with the 6-pin FTDI pinout and male pins** (J2 is a socket; an adapter with a
female header, such as the FTDI Basic, needs a 6-pin male-male header in between), an **EPROM
programmer** that handles the AT28C64B (for example an XGecu TL866II+ or T48), a bench supply that
gives 8-9 V, and a PC with the Arduino IDE.

The memories, the ATmega and the logic ICs are CMOS parts: handle them with the usual precautions
against static.

### 1. Check the fit

Print `hardware/images/fit-check-1to1.pdf` on A4 landscape at 100 % (check the 10 mm scale bar) and
lay an S-100 card from your Sol on it. The finger tab and the contacts must coincide. The card is
254.0 x 137.8 mm overall: 10 x 5.125 in plus a 0.3 in finger tab. Details are in
[Card geometry](#card-geometry).

### 2. Order the board

Upload `hardware/s100-program-card-gerbers.zip` to JLCPCB. Settings, as used for the rev A boards in
the photos:

* 2 layers, FR-4, **1.6 mm**, 1 oz copper, green solder mask, white silkscreen
* dimensions 254 x 137.79 mm (JLCPCB reads this from the file)
* surface finish **ENIG**
* **gold fingers: yes**, **45° finger chamfer: yes**

Everything else stays at its default. The finger copper stops 0.8 mm short of the tab edge and the
whole finger area is free of solder mask, as JLCPCB requires. If they ask: the bevel is 0.4-0.5 mm x
45° on both faces of the tab's bottom edge. The drill files are split into PTH and NPTH; the two NPTH
holes are the 3.2 mm card-ejector holes.

### 3. Buy the parts

`hardware/bom.csv` lists every part with a manufacturer part number. Points that matter:

* **U1** is an ATmega1284-PU (tested) or an ATmega1284P-PU (should work the same; not tested).
* **U7 must be a 74LS244**, not HCT. The Sol loads each data line with 330 Ω to +5 V and 680 Ω to
  ground, and only a 24 mA driver pulls that low.
* **U10 must be a 74AHCT04** and U8 a 74HCT20. A 74LS04 and a 74HC14 were tried in U10 and both fail.
* **C20 is 470 pF**, ceramic. The tested card has about 480 pF. Larger values were not tested, and the
  capacitor delays the end of the write strobe, so do not go higher.
* The 100 nF capacitors come in two lead spacings: 5 mm for C1-C6, C8-C11 and C18, and 2.5 mm for C7,
  C12, C13 and C19. C20 is 2.5 mm. There is no C16 or C17: they were the load capacitors of a crystal
  that the oscillator module replaced.
* C14 and C15 are the same 22 µF/35 V part. The board marks C15 "22u/16V", which is the least it
  needs.
* **J2** is a Samtec SSW-106-02-S-S-RA, a right-angle *socket*.
* **X1** is a 16 MHz 5 V HCMOS/TTL oscillator in the full-size 14-pin DIP can, not a crystal. Any
  such oscillator with pin 7 = ground, pin 8 = output, pin 14 = +5 V fits, provided its pin 1 is
  either unconnected or an active-high enable: the board ties pin 1 to +5 V.
* Use sockets for U1, U2, U3 and U12. Sockets for U4-U11 are optional.

### 4. Solder

Work from the lowest parts to the tallest: resistors and D1, IC sockets, ceramic capacitors, Q1, pin
headers, SW1, the LEDs, X1, J2, C14 and C15, and PS1 last. Nothing may stand more than 12.7 mm
(0.5 in) above the board. Orientation:

* **LEDs: the square pad is the cathode** (the short lead, the flat on the rim). The silkscreen does
  not mark it, and the LED on the first card went in backwards. A reversed LED simply stays dark.
* **D1**: the cathode band faces up, away from the fingers.
* **C14, C15**: the square pad is +. The leads are 2.0 mm apart and the holes 2.54 mm: spread them
  slightly and seat the cans flush.
* **PS1** (Traco TSR 1-2450): the front of the module, the face with the dot and the pin numbers,
  points towards the gold fingers. The silkscreen marks that side FRONT. Pin 1 (+Vin, square pad, IN)
  is then on the left. Fitted the other way round it is destroyed and puts +8 V on the +5 V rail.
* **Q1** (2N3904): flat face towards the fingers, as the silkscreen shows.
* **ICs**: U1 has its notch at the top; every other IC has its notch on the left. X1 has its pin 1
  (the dot, and the one sharp corner of the can) at the top left.
* **J2**: the socket lies on the board with its opening at the top edge. **J3, JP1, JP2** are plain
  2.54 mm pin headers.
* **SW1** sits with its linked pin pairs vertical.
* **C20**:
  * *Rev B:* it goes in its footprint above U8.
  * *Rev A:* there is no footprint. Solder it on the solder side, directly between **U8 pin 12 and U8
    pin 7**, with short leads. Looking at the solder side with the fingers towards you, U8 is the
    left-most IC of the row nearest the fingers; pin 7 is the left end of its row nearer the fingers,
    and pin 12 is the third pin from the right in its other row. Check with the schematic before you
    solder. (On rev B you may fit the capacitor this way instead of using the footprint: it is the
    arrangement that was tested.)
* **JP1**: put the shunt on 1-2 (XRDY, the left two pins). Leave **JP2** open.

If you use sockets, do not plug in the ICs yet.

### 5. Program the EEPROM

1. Put a blank AT28C64B in your EPROM programmer and select the device **AT28C64B**.
2. Load `tools/targ_28c64.bin` (8192 bytes, SHA-1 `23ee620a2bdbf9ba1ca7661e8c63cc3472fb885e`).
3. Program and verify.

A 27C64 should take the same file and a 27C256 `tools/targ_27c256.bin`; neither was tried.

### 6. First power-up, on the bench

The card takes its power from the S-100 +8 V contacts. **There is no reverse-polarity protection:
reversed, PS1 and C14 are destroyed, current limit or not.** The Sol's own +8 V rail is unregulated
and can sit at 9-11 V; PS1 accepts 6.5 to 36 V.

1. Set the bench supply to 8-9 V with the current limit at about 0.3 A.
2. Clip **plus to contact 1** (component side, the left-hand finger, marked PIN 1) and **minus to
   contact 50** (component side, the right-hand finger). Contacts 51 and 100, behind them on the
   solder side, are the same two nets. These four end contacts are wider than the others.
3. Switch on and measure +5 V between pin 14 (+) and pin 7 (-) of U8 or its socket: 4.9 to 5.1 V. If
   the ICs are soldered in, they are powered now: switch off at once if the supply shows much more
   than 60 mA.
4. Switch off, plug in all the ICs, the programmed EEPROM (U12, notch on the left) and the ATmega,
   and switch on again. The first card draws about 45 mA from 8 V.

### 7. Burn the bootloader

A new ATmega is blank, so this is done once, through the 6-pin ISP header J3, with an Arduino Uno as
the programmer. Do it on the bench, not in the Sol. **X1 must be fitted**: the burn sets the fuses to
the external clock first and then needs that clock.

**a. Turn the Uno into a programmer.** Connect only the Uno to the PC. In the Arduino IDE choose
*Tools > Board > Arduino Uno* and its port, open *File > Examples > 11.ArduinoISP > ArduinoISP*, and
click Upload. This step is easy to miss: without it the burn fails with `programmer is not
responding`. Then unplug the Uno from the PC.

**b. Install MightyCore 2.1.3.** In *Preferences > Additional boards manager URLs* add
`https://mcudude.github.io/MightyCore/package_MCUdude_MightyCore_index.json`. In *Tools > Board >
Boards Manager* find **MightyCore** and pick **version 2.1.3** from its version list: that is the
version the first card was programmed with. Version 3 and later replace the Optiboot bootloader with
Urboot; the firmware compiles against 3.1.0, but burning and uploading with it were not tried.

**c. Wire the Uno to J3**, with the Uno unplugged and the card unpowered. J3 is at the top edge, right of J2. Its pin 1 is the square pad, bottom
left; the odd pins are the bottom row.

| J3 pin | Signal | Uno pin |
|:------:|--------|---------|
| 1 | MISO | D12 |
| 2 | +5 V | leave open |
| 3 | SCK | D13 |
| 4 | MOSI | D11 |
| 5 | /RESET | D10 |
| 6 | GND | GND |

**d. Power the card** from the bench supply as in step 6, and only then plug the Uno into the PC. The
ground wire to the Uno is essential. A powered Uno wired to an unpowered card feeds it through the
signal lines.

**e. Select the target.** In the *Tools* menu:

| Setting | Value |
|---------|-------|
| Board | MightyCore > **ATmega1284** |
| Variant | **1284** or **1284P**, whichever is printed on the chip |
| Clock | **External 16 MHz** |
| BOD | 2.7 V (the default) or 4.3 V |
| Pinout | Standard pinout |
| Bootloader | **Yes (UART0)** |
| Port | the Uno's port |
| Programmer | **Arduino as ISP** |

Leave every other menu at its default.

**f. Click *Tools > Burn Bootloader*.** It takes a minute or two and must end without an error
(`avrdude done. Thank you.`).

If it fails:

* `programmer is not responding` or `not in sync: resp=0x03`: the Uno does not have the ArduinoISP
  sketch (step a), or the wrong port is selected. If step a was done, put a 10 µF capacitor between
  the Uno's RESET (+) and GND (-) pins so that the Uno does not reset itself when the port opens.
* `Device signature = 0x000000` or `Invalid device signature`: no power on the card, or a wiring
  error on J3. If an earlier burn stopped half-way, also check that X1 is fitted.
* `Expected signature for ATmega1284P is 1E 97 05` (or `...1284 is 1E 97 06`): choose the other
  Variant.

The fuses are left as MightyCore sets them. From now on the chip has no clock, and so no ISP and no
bootloader, without X1.

### 8. Upload the sketch

1. Unplug the Uno from J3.
2. Keep the card on the bench supply, JP2 open, and power it before you connect the adapter to the
   PC.
3. Set the adapter to 5 V and plug it into J2. Pin 1 (GND, square pad, marked GND) is on the left and
   DTR on the right.
4. Open `firmware/ProgramLoader/ProgramLoader.ino`. Keep the *Tools* settings of step 7e, but select
   the adapter's port.
5. Click **Upload** (the ordinary upload, not "Upload Using Programmer").
6. Open the Serial Monitor at **115200 baud**. With the EEPROM fitted it prints

       ProgramLoader: TARGET at 0x0, 3650 bytes loaded and verified - EX on the Sol to run

   and **LED1 (green, LOADED)** stays on. LED2 (red, HOLD) only flashes for about 30 ms during the
   copy. Pressing RELOAD prints the line again.

JP2 ties the adapter's 5 V pin to the card's +5 V rail. It only matters while an adapter is plugged
in: it lets the adapter power a card that has no other supply (not tried), and it must be open
whenever an adapter is connected to a card that has its own power.

### 9. Fit it in the Sol

1. Power off. Take out, or disable, every other memory card that answers anywhere in 0000-BFFF: two
   cards on the same address fight on the data bus.
2. Check that the Sol-PC has its **F-G jumper**, which puts PHANTOM* on bus pin 67. The card needs
   it: without it the card answers at address 0000 during the Sol's power-on jump. The jumper is a
   wire link in the boxed area labelled **PHTM**, beside U64 at the end of the keyboard connector J3.
   Fitting it is step 33 of the Sol-PC assembly procedure, so a Sol built to the manual has it.
3. Slide the card into a backplane slot, component side up. The offset finger tab only enters the
   socket one way.
4. Power on. LED1 lights within a second.
5. At the SOLOS prompt type `EX 0000` and RETURN.

![The Sol-20 with the card fitted](docs/images/sol20-with-card.jpg)

**RELOAD** copies the program from the EEPROM into the RAM again. Press it at the SOLOS prompt, then
type `EX 0000`: a program that is running from card RAM while its image is rewritten underneath it
will crash.

`EX 0D1F` runs TARGET's own checksum test, which prints `TARGET CHECKSUM - VERIFIED OK`. It only
passes before the game has run once, because the game patches its own first bytes when it starts. It
ends in a HLT, so reset the Sol afterwards.

Anything that resets the ATmega takes the card off the bus for a moment and reloads the RAM, without
holding the Sol: uploading firmware, ISP, and also just **opening the Serial Monitor**, which pulses
DTR. Do these while the Sol sits in SOLOS, not while it runs from card RAM.

### Troubleshooting

| Symptom | Cause |
|---------|-------|
| LED1 dark, serial monitor says "loaded and verified" | LED1 is in backwards (square pad = cathode) |
| LED1 dark and nothing on the serial monitor | no firmware or bootloader in the ATmega, X1 missing or dead, or no +5 V |
| LED1 blinks fast (5 Hz) | no valid header in the EEPROM: blank, wrong file, or not seated |
| LED1 blinks at 1.25 Hz | the RAM did not read back what was written: U2, the buffers, a solder joint |
| LED1 blinks slowly (0.5 Hz) | the EEPROM contents do not match the checksum in their header |
| The Sol does not reach the SOLOS prompt with the card fitted | another card answers in 0000-BFFF, or the F-G jumper is missing |
| The game starts, then slows down, garbles or crashes | on rev A: C20 is missing. Otherwise U10 is not a 74AHCT04 or U7 is not a 74LS244 |

For a suspected RAM fault, `tools/memtest.ent` is a 126-byte test that runs from the Sol's own RAM.
Type the listing in at the SOLOS prompt (`EN C900`, then the bytes), run it with `EX C900` (it takes
several seconds and returns to SOLOS), then `DU CA00 CA1D`. The dump holds six entries of five bytes:
error count (low, high), last failing address (low, high) and the value read there. The entries are,
in order, the 4 KB regions at 1000, 5000 and 9000 filled with 00, then the same three filled with FE.
All zeros means no errors. The test was checked by disassembly and in an emulator, not on the card.

## Putting another program on the card

`tools/ent2bin.py` reads a SOLOS `EN` listing, the same text you would otherwise send over the serial
link, checks it, and writes the EEPROM image:

    python3 tools/ent2bin.py tools/targ.ent targ_28c64.bin
    python3 tools/ent2bin.py myprog.ent myprog.bin --name MYPROG
    python3 tools/ent2bin.py tools/targ.ent targ_27c256.bin --size 32768

The listing is one `EN aaaa` line followed by `aaaa: bb bb ...` lines, the last one ending in `/`.
The program bytes start at offset 0 of the image. A 16-byte header at 1FF0 holds the magic `SOL1`,
the load address, the length, a 16-bit sum and a 6-character name; unused bytes are FF. The program
can be up to 8176 bytes long and must lie inside 0000-7FFF. For TARGET the tool also re-runs the
game's own checksum routine, so a typing error in the listing is caught before an EEPROM is
programmed. Other programs have no such check: compare the listing carefully.

On U12, pins 1, 26 and 27 are pulled high through 1 kΩ so that a 27C128, 27C256 or 27C512 can be used
(untested): the `--size` option repeats the 8 KB block so that the top copy is the one that is read.

## How it works

* **Bus side.** U4/U5 (74HCT244) buffer A0-A15 onto the card's internal address bus IA. U6 buffers
  DO0-7 onto the internal data bus ID except during memory-read cycles (it is switched by the sMEMR
  status, well before and after the read strobe, so U6 and the SRAM never drive ID at the same time),
  and U7 drives ID back onto DI0-7 during card reads. U7 is a 74LS244 because the Sol-PC ties its DI
  and DO pins together and loads each line with 330 Ω to +5 V and 680 Ω to ground (the sense-switch
  network R64-R79, drawing X-16): pulling a line low takes about 13 mA, inside the LS244's 24 mA and
  outside the HCT244's 6 mA.
  A read is `sMEMR · pDBIN`, and a write is `/pWR · /sOUT`. The card answers 0000-BFFF: U2 covers
  0000-7FFF and U3 covers 8000-BFFF. It stays off C000-FFFF, where the Sol has its ROM, system RAM
  and video RAM.
* **PHANTOM.** The Sol pulls PHANTOM* (pin 67) low during the first four fetches after a reset, so
  that its ROM can answer at page 00 (the power-on jump). The card's decode is gated with PHANTOM*
  (U11a), so it stays silent during those fetches. This relies on the Sol's F-G jumper, which puts
  PHANTOM* on pin 67. R6 only keeps the input high when the card is on the bench.
* **Loader.** While BUSMODE (ATmega PD4) is low, the bus buffers are off and the bus strobes are
  gated off, and the ATmega owns the internal buses: PA and PC drive IA0-14, and PB connects to
  ID0-7. R5 holds IA15 low, which selects U2. The ATmega reads the EEPROM through /ECS (PC7), writes
  the SRAM through /MWE, and reads it back through /MOE to verify it. R2 keeps BUSMODE low while the
  ATmega is in reset, so a blank or held ATmega leaves the bus alone.
* **Strobe gate.** The read/write decode (U8) is enabled by GATE = BUSMODE · (GATE + /HOLD), a latch
  made from the spare gates U9d, U10f and U11d. When the copy is done the ATmega first raises
  BUSMODE, which switches the buffers on, and 5 µs later drops HOLD, which opens the decode and
  releases the Sol. This matters because an 8080 that is stalled in a write cycle keeps pWR* low:
  without the gate the SRAM would see a write strobe at a stale address at the moment of hand-over.
* **Holding the Sol.** During the copy, PD3 (HOLD) turns Q1 on, which pulls the selected RDY line
  low so that the 8080 waits. JP1 picks the line: 1-2 = XRDY (pin 3), 2-3 = PRDY (pin 72). On a Sol
  use XRDY only: the Sol drives PRDY push-pull (U71, drawing X-15) and Q1 cannot win that fight, so
  the Sol would not be held during a reload. The PRDY position is for other S-100 machines and is
  untested. Copying and verifying TARGET holds the Sol for about 30 ms.
* **Clock.** X1 drives XTAL1 directly: no crystal, no load capacitors.
* **Power.** A Traco TSR 1-2450 switching module makes +5 V from the S-100 +8 V rail (contacts 1 and
  51), so there is no linear regulator and no heatsink.
* **C20.** The write strobe reaches U8 pin 12 as WR, a line that idles low and crosses the whole
  board from U10 on a track about 225 mm long. In the Sol that line carried bursts of about 1 V at the clock rate,
  close enough to the 74HCT20's switching point that some were taken for write strobes: a cell that
  had only been read was overwritten with FF. C20 holds the pin to U8's own ground. With it the
  bursts measure about 0.5 V at the pin, and the fault is gone. It also delays the trailing edge of
  the write strobe by roughly 30 ns. By calculation that leaves about 100 ns of margin with typical
  parts and about 35 ns in the worst case at the Sol's stock 2.045 MHz, which is why a larger value,
  or a faster CPU clock, is not recommended without testing.

  The source of the bursts was not pinned down. The two candidates are crosstalk from the address and
  strobe lines that run beside WR for 140 mm with no ground plane underneath, and a shift between the
  grounds of U10 and U8 at the moment U7 lets go of the Sol's terminated data lines (about 100 mA).
  Either would produce exactly what was seen.

## Rev A to rev B

Rev B exists so that C20 no longer has to be soldered on by hand, and to give the board the ground
copper it should have had. It has not been built, so nothing that works on rev A was touched:

1. **C20 has a footprint**, directly above U8 pin 12, on the WR track itself. Its ground pad has its
   own 0.65 mm track round the end of U8 to pin 7, on the solder side, so the capacitor returns to
   the same pin as the hand-fitted one. That path is about twice as long as the hand-fitted one,
   which is why the hand-fitted arrangement remains an option on rev B.
2. **Ground pours on both sides**, about 40 % of each side, tied together by 173 stitching vias: a
   7.62 mm lattice wherever both sides have pour, and extra ones where the lattice does not fit.
   * The pour keeps at least 0.5 mm from every other net and 0.6 mm from *every* pad, ground pads
     included. No pad sits in the pour, so soldering is as on rev A.
   * It joins ground only where it flows over ground tracks, and through the stitching vias. A piece
     of pour was kept only if it lies on a ground track or is held by at least two vias; the rest was
     dropped. Two small pieces beside U8 lie on C20's own ground track and nothing else.
   * It stays 3.5 mm from the side edges (card guides), 2 mm from the top edge, 1 mm above the
     fingers, out from under PS1, and off the component side under X1.
   * Stitching vias are ordinary tented vias, clear of all silkscreen, not under any part other than
     the DIP ICs, and not near the fingers.
   * In the Gerbers it is drawn with plain line strokes, the same construct as the tracks.
3. The silkscreen says REV B, and C20 has a legend.

Compared layer by layer with the rev A Gerbers: no copper was removed anywhere and no plated hole was
removed or moved; the board outline, the non-plated holes and the solder-mask openings other than
C20's two pads are identical; the silkscreen differs only in the two REV legend lines and C20's
outline and legend. A rebuild from a fresh clone of this repository reproduces the Gerbers byte for
byte.

**What rev B does not do.**

* *The WR track was not moved.* The solder-side bus channel between the two IC rows is full, at
  1.27 mm pitch, so the track cannot be given more room without re-routing the channel. Exchanging
  its lane with another control line was tried and then withdrawn: the only lanes available would
  have taken WR away from the address line IA14 but nearer to the read-strobe lines, which switch at
  the end of every card read. With no ground plane under the channel, one or two lanes more or less
  change the coupling by a few tens of percent at best, and it cannot be said in which direction the
  fault would move. An untested board is not the place for that trade.
* *There is no pour in that bus channel.* It is solid with tracks. The pour covers the component
  side above it only in strips between the vertical tracks. A real fix for the channel needs four
  layers or a new layout.
* *C20 is still required.* Nothing in rev B is claimed to make it unnecessary. The pour gives the
  ground currents of U7 and U8 a wider path, which should help if the ground shift is the cause, but
  that is an expectation, not a measurement.

Three corrections to the documentation were made at the same time and apply to both revisions. The
bill of materials had the part numbers of the 2.5 mm and 5 mm 100 nF capacitors exchanged, and listed
a part number for C15 that does not exist. The firmware notes used to ask for a clock-fuse change
after burning the bootloader; the first card was built without it and runs, so the step is gone.

## Verification

`docs/verification-report.txt` has the record of the hardware test of rev A, the output of the
automatic checks on rev B, and the list of what was checked by hand against outside sources. In
short:

* **Connectivity and clearance** are read back from the Gerbers themselves: every net in one piece,
  no shorts, no copper without a net, smallest clearance 0.2 mm, drill file matching the pads.
* **JLCPCB's 2-layer rules**, again measured on the Gerbers.
* **A logic simulation** of the decode, the hand-over and the loader, 32 checks.
* **Outside sources**: the S-100 and Sol signals against the Sol-PC drawings X-14 to X-16; footprints
  against the KiCad standard library and, for PS1, J2, SW1 and X1, the manufacturers' drawings; the
  card outline against a Processor Technology 32KRA-1 by ruler.
* **Independent review**: rev B's Gerbers were re-parsed and re-measured twice with separately
  written code, the second time on the published files, and the build guide and the electrical
  reasoning were reviewed adversarially. The report lists what those reviews found and what was
  changed.

The simulation has no timing and no analogue behaviour. It did not predict the fault that C20 fixes;
the oscilloscope did.

## Card geometry

The card is 10.000 x 5.125 in plus a 0.300 in finger tab (5.425 in overall), with 50 contacts per
side on a 0.125 in pitch, contact 51 behind contact 1. Seen from the component side with the fingers
down, contact 1 is 1.6375 in and contact 50 is 7.7625 in from the left edge. The tab is 6.350 in wide
(1.525 to 7.875 in), for the 6.375 in slot of an S-100 edge connector. The finger pads are 1.7 mm
wide; the four end contacts (1, 50, 51, 100: +8 V and ground) are widened outwards to 0.35 mm from
the tab's side edges, as on original cards.

The contact positions come from a scan of a 1977 PolyMorphic S-100 card, an independent KiCad S-100
footprint and IEEE-696. The height, the finger width and the tab position were then checked against a
Processor Technology 32KRA-1 from a Sol-20: laid on the 1:1 print, its contacts and tab coincide with
the drawing, and by ruler it measures 130-130.5 mm from the finger root to the top edge, 138 mm
overall and 254-254.5 mm long. The fabricated rev A boards fit the Sol's socket and card guides.

No copper is closer than 3.5 mm to the left and right edges (4.5 mm on rev A). The ejector holes are
3.2 mm, 0.25 in from the sides and 0.2 in from the top.

## Regenerating the board files

The board was generated by the Python in `source/` (numpy, scipy, Pillow, matplotlib, scikit-image):

    cd source && ./build.sh

`build.sh` starts from `layout_S.routed.json`, the routing of record, and runs `cleanup.py` (tidies
the routing, adds teardrops), `pour.py` (ground pours and stitching vias), `export.py` (Gerbers,
drill files, KiCad board), `check.py` and `drc.py` (which read the Gerbers back), `render.py`,
`schematic.py`, `bom.py` and `simulate.py`. It stops at the first failed check.

`design.py` holds the netlist, the placement and the outline. `route.py` is the autorouter that
produced the first layout; **do not run it again**, because a fresh run gives a different board that
nobody has reviewed. Rev B's routing of record is rev A's with C20 added.
