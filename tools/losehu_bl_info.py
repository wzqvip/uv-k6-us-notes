#!/usr/bin/env python3
"""
Parse a 512 KiB (4 Mbit) EEPROM dump from a UV-K5 running losehu's multi-boot
bootloader (github.com/losehu/uv-k5-bootloader-custom) and list / extract the
stored firmwares. Offline only: reads a .bin file, never touches the radio.

Layout (eeprom_add.md in that repo):
  0x00000-0x3FFFF  normal firmware EEPROM (channels, settings, calibration 0x1E00-0x1FFF,
                   LOSEHU fonts / pinyin tables ...), shared by every firmware
  0x40000          firmware count (1..64)
  0x40008          bootloader-B name, e.g. "L_BL002"
  0x40020 + 32*k   slot k: name[16] | start u32 | end u32 (inclusive) | spare[8]
  0x41000-0x43FFF  bootloader B (copied to RAM 0x20000800 at power-on)
  0x44000-0x7FFFF  firmware images (plain, ready to write to MCU flash)

Usage:
  python tools/losehu_bl_info.py backups/k5-2/<ts>/eeprom_full_0000_80000.bin [--extract DIR]
"""
import argparse
import hashlib
import os
import re
import struct


def cstr(b: bytes) -> str:
    return b.split(b"\x00")[0].decode("ascii", "replace")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("dump")
    ap.add_argument("--extract", help="write each slot to DIR/<n>_<name>.bin")
    a = ap.parse_args()
    d = open(a.dump, "rb").read()
    if len(d) < 0x80000:
        raise SystemExit(f"dump is {len(d):#x} bytes, need 0x80000")

    n = d[0x40000]
    print(f"firmware count : {n}")
    print(f"boot mode byte : 0x40001={d[0x40001]:#04x}  0x01FF0={d[0x1FF0]:#04x}")
    print(f"bootloader B   : {cstr(d[0x40008:0x40010])}  "
          f"(0x41000 vector SP={struct.unpack_from('<I', d, 0x41000)[0]:#010x} "
          f"reset={struct.unpack_from('<I', d, 0x41004)[0]:#010x})")
    print()
    rows = []
    for k in range(min(n, 64)):
        e = 0x40020 + 32 * k
        name = cstr(d[e:e + 16])
        start, end = struct.unpack_from("<II", d, e + 16)
        ok = start <= end < 0x80000
        img = d[start:end + 1] if ok else b""
        sp, rst = struct.unpack_from("<II", img, 0) if len(img) >= 8 else (0, 0)
        vers = sorted(set(m.decode() for m in re.findall(rb"[\x20-\x7e]{0,3}(?:LOSEHU|F4HWN|EGZUMER|egzumer|v\d\.\d\d\.\d\d|\d\.\d\d\.\d\d)[\x20-\x7e]{0,12}", img)))[:4]
        sha = hashlib.sha256(img).hexdigest()[:16] if img else "-"
        rows.append((k + 1, name, start, end, len(img), sp, rst, sha, vers))
        print(f"slot {k + 1}: {name!r}")
        print(f"   EEPROM {start:#07x}-{end:#07x}  size {len(img)} B ({len(img) / 1024:.1f} KiB)  "
              f"{'OK' if ok else 'BAD RANGE'}")
        print(f"   vectors SP={sp:#010x} reset={rst:#010x}  sha256={sha}")
        if vers:
            print(f"   strings: {vers}")
        if a.extract and img:
            os.makedirs(a.extract, exist_ok=True)
            safe = re.sub(r"[^A-Za-z0-9._()-]+", "_", name) or "slot"
            p = os.path.join(a.extract, f"{k + 1}_{safe}.bin")
            open(p, "wb").write(img)
            print(f"   -> {p}")
    used_end = max((r[3] for r in rows if r[4]), default=0x44000)
    print()
    print(f"storage used   : 0x44000-{used_end:#07x}, free after it: {(0x80000 - used_end - 1) / 1024:.1f} KiB")


if __name__ == "__main__":
    main()
