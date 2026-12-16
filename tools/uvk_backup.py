#!/usr/bin/env python3
"""
Read-only backup tool for Quansheng UV-K5 / UV-K6 family radios (K-plug serial cable).

It ONLY sends "hello" (0x0514) and "read EEPROM" (0x051B, or LOSEHU's 32-bit
extended read 0x052B with --ext) commands.
It never writes to the radio.

Usage:
  python tools/uvk_backup.py --port COM60 hello
  python tools/uvk_backup.py --port COM60 dump [--size 0x2000] [--out backups]
  python tools/uvk_backup.py --port COM60 probe        # find how much memory answers
  python tools/uvk_backup.py --port COM61 dump --ext --size 0x80000   # LOSEHU, 4Mbit EEPROM

Protocol (as used by the stock / egzumer / F4HWN firmware and CHIRP's uvk5 driver):
  frame  = AB CD | len(u16 LE) | obfuscated(payload + crc16) | DC BA
  payload = cmd(u16 LE) | body_len(u16 LE) | body
  obfuscation = XOR with a fixed 16-byte key, crc = CRC16/XMODEM over payload
"""
import argparse
import datetime as dt
import hashlib
import json
import os
import struct
import sys
import time

import serial

XOR_KEY = bytes([0x16, 0x6C, 0x14, 0xE6, 0x2E, 0x91, 0x0D, 0x40,
                 0x21, 0x35, 0xD5, 0x40, 0x13, 0x03, 0xE9, 0x80])

CMD_HELLO = 0x0514
CMD_HELLO_REPLY = 0x0515
CMD_READ = 0x051B
CMD_READ_REPLY = 0x051C
# LOSEHU "H" builds (ENABLE_CHINESE_FULL==4): same layout as 0x051B plus 2 trailing bytes;
# address = (Offset << 16) | (ADD[1] << 8) | ADD[0]  (losehu/uv-k5-firmware-custom app/uart.c)
CMD_READ_EXT = 0x052B

BLOCK = 0x80

# Region map for the classic 8 KiB layout (stock firmware, kept by most custom FW)
REGIONS = {
    "channels_0000_0C80": (0x0000, 0x0C80),   # 200 memory channels (16 B each)
    "settings_0C80_1E00": (0x0C80, 0x1E00),   # VFO, attributes, names, settings
    "calibration_1E00_2000": (0x1E00, 0x2000),  # RSSI/squelch/TX power/battery cal
}


def xor(data: bytes) -> bytes:
    return bytes(b ^ XOR_KEY[i % 16] for i, b in enumerate(data))


def crc16_xmodem(data: bytes) -> int:
    crc = 0
    for b in data:
        crc ^= b << 8
        for _ in range(8):
            crc = ((crc << 1) ^ 0x1021) if crc & 0x8000 else (crc << 1)
            crc &= 0xFFFF
    return crc


class Radio:
    def __init__(self, port: str, baud: int = 38400, timeout: float = 1.5):
        self.ser = serial.Serial(port, baud, timeout=timeout)
        self.ser.reset_input_buffer()
        self.ts = int(time.time()) & 0xFFFFFFFF

    def close(self):
        self.ser.close()

    def send(self, cmd: int, body: bytes):
        payload = struct.pack("<HH", cmd, len(body)) + body
        payload += struct.pack("<H", crc16_xmodem(payload))
        frame = b"\xAB\xCD" + struct.pack("<H", len(payload) - 2) + xor(payload) + b"\xDC\xBA"
        self.ser.write(frame)

    def recv(self):
        # sync to AB CD
        deadline = time.time() + self.ser.timeout * 2
        prev = b""
        while time.time() < deadline:
            c = self.ser.read(1)
            if not c:
                continue
            if prev == b"\xAB" and c == b"\xCD":
                break
            prev = c
        else:
            raise TimeoutError("no reply from radio (check cable is fully inserted, radio on, right COM port)")
        hdr = self.ser.read(2)
        if len(hdr) != 2:
            raise TimeoutError("short header")
        n = struct.unpack("<H", hdr)[0]
        rest = self.ser.read(n + 4)  # payload + crc(2) + DC BA
        if len(rest) != n + 4 or rest[-2:] != b"\xDC\xBA":
            raise IOError(f"bad frame (len={n}, got {len(rest)} bytes)")
        plain = xor(rest[: n + 2])[:n]  # radio->PC CRC is not reliably set; ignored
        cmd, blen = struct.unpack("<HH", plain[:4])
        return cmd, plain[4: 4 + blen]

    def hello(self) -> str:
        self.send(CMD_HELLO, struct.pack("<I", self.ts))
        for _ in range(5):
            cmd, body = self.recv()
            if cmd == CMD_HELLO_REPLY:
                return body[:16].split(b"\x00")[0].decode("ascii", "replace")
        raise IOError("unexpected reply to hello")

    def read(self, offset: int, size: int, ext: bool = False) -> bytes:
        if ext:
            self.send(CMD_READ_EXT, struct.pack("<HBBIBB", offset >> 16, size, 0, self.ts,
                                                offset & 0xFF, (offset >> 8) & 0xFF))
            echo = offset >> 16
        else:
            self.send(CMD_READ, struct.pack("<HBBI", offset, size, 0, self.ts))
            echo = offset
        for _ in range(5):
            cmd, body = self.recv()
            if cmd == CMD_READ_REPLY:
                r_off, r_size = struct.unpack("<HB", body[:3])
                data = body[4: 4 + r_size]
                if r_off != echo or len(data) != size:
                    raise IOError(f"read mismatch at 0x{offset:04X}: got off=0x{r_off:04X} len={len(data)}")
                return data
        raise IOError("unexpected reply to read")

    def read_range(self, start: int, end: int, progress=True, ext: bool = False) -> bytes:
        out = bytearray()
        for off in range(start, end, BLOCK):
            size = min(BLOCK, end - off)
            for attempt in range(3):
                try:
                    out += self.read(off, size, ext)
                    break
                except (IOError, TimeoutError):
                    if attempt == 2:
                        raise
                    self.ser.reset_input_buffer()
                    time.sleep(0.2)
            if progress:
                print(f"\r  0x{off + size:05X} / 0x{end:05X}", end="", flush=True)
        if progress:
            print()
        return bytes(out)


def cmd_hello(r: Radio, _a):
    print("Firmware:", r.hello())


def cmd_probe(r: Radio, _a):
    print("Firmware:", r.hello())
    for off in (0x0000, 0x1E00, 0x1F80, 0x2000, 0x4000, 0x8000, 0xFF80):
        try:
            d = r.read(off, 0x10)
            print(f"  0x{off:04X}: OK  {d.hex(' ')}")
        except Exception as e:
            print(f"  0x{off:04X}: no ({e})")
            r.ser.reset_input_buffer()


def cmd_bootinfo(r: Radio, _a):
    """Listen only (sends nothing). In bootloader mode (PTT held at power-on) the radio
    broadcasts 0x0518 frames: 16-byte chip UID + bootloader version string."""
    print("Listening for bootloader beacons (sends nothing) ...")
    seen = 0
    end = time.time() + 8
    while time.time() < end and seen < 3:
        try:
            cmd, body = r.recv()
        except (TimeoutError, IOError) as e:
            print("  ", e)
            continue
        seen += 1
        print(f"  cmd=0x{cmd:04X} len={len(body)} raw={body.hex(' ')}")
        if cmd == 0x0518 and len(body) >= 16:
            uid = body[:16].hex().upper()
            ver = body[16:].split(b"\x00")[0].decode("ascii", "replace")
            print(f"  -> chip UID: {uid}")
            print(f"  -> bootloader version: {ver}")
    if not seen:
        print("No beacon received: radio is probably not in bootloader mode.")


def cmd_dump(r: Radio, a):
    fw = r.hello()
    print("Firmware:", fw)
    size = int(a.size, 0)
    stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    outdir = os.path.join(a.out, stamp)
    os.makedirs(outdir, exist_ok=True)

    print(f"Reading 0x0000-0x{size:04X}{' (extended 0x052B)' if a.ext else ''} ...")
    image = r.read_range(0, size, ext=a.ext)
    # second pass to make sure reads are stable
    print("Verifying (second read) ...")
    image2 = r.read_range(0, size, ext=a.ext)
    if image != image2:
        diff = [i for i in range(size) if image[i] != image2[i]]
        print(f"WARNING: {len(diff)} bytes differ between two reads (first at 0x{diff[0]:04X})")

    files = {}
    full = os.path.join(outdir, f"eeprom_full_0000_{size:04X}.bin")
    open(full, "wb").write(image)
    files[os.path.basename(full)] = hashlib.sha256(image).hexdigest()
    for name, (s, e) in REGIONS.items():
        if e <= size:
            p = os.path.join(outdir, f"{name}.bin")
            open(p, "wb").write(image[s:e])
            files[os.path.basename(p)] = hashlib.sha256(image[s:e]).hexdigest()

    meta = {
        "firmware": fw,
        "port": a.port,
        "time": dt.datetime.now().isoformat(timespec="seconds"),
        "size": size,
        "read_command": "0x052B" if a.ext else "0x051B",
        "two_reads_identical": image == image2,
        "sha256": files,
    }
    json.dump(meta, open(os.path.join(outdir, "manifest.json"), "w"), indent=2)
    print("Saved to", outdir)
    for k, v in files.items():
        print(f"  {k}  {v[:16]}...")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--port", required=True)
    ap.add_argument("--baud", type=int, default=38400)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("hello")
    sub.add_parser("probe")
    sub.add_parser("bootinfo")
    d = sub.add_parser("dump")
    d.add_argument("--size", default="0x2000")
    d.add_argument("--out", default="backups")
    d.add_argument("--ext", action="store_true", help="use LOSEHU 32-bit read 0x052B (EEPROM > 64 KiB)")
    a = ap.parse_args()
    r = Radio(a.port, a.baud)
    try:
        {"hello": cmd_hello, "probe": cmd_probe, "bootinfo": cmd_bootinfo, "dump": cmd_dump}[a.cmd](r, a)
    finally:
        r.close()


if __name__ == "__main__":
    sys.exit(main())
