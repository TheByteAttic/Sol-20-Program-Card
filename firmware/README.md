# Firmware

`ProgramLoader/ProgramLoader.ino` is the sketch for the card's ATmega1284. At power-up, and whenever
RELOAD is pressed, it

1. pulls the S-100 RDY line low, so the 8080 waits;
2. takes the card off the bus;
3. reads the header at 1FF0 in the EEPROM, copies the program into the RAM, reads the RAM back and
   compares it;
4. gives the RAM back to the bus and releases the 8080.

For TARGET that takes about 30 ms. The program itself is not in the firmware: it is in the EEPROM
(see [`tools/`](../tools/)).

How to burn the bootloader and upload the sketch is in the main README, steps
[7](../README.md#7-burn-the-bootloader) and [8](../README.md#8-upload-the-sketch).

![LEDs, RELOAD, J2 and J3](../docs/images/card-controls.jpg)

From left to right: LED1 (LOADED), LED2 (HOLD), the RELOAD button, JP2 (open; the shunt is parked on
one pin), J2 for the USB-serial adapter and J3 for ISP.

## Arduino IDE settings

| Setting | Value |
|---------|-------|
| Core | MightyCore **2.1.3** (the version the first card was programmed with) |
| Board | ATmega1284 |
| Variant | 1284 (tested) or 1284P, to match the chip |
| Clock | External 16 MHz |
| Pinout | Standard pinout |
| Bootloader | Yes (UART0) |
| Serial monitor | 115200 baud |

## What the card tells you

| LED1 (green) | Serial message | Meaning |
|--------------|----------------|---------|
| on | `TARGET at 0x0, 3650 bytes loaded and verified - EX on the Sol to run` | image in RAM and verified |
| 5 Hz | `no valid program header in the EEPROM (1FF0)` | EEPROM blank, wrong file or not seated |
| 1.25 Hz | `SRAM VERIFY FAILED` | the RAM did not read back what was written |
| 0.5 Hz | `EEPROM CHECKSUM WRONG` | the EEPROM data does not match its header |

LED2 (red) is wired to the HOLD line: it is on while the Sol is held.

## Pins

| ATmega port | Card signal |
|-------------|-------------|
| PA0-PA7 | IA0-IA7, internal address bus |
| PC0-PC6 | IA8-IA14 |
| PC7 | /ECS, EEPROM chip and output enable |
| PB0-PB7 | ID0-ID7, internal data bus (PB5, PB6 and PB7 are also MOSI, MISO and SCK on J3) |
| PD0, PD1 | RXD, TXD on J2 |
| PD2 | /RELOAD, the push-button |
| PD3 | HOLD: Q1 pulls RDY low, LED2 |
| PD4 | BUSMODE: low = the ATmega owns the card's buses |
| PD5, PD6 | /MWE, /MOE: RAM write and read strobes from the ATmega |
| PD7 | LED1 |
