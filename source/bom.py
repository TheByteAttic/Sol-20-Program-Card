# Copyright (c) 2026 by The Byte Attic B.V.
"""Bill of materials (one card) -> ../hardware/bom.csv, grouped by manufacturer part number."""
import csv
from design import PARTS

EXTRA = [  # sockets and loose items (not footprints)
    ('XU1', 'DIP-40 socket 600 mil (turned pin)', 'Mill-Max', '110-43-640-41-001000', 1),
    ('XU2,XU3,XU12', 'DIP-28 socket 600 mil (turned pin)', 'Mill-Max', '110-43-628-41-001000', 3),
    ('XU4-XU7', 'DIP-20 socket 300 mil (turned pin), optional', 'Mill-Max', '110-43-320-41-001000', 4),
    ('XU8-XU11', 'DIP-14 socket 300 mil (turned pin), optional', 'Mill-Max', '110-43-314-41-001000', 4),
    ('JP1,JP2', 'jumper shunt 2.54 mm', 'Sullins', 'QPC02SXGN-RC', 2),
]
SUPPLIER = {   # Mouser part numbers where unambiguous
    'SN74HCT244N': '595-SN74HCT244N', 'SN74LS244N': '595-SN74LS244N', 'CD74HCT20E': '595-CD74HCT20E', 'SN74HCT00N': '595-SN74HCT00N',
    'SN74AHCT04N': '595-SN74AHCT04N', 'SN74AHCT08N': '595-SN74AHCT08N', 'AS6C62256-55PCN': '913-AS6C62256-55PCN',
    'ATMEGA1284P-PU': '556-ATMEGA1284P-PU', 'AT28C64B-15PU': '556-AT28C64B15PU', 'TSR 1-2450': '495-TSR-1-2450',
    '2N3904TA': '512-2N3904TA', '1N4148': '512-1N4148', 'SSW-106-02-S-S-RA': '200-SSW10602SSRA',
}
MFR = {'SN74HCT244N': 'Texas Instruments', 'SN74LS244N': 'Texas Instruments', 'CD74HCT20E': 'Texas Instruments', 'SN74HCT00N': 'Texas Instruments',
       'SN74AHCT04N': 'Texas Instruments', 'SN74AHCT08N': 'Texas Instruments', 'AS6C62256-55PCN': 'Alliance Memory',
       'ATMEGA1284-PU': 'Microchip', 'AT28C64B-15PU': 'Microchip', 'TSR 1-2450': 'Traco Power',
       '2N3904TA': 'onsemi', '1N4148': 'onsemi', 'K104K15X7RF5TL2': 'Vishay', 'K220J15C0GF5TL2': 'Vishay',
       'EEU-FC1V220': 'Panasonic', 'ECS-160-20-4X': 'ECS',
       'MFR-25FBF52-10K': 'YAGEO', 'MFR-25FBF52-4K7': 'YAGEO', 'MFR-25FBF52-1K': 'YAGEO',
       'WP7113GD': 'Kingbright', 'WP7113ID': 'Kingbright', '1825910-6': 'TE Connectivity',
       'PREC003SAAN-RC': 'Sullins', 'PREC002SAAN-RC': 'Sullins', 'PREC006SAAN-RC': 'Sullins', 'SSW-106-02-S-S-RA': 'Samtec', 'MXO45-3C-16M0000': 'CTS', 'K104K15X7RF5TH5': 'Vishay', 'K471K15X7RF5TL2': 'Vishay',
       'TSW-103-07-G-D': 'Samtec'}

def main(out='../hardware/bom.csv'):
    groups = {}
    for ref, p in PARTS.items():
        if ref.startswith('P') and ref[1:].isdigit():
            continue
        key = (p['mpn'], p['value'])
        groups.setdefault(key, []).append(ref)
    def sortkey(r):
        pre = r.rstrip('0123456789'); num = r[len(pre):]
        return (pre, int(num) if num else 0)
    rows = []
    for (mpn, val), refs in sorted(groups.items(), key=lambda kv: sortkey(sorted(kv[1], key=sortkey)[0])):
        refs = sorted(refs, key=sortkey)
        if len(refs) == 1:
            desc = PARTS[refs[0]]['desc']
        else:
            desc = {'R': 'metal film resistor 1/4 W 1 %, 0.4 in', 'C': 'ceramic disc capacitor',
                    'U': PARTS[refs[0]]['desc']}.get(refs[0][0], PARTS[refs[0]]['desc'])
            if refs[0].startswith('U2'): desc = 'SRAM 32K x 8, 55 ns, banks 0 / 1'
            if refs[0] == 'U4': desc = 'octal buffer: address (U4, U5), data-out (U6)'
            if refs[0] == 'C1': desc = 'X7R ceramic, 5 mm lead spacing, decoupling (C18: auto-reset)'
            if refs[0] == 'C7': desc = 'X7R ceramic, 2.5 mm lead spacing, decoupling'
        rows.append([','.join(refs), len(refs), val, desc, MFR.get(mpn, ''), mpn])
    for refs, desc, mfr, mpn, q in EXTRA:
        rows.append([refs, q, '', desc, mfr, mpn])
    with open(out, 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(['References', 'Qty', 'Value', 'Description', 'Manufacturer', 'MPN (Mouser / DigiKey)'])
        w.writerows(rows)
    print('wrote', out, len(rows), 'lines')

if __name__ == '__main__':
    main()
