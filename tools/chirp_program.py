#!/usr/bin/env python3
"""
Program channels from channels/us_car.csv into a UV-K5/K6 running F4HWN, using CHIRP's
core library and the official F4HWN CHIRP driver (chirp/uvk5_egzumer_f4hwn_ver_4_3_0.py).

Safety:
  * Downloads the current image first and saves it (chirp_before.img) for rollback.
  * Forces TXLock=ON on every non-empty channel. In F4HWN, TX is blocked by the F Lock
    band plan ONLY when the channel's TXLock is ON (radio.c RADIO_PrepareTX); the CHIRP
    driver defaults TXLock to OFF, which would bypass the band plan.
  * The driver uploads 0x0000-0x1CFF and 0x1FF2-0x1FFF only; factory calibration
    (0x1E00-0x1FF1) is not written (upload_calibration = False).

  python tools/chirp_program.py --port COM60 channels/us_car.csv            # dry run
  python tools/chirp_program.py --port COM60 channels/us_car.csv --write    # upload
"""
import argparse
import csv
import datetime as dt
import importlib.util
import os

import serial
from chirp import chirp_common

HERE = os.path.dirname(os.path.abspath(__file__))
DRIVER = os.path.join(HERE, "..", "chirp", "uvk5_egzumer_f4hwn_ver_4_3_0.py")


def load_driver():
    # the driver imports wx only for MessageBox in calibration-setting edits, which we never
    # call; a stub avoids installing the GUI toolkit
    import sys
    import types
    sys.modules.setdefault("wx", types.ModuleType("wx"))
    spec = importlib.util.spec_from_file_location("f4hwn_driver", DRIVER)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", required=True)
    ap.add_argument("csv")
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args()

    drv = load_driver()
    ser = serial.Serial(a.port, 38400, timeout=0.5)
    radio = drv.UVK5RadioEgzumer(ser)
    radio.status_fn = lambda s: None

    print("Downloading current image from radio ...")
    radio.sync_in()
    print("Firmware:", radio.FIRMWARE_VERSION)
    outdir = os.path.join("backups", dt.datetime.now().strftime("%Y%m%d-%H%M%S") + "-chirp")
    os.makedirs(outdir, exist_ok=True)
    radio.save_mmap(os.path.join(outdir, "chirp_before.img"))
    before = bytes(radio.get_mmap().get_packed())

    wide = bool(radio._memobj.BUILD_OPTIONS.ENABLE_WIDE_RX)
    print("Wide RX (18 MHz+):", wide)
    low1 = drv.UVK5_POWER_LEVELS[1]

    rows = list(csv.DictReader(open(a.csv, encoding="utf-8")))
    for r in rows:
        n = int(r["Location"])
        freq = int(round(float(r["Frequency"]) * 1e6))
        if not radio._find_band(freq) and radio._find_band(freq) != 0:
            print(f"  skip {n} {r['Name']} {freq}: outside radio bands")
            continue
        m = chirp_common.Memory()
        m.number = n
        m.freq = freq
        m.name = r["Name"][:10]
        m.mode = r["Mode"]
        m.tuning_step = float(r["TStep"])
        m.duplex = ""
        m.offset = 0
        m.tmode = ""
        m.power = low1
        radio.set_memory(m)
        radio._memobj.ch_attr[n - 1].is_scanlistx = 2 if r["Name"].startswith("NOAA") else 1
        print(f"  {n:3d} {m.name:10s} {freq / 1e6:11.5f} {m.mode}")

    locked = 0
    for i in range(200):
        ch = radio._memobj.channel[i]
        if int(ch.freq) not in (0xFFFFFFFF, 0):
            ch.txLock = 1
            locked += 1
    print(f"TXLock=ON forced on {locked} channels")

    radio.save_mmap(os.path.join(outdir, "chirp_after.img"))
    after = bytes(radio.get_mmap().get_packed())
    diff = [i for i in range(len(before)) if before[i] != after[i]]
    print(f"{len(diff)} bytes changed; range 0x{min(diff):04X}-0x{max(diff):04X}" if diff else "no change")
    if any(0x1D00 <= i < 0x1FF2 for i in diff):
        raise SystemExit("ABORT: change touches calibration area")

    if not a.write:
        print("Dry run: nothing written. Images in", outdir)
        return
    print("Uploading ...")
    radio.sync_out()
    print("Upload done. Images in", outdir)


if __name__ == "__main__":
    main()
