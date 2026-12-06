// ProgramLoader - firmware for the Sol-20 Program Card (S-100 48K SRAM + EEPROM program loader)
// Copyright (c) 2026 by The Byte Attic B.V.
//
// Board:   ATmega1284P-PU or ATmega1284-PU (DIP-40), clocked by X1, a 16 MHz HCMOS oscillator
//          (CTS MXO45, full-size 14-DIP can) driving XTAL1.  Arduino IDE with MightyCore:
//          Tools > Board > MightyCore > ATmega1284, Variant 1284P or 1284 (must match the chip:
//          signature 1E 97 05 / 1E 97 06), Pinout: Standard, Clock: External 16 MHz,
//          Bootloader: Yes (UART0), BOD 2.7 V (default) or 4.3 V.  "Burn Bootloader" once over ISP (J3).
// Fuses:   leave them as "Burn Bootloader" sets them.  MightyCore's "External 16 MHz" setting (lfuse 0xF7,
//          meant for a crystal) also runs from the oscillator module driving XTAL1: that is how the first
//          card was built and tested.  (lfuse 0xE0, "external clock", is the textbook setting for a driven
//          XTAL1 and should work too, but it was not tried.)
// Upload:  FTDI-style USB-serial adapter on J2 (bootloader), or ISP on J3.
//
// The program image is NOT in this firmware: it lives in the AT28C64B EEPROM (U12, socketed),
// written with tools/ent2bin.py and an EPROM programmer.  Swapping the EEPROM swaps the program.
//
// What it does, at power-up and whenever RELOAD (SW1) is pressed:
//   1. pull the S-100 RDY line low through Q1 (JP1 selects PRDY pin 72 or XRDY pin 3): the 8080 waits;
//   2. take the card off the bus (BUSMODE low: S-100 buffers off, bus read/write decode gated off);
//   3. read the header at EEPROM 1FF0, copy <length> bytes EEPROM 0000.. -> SRAM <load address>..,
//      read the SRAM back and compare with the EEPROM and the header's checksum;
//   4. give the SRAM back to the S-100 bus (BUSMODE high), then drop HOLD: that opens the strobe gate
//      (GATE = BUSMODE & (GATE | /HOLD)) and releases RDY.
// Then type  EX 0000  in SOLOS.  (EX 0D1F runs TARGET's own checksum test - "VERIFIED OK" - which only
// passes before the game has run once, because the game patches its own first bytes.)
//
// LED1 (green, LOADED): on = image in SRAM and verified; fast blink (5 Hz) = EEPROM header invalid;
//                       medium blink (1.25 Hz) = SRAM verify failed; very slow blink (0.5 Hz) = EEPROM
//                       data does not match the header checksum.
// The copy + verify of TARGET holds the Sol for about 30 ms.  Uploading new firmware (DTR auto-reset)
// or ISP resets the MCU, which drops the card off the bus without a HOLD: do it while the Sol sits in
// SOLOS, not while it runs from card RAM; the image is reloaded after the upload anyway.
// LED2 (red, HOLD) is wired to the HOLD line itself: on while the Sol is held in WAIT.
//
// Direct port access throughout (AVR port bits, not Arduino pin numbers).

// ---- port map (must match the schematic) --------------------------------------------------
//  PORTA PA0..PA7  -> IA0..IA7   internal (card-side) address bus
//  PORTC PC0..PC6  -> IA8..IA14  (IA15 is pulled low by R5 while the bus buffers are off)
//  PORTC PC7       -> /ECS: EEPROM /CE + /OE (R11 pull-up)
//  PORTB PB0..PB7  <-> ID0..ID7  internal data bus (also ISP MOSI/MISO/SCK on PB5..PB7)
//  PORTD PD0/PD1      UART (bootloader / status messages, 115200 baud)
//  PORTD PD2       <- /RELOAD push-button (to GND, internal pull-up)
//  PORTD PD3       -> HOLD: high = Q1 on = RDY low; also drives LED2
//  PORTD PD4       -> BUSMODE: high = card on the S-100 bus (R2 pulls low)
//  PORTD PD5       -> /MWE: MCU write strobe to the SRAM (R4 pull-up)
//  PORTD PD6       -> /MOE: MCU read strobe to the SRAM (R3 pull-up)
//  PORTD PD7       -> LED1 LOADED (green)

#define PD_RELOAD  _BV(PD2)
#define PD_HOLD    _BV(PD3)
#define PD_BUSMODE _BV(PD4)
#define PD_MWE     _BV(PD5)
#define PD_MOE     _BV(PD6)
#define PD_LED_OK  _BV(PD7)
#define PC_ECS     _BV(PC7)

#define HDR_ADDR   0x1FF0u          // header position in the 8 KB EEPROM block

// Declared before the first function: the Arduino IDE puts its generated prototypes above the first function.
enum Result { LOADED_OK = 0, BAD_HEADER = 1, BAD_VERIFY = 2, BAD_SUM = 3 };

static void jtagOff() {             // PC2..PC5 are JTAG pins unless JTAG is disabled
  uint8_t sreg = SREG;
  cli();                            // the two writes must not be separated by an interrupt
  uint8_t m = MCUCR | _BV(JTD);     // JTD must be written twice within 4 cycles:
  MCUCR = m;                        // two back-to-back OUTs, independent of compiler output
  MCUCR = m;
  SREG = sreg;
}

static void busMode(bool on) {
  if (on) {                         // MCU lines high-Z, strobes inactive, then hand over
    DDRA = 0x00; PORTA = 0x00;
    DDRB = 0x00; PORTB = 0xFF;      // ID: weak pull-ups stay on, so ID never floats when nobody drives it
    PORTC = PC_ECS; DDRC = PC_ECS;  // EEPROM deselected
    PORTD |= PD_MWE | PD_MOE;
    PORTD |= PD_BUSMODE;
  } else {
    PORTD &= ~PD_BUSMODE;           // S-100 buffers off, bus decode gated off
    PORTD |= PD_MWE | PD_MOE;
    PORTC = PC_ECS; DDRC = 0xFF;    // MCU drives IA8..IA14, /ECS high
    DDRA = 0xFF;                    // MCU drives IA0..IA7
    DDRB = 0x00; PORTB = 0xFF;      // ID: input with pull-ups, so it never floats between accesses
  }
}

static inline void setAddr(uint16_t a) {
  PORTA = a & 0xFF;
  PORTC = (PORTC & PC_ECS) | ((a >> 8) & 0x7F);
}

static uint8_t eepromRead(uint16_t a) {          // AT28C64B-15: 150 ns access
  setAddr(a);
  DDRB = 0x00; PORTB = 0xFF;
  PORTC &= ~PC_ECS;
  __asm__ __volatile__("nop\n\tnop\n\tnop\n\tnop\n\tnop\n\tnop\n\t");   // 6 x 62.5 ns
  uint8_t v = PINB;
  PORTC |= PC_ECS;
  return v;
}

static void sramWrite(uint16_t a, uint8_t v) {
  setAddr(a);
  DDRB = 0xFF; PORTB = v;
  PORTD &= ~PD_MWE;                 // /WE low about 250 ns (the SRAM needs 45); U11 (AHCT08) adds ~10 ns
  __asm__ __volatile__("nop\n\tnop\n\t");
  PORTD |= PD_MWE;
  DDRB = 0x00; PORTB = 0xFF;
}

static uint8_t sramRead(uint16_t a) {
  setAddr(a);
  DDRB = 0x00; PORTB = 0xFF;
  PORTD &= ~PD_MOE;
  __asm__ __volatile__("nop\n\tnop\n\tnop\n\tnop\n\t");   // 250 ns for a 55/70 ns SRAM + U11 (AHCT08)
  uint8_t v = PINB;
  PORTD |= PD_MOE;
  return v;
}

static uint16_t gBase, gLen;
static char gName[7];

static Result loadImage() {
  PORTD |= PD_HOLD;                 // Sol to WAIT
  delayMicroseconds(20);            // a bus cycle in progress completes; the next one waits in T2
  busMode(false);
  Result r = LOADED_OK;
  uint8_t h[16];
  for (uint8_t i = 0; i < 16; i++) h[i] = eepromRead(HDR_ADDR + i);
  gBase = h[4] | (h[5] << 8);
  gLen  = h[6] | (h[7] << 8);
  uint16_t want = h[8] | (h[9] << 8);
  for (uint8_t i = 0; i < 6; i++) gName[i] = (h[10 + i] >= 32 && h[10 + i] < 127) ? h[10 + i] : '?';
  gName[6] = 0;
  bool hdrOk = h[0] == 'S' && h[1] == 'O' && h[2] == 'L' && h[3] == '1' && gLen > 0 && gLen <= HDR_ADDR &&
               (uint32_t)gBase + gLen <= 0x8000u;              // MCU reaches bank 0 only (0000-7FFF)
  if (!hdrOk) {
    r = BAD_HEADER;
  } else {
    uint16_t sum = 0;
    for (uint16_t i = 0; i < gLen; i++) {
      uint8_t v = eepromRead(i);
      sum += v;
      sramWrite(gBase + i, v);
    }
    if (sum != want) r = BAD_SUM;
    for (uint16_t i = 0; i < gLen && r == LOADED_OK; i++)
      if (sramRead(gBase + i) != eepromRead(i)) r = BAD_VERIFY;
  }
  // Hand-over order matters (hardware strobe gate, U9d/U10f/U11d): BUSMODE first switches the address and data
  // buffers on while HOLD still keeps the read/write decode closed; dropping HOLD then opens the decode and
  // releases the Sol.  Never drop HOLD before BUSMODE is high.
  busMode(true);
  delayMicroseconds(5);
  PORTD &= ~PD_HOLD;                // open the strobe gate and release the Sol
  return r;
}

static Result state;

static void report() {
  Serial.print(F("ProgramLoader: "));
  if (state == BAD_HEADER) { Serial.println(F("no valid program header in the EEPROM (1FF0)")); return; }
  Serial.print(gName); Serial.print(F(" at 0x")); Serial.print(gBase, HEX);
  Serial.print(F(", ")); Serial.print(gLen); Serial.print(F(" bytes"));
  if (state == LOADED_OK)           Serial.println(F(" loaded and verified - EX on the Sol to run"));
  else if (state == BAD_SUM) Serial.println(F(" - EEPROM CHECKSUM WRONG (header sum does not match the data)"));
  else                       Serial.println(F(" - SRAM VERIFY FAILED"));
}

void setup() {
  jtagOff();
  PORTD = PD_MWE | PD_MOE | PD_RELOAD | _BV(PD0);   // pull-ups on /RELOAD and RXD; HOLD, BUSMODE, LED low
  DDRD  = PD_HOLD | PD_BUSMODE | PD_MWE | PD_MOE | PD_LED_OK;
  PORTC = PC_ECS; DDRC = PC_ECS;
  Serial.begin(115200);
  state = loadImage();
  report();
}

void loop() {
  static uint32_t t = 0;
  uint16_t period = state == BAD_HEADER ? 100 : (state == BAD_SUM ? 1000 : 400);
  if (state == LOADED_OK) PORTD |= PD_LED_OK;
  else if (millis() - t > period) { t = millis(); PORTD ^= PD_LED_OK; }

  if (!(PIND & PD_RELOAD)) {                    // RELOAD: debounce, restore the pristine image
    delay(30);
    if (!(PIND & PD_RELOAD)) {
      PORTD &= ~PD_LED_OK;
      state = loadImage();
      report();
      while (!(PIND & PD_RELOAD)) delay(10);
    }
  }
}
