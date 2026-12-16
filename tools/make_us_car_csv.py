#!/usr/bin/env python3
"""Generate a CHIRP generic CSV of US receive channels for in-car use.

All channels are RX-only (Duplex=off): this radio is not certified for
FRS/GMRS/MURS/CB, and amateur bands need a license. If you hold an amateur
license, change Duplex of the HAM rows to empty in CHIRP to allow TX.

Usage: python tools/make_us_car_csv.py channels/us_car.csv
"""
import csv
import sys

COLS = ["Location", "Name", "Frequency", "Duplex", "Offset", "Tone", "rToneFreq",
        "cToneFreq", "DtcsCode", "DtcsPolarity", "RxDtcsCode", "CrossMode", "Mode",
        "TStep", "Skip", "Power", "Comment", "URCALL", "RPT1CALL", "RPT2CALL", "DVCODE"]

ch = []  # (name, MHz, mode, step_kHz, comment)

# NOAA Weather Radio
for i, f in enumerate([162.550, 162.400, 162.475, 162.425, 162.450, 162.500, 162.525], 1):
    ch.append((f"NOAA WX{i}", f, "FM", 25.0, "NOAA weather, RX only"))

# CB (AM). Ch 19 = highway / truckers, ch 9 = emergency, ch 17 = some east-west routes
ch += [("CB19 TRUCK", 27.185, "AM", 5.0, "CB ch19 highway/truckers, RX only"),
       ("CB09 EMERG", 27.065, "AM", 5.0, "CB ch9 emergency, RX only"),
       ("CB17", 27.165, "AM", 5.0, "CB ch17, RX only")]

# MURS
ch += [("MURS1", 151.820, "NFM", 2.5, "MURS, RX only"),
       ("MURS2", 151.880, "NFM", 2.5, "MURS, RX only"),
       ("MURS3", 151.940, "NFM", 2.5, "MURS, RX only"),
       ("MURS4", 154.570, "FM", 2.5, "MURS, RX only"),
       ("MURS5", 154.600, "FM", 2.5, "MURS, RX only")]

# FRS / GMRS 1-22
for n in range(1, 23):
    if n <= 7:
        f, mode = 462.5625 + (n - 1) * 0.025, "FM"
    elif n <= 14:
        f, mode = 467.5625 + (n - 8) * 0.025, "NFM"
    else:
        f, mode = 462.550 + (n - 15) * 0.025, "FM"
    ch.append((f"FRS{n:02d}", round(f, 4), mode, 12.5, "FRS/GMRS, RX only"))

# Amateur national simplex calling
ch += [("HAM 2M CAL", 146.520, "FM", 5.0, "2m calling; TX needs amateur license"),
       ("HAM 70 CAL", 446.000, "FM", 12.5, "70cm calling; TX needs amateur license")]

out = sys.argv[1] if len(sys.argv) > 1 else "channels/us_car.csv"
with open(out, "w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh)
    w.writerow(COLS)
    for loc, (name, f, mode, step, comment) in enumerate(ch, 1):
        w.writerow([loc, name[:10], f"{f:.6f}", "off", "0.000000", "", "88.5", "88.5",
                    "023", "NN", "023", "Tone->Tone", mode, f"{step:.2f}", "", "Low",
                    comment, "", "", "", ""])
print(f"wrote {len(ch)} channels to {out}")
