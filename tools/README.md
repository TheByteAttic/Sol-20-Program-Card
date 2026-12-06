# Tools

| File | What it is |
|------|-----------|
| `targ_28c64.bin` | EEPROM image of TARGET for an AT28C64B (8192 bytes): program this into U12 |
| `targ_27c256.bin` | the same block repeated four times, for a 27C256 (untested) |
| `targ.ent` | TARGET as a SOLOS `EN` listing, the source of both images |
| `ent2bin.py` | converts an `EN` listing into an EEPROM image |
| `memtest.ent` | a 126-byte RAM test, typed in at the SOLOS prompt, for fault-finding |

![TARGET running from the card](../docs/images/target-running.jpg)

## Making an image

    python3 ent2bin.py targ.ent targ_28c64.bin
    python3 ent2bin.py myprog.ent myprog.bin --name MYPROG
    python3 ent2bin.py targ.ent targ_27c256.bin --size 32768

The listing is one `EN aaaa` line followed by `aaaa: bb bb ...` lines, the last one ending in `/`.
On a data line the tool refuses anything that is not a hex byte, so a stray character cannot silently
add or drop a byte; whatever follows the `/` on that last line is ignored, and a data line after it
is an error. The program may be up to 8176 bytes long and must lie inside 0000-7FFF, and the name is
at most 6 characters.

Image layout (8 KB block):

| Offset | Content |
|--------|---------|
| 0000 | the program bytes, exactly as they go into the Sol's memory |
| 1FF0 | `SOL1` |
| 1FF4 | load address, low byte first |
| 1FF6 | length in bytes, low byte first |
| 1FF8 | 16-bit sum of the program bytes, low byte first |
| 1FFA | name, 6 ASCII characters |

Unused bytes are FF. For TARGET the tool also re-runs the game's own checksum routine, so a typing
error in `targ.ent` would be caught. Other programs have no such check.

`targ_28c64.bin` has the SHA-1 `23ee620a2bdbf9ba1ca7661e8c63cc3472fb885e`.

## The RAM test

At the SOLOS prompt type in `memtest.ent` (`EN C900`, then the bytes), run it with `EX C900` and,
when the prompt returns after several seconds, `DU CA00 CA1D`. The dump holds six entries of five
bytes: error count (low, high), last failing address (low, high), value read. In order: the 4 KB
regions at 1000, 5000 and 9000 filled with 00, then the same three filled with FE. All zeros means no
errors. It was checked by disassembly and in an emulator, not on the card.
