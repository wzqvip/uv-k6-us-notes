#!/usr/bin/env python3
"""
Firmware flasher for Quansheng UV-K5/K6 (DP32G030 bootloader), a line-by-line port of
the F4HWN web flasher (https://armel.github.io/uvtools/ js/fwpack.js, js/qsSerial.js,
js/tool_patcher.js). Used because the in-app browser cannot open the WebSerial port picker.

Default is a dry run (checks the file and the radio, writes nothing). Pass --flash to write.

  python tools/uvk_flash.py --port COM60 firmware/f4hwn.bandscope.packed.v4.3.bin
  python tools/uvk_flash.py --port COM60 firmware/f4hwn.bandscope.packed.v4.3.bin --flash
"""
import argparse
import sys
import time

import serial

# ---- fwpack.js ----
FW_XOR = bytes([
    0x47, 0x22, 0xc0, 0x52, 0x5d, 0x57, 0x48, 0x94, 0xb1, 0x60, 0x60, 0xdb, 0x6f, 0xe3, 0x4c, 0x7c,
    0xd8, 0x4a, 0xd6, 0x8b, 0x30, 0xec, 0x25, 0xe0, 0x4c, 0xd9, 0x00, 0x7f, 0xbf, 0xe3, 0x54, 0x05,
    0xe9, 0x3a, 0x97, 0x6b, 0xb0, 0x6e, 0x0c, 0xfb, 0xb1, 0x1a, 0xe2, 0xc9, 0xc1, 0x56, 0x47, 0xe9,
    0xba, 0xf1, 0x42, 0xb6, 0x67, 0x5f, 0x0f, 0x96, 0xf7, 0xc9, 0x3c, 0x84, 0x1b, 0x26, 0xe1, 0x4e,
    0x3b, 0x6f, 0x66, 0xe6, 0xa0, 0x6a, 0xb0, 0xbf, 0xc6, 0xa5, 0x70, 0x3a, 0xba, 0x18, 0x9e, 0x27,
    0x1a, 0x53, 0x5b, 0x71, 0xb1, 0x94, 0x1e, 0x18, 0xf2, 0xd6, 0x81, 0x02, 0x22, 0xfd, 0x5a, 0x28,
    0x91, 0xdb, 0xba, 0x5d, 0x64, 0xc6, 0xfe, 0x86, 0x83, 0x9c, 0x50, 0x1c, 0x73, 0x03, 0x11, 0xd6,
    0xaf, 0x30, 0xf4, 0x2c, 0x77, 0xb2, 0x7d, 0xbb, 0x3f, 0x29, 0x28, 0x57, 0x22, 0xd6, 0x92, 0x8b])


def crc16_ccitt(data: bytes) -> int:  # same as Crc16Tab version (poly 0x1021, init 0)
    crc = 0
    for b in data:
        crc ^= b << 8
        for _ in range(8):
            crc = ((crc << 1) ^ 0x1021) if crc & 0x8000 else (crc << 1)
            crc &= 0xFFFF
    return crc


def unpack(encoded: bytes):
    body, crc = encoded[:-2], encoded[-2:]
    c = crc16_ccitt(body)
    if bytes([c & 0xFF, c >> 8]) != crc:
        raise ValueError("CRC CHECK FAILED - not a valid packed firmware")
    dec = bytes(b ^ FW_XOR[i % len(FW_XOR)] for i, b in enumerate(body))
    version = dec[0x2000:0x2010]
    fw = dec[:0x2000] + dec[0x2010:]
    return fw, version


# ---- qsSerial.js ----
K5_XOR = bytes([0x16, 0x6c, 0x14, 0xe6, 0x2e, 0x91, 0x0d, 0x40,
                0x21, 0x35, 0xd5, 0x40, 0x13, 0x03, 0xe9, 0x80])


def xor(d: bytes) -> bytes:
    return bytes(b ^ K5_XOR[i % 16] for i, b in enumerate(d))


def packetize(data: bytes) -> bytes:
    c = crc16_ccitt(data)
    return (b"\xAB\xCD" + bytes([len(data) & 0xFF, (len(data) >> 8) & 0xFF])
            + xor(data + bytes([c & 0xFF, c >> 8])) + b"\xDC\xBA")


class Port:
    def __init__(self, name):
        self.s = serial.Serial(name, 38400, timeout=0.05)
        self.buf = b""

    def send(self, data: bytes):
        self.s.write(packetize(data))

    def read_packet(self, expected: int, timeout: float = 1.0) -> bytes:
        end = time.time() + timeout
        while time.time() < end:
            self.buf += self.s.read(512)
            while True:
                i = self.buf.find(b"\xAB")
                if i < 0:
                    self.buf = b""
                    break
                self.buf = self.buf[i:]
                if len(self.buf) < 4 or self.buf[1] != 0xCD:
                    if len(self.buf) >= 2 and self.buf[1] != 0xCD:
                        self.buf = self.buf[1:]
                        continue
                    break
                n = self.buf[2] | (self.buf[3] << 8)
                total = n + 8
                if len(self.buf) < total:
                    break
                pkt = self.buf[:total]
                if pkt[n + 6] == 0xDC and pkt[n + 7] == 0xBA:
                    self.buf = self.buf[total:]
                    data = xor(pkt[4:4 + n])  # unpacketize: payload without crc
                    if data[0] == expected:
                        return data
                else:
                    self.buf = self.buf[1:]
        raise TimeoutError(f"no 0x{expected:02X} packet within {timeout}s")


# ---- tool_patcher.js ----
def flash_command(block: bytes, address: int, total: int) -> bytes:
    block = block + b"\x00" * (0x100 - len(block))
    assert len(block) == 0x100
    final = (total + 0xFF) & ~0xFF
    if final > 0xF000:
        raise ValueError("Total size is too large")
    return bytes([0x19, 0x05, 0x0C, 0x01, 0x8A, 0x8D, 0x9F, 0x1D,
                  (address >> 8) & 0xFF, address & 0xFF, (final >> 8) & 0xFF, 0x00,
                  0x01, 0x00, 0x00, 0x00]) + block


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", required=True)
    ap.add_argument("file")
    ap.add_argument("--flash", action="store_true", help="actually write (default: dry run)")
    a = ap.parse_args()

    fw, version = unpack(open(a.file, "rb").read())
    vstr = version.split(b"\x00")[0].decode("ascii", "replace")
    print(f"CRC check passed. Firmware version: {vstr}  size: {len(fw)} / 61439")
    if len(fw) > 0xEFFF:
        sys.exit("Firmware file is too large. Aborting.")

    p = Port(a.port)
    try:
        d = p.read_packet(0x18, 2.0)
        print("Radio in flash mode detected.")
        if not a.flash:
            print(f"Bootloader version: {d[0x14:0x14 + 7].decode('ascii', 'replace')}")
            print("Dry run: nothing written. Re-run with --flash to write.")
            return
        p.send(bytes([0x30, 0x05, len(version), 0x00]) + version)  # flash_init
        resp = p.read_packet(0x18)
        print(f"Bootloader version: {resp[0x14:0x14 + 7].decode('ascii', 'replace')}")
        if not (version[0] == 0x2A or resp[0x14] == version[0]):
            sys.exit("WARNING: Version check failed! Aborting.")
        print("Version check passed. Flashing ...")
        for i in range(0, len(fw), 0x100):
            p.send(flash_command(fw[i:i + 0x100], i, len(fw)))
            p.read_packet(0x1A)
            print(f"\r  {i * 100 / len(fw):5.1f}%", end="", flush=True)
        print("\r  100.0%\nSuccessfully flashed firmware.")
    finally:
        p.s.close()


if __name__ == "__main__":
    main()
