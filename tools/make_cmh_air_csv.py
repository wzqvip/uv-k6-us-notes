#!/usr/bin/env python3
"""Generate a CHIRP generic CSV of Columbus, OH (CMH area) aviation channels.

Receive only: everything is AM, Duplex=off. Transmitting on the aviation band
needs an FCC aircraft / ground station license and a certified radio.

Frequencies from AirNav (KCMH, KLCK, KOSU, KTZR pages), read 2026-12-16.
Re-check before relying on them: frequencies change with FAA charting cycles.

Usage: python tools/make_cmh_air_csv.py channels/cmh_air.csv
"""
import csv
import sys

COLS = ["Location", "Name", "Frequency", "Duplex", "Offset", "Tone", "rToneFreq",
        "cToneFreq", "DtcsCode", "DtcsPolarity", "RxDtcsCode", "CrossMode", "Mode",
        "TStep", "Skip", "Power", "Comment", "URCALL", "RPT1CALL", "RPT2CALL", "DVCODE"]

# (name <= 10 chars, MHz, comment)
ch = [
    # KCMH John Glenn Columbus Intl (class C, tower 24h)
    ("CMH ATIS", 124.600, "KCMH D-ATIS / ASOS"),
    ("CMH CLR", 126.300, "KCMH clearance delivery"),
    ("CMH GND", 121.900, "KCMH Columbus Ground"),
    ("CMH TWR", 132.700, "KCMH Columbus Tower"),
    ("CMH APP N", 125.950, "Columbus Approach/Departure 280-099 (north half)"),
    ("CMH APP S", 134.000, "Columbus Approach/Departure 100-279 (south half)"),
    ("CMH APP S2", 132.300, "Columbus Approach/Departure 100-279 (listed at KTZR)"),
    # KLCK Rickenbacker Intl (cargo, Air National Guard)
    ("LCK ATIS", 132.750, "KLCK ATIS"),
    ("LCK GND", 125.275, "KLCK Rick Ground / clearance"),
    ("LCK TWR", 120.050, "KLCK Rick Tower"),
    # KOSU Ohio State University Airport (tower 0700-2300)
    ("OSU ATIS", 121.350, "KOSU ATIS / ASOS"),
    ("OSU GND", 121.700, "KOSU State Ground 0700-2300"),
    ("OSU TWR", 118.800, "KOSU State Tower 0700-2300; CTAF when closed"),
    # KTZR Bolton Field (tower 0730-1930)
    ("TZR AWOS", 135.925, "KTZR AWOS-3PT"),
    ("TZR GND", 121.800, "KTZR Bolton Ground 0730-1930"),
    ("TZR TWR", 128.100, "KTZR Bolton Tower 0730-1930; CTAF when closed"),
    # Common
    ("GUARD", 121.500, "Emergency / guard"),
    ("UNICOM", 122.950, "UNICOM at CMH, LCK, OSU"),
    ("AIR2AIR", 122.750, "Air-to-air (fixed wing)"),
    ("HELI", 123.025, "Helicopter air-to-air"),
]

out = sys.argv[1] if len(sys.argv) > 1 else "channels/cmh_air.csv"
with open(out, "w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh)
    w.writerow(COLS)
    for loc, (name, f, comment) in enumerate(ch, 1):
        assert len(name) <= 10, name
        w.writerow([loc, name, f"{f:.6f}", "off", "0.000000", "", "88.5", "88.5",
                    "023", "NN", "023", "Tone->Tone", "AM", "25.00", "", "Low",
                    f"{comment}, RX only", "", "", "", ""])
print(f"wrote {len(ch)} channels to {out}")
