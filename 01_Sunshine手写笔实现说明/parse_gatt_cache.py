#!/usr/bin/env python3
"""Extract all GATT UUIDs from Android's /data/misc/bluetooth/gatt_cache_<mac>.

Instead of guessing the record stride, scan for the Bluetooth Base UUID tail
(00001000800000805F9B34FB) and read the 16-byte UUID ending there.
SIG 16-bit UUIDs appear as 0000XXXX00001000800000805F9B34FB.
"""
import struct
import sys
import uuid as uuidlib

SIG_NAMES = {
    0x2800: "Primary Service Declaration",
    0x2801: "Secondary Service Declaration",
    0x2802: "Include Declaration",
    0x2803: "Characteristic Declaration",
    0x2902: "Client Characteristic Configuration (CCCD / Notify switch)",
    0x2904: "Characteristic Presentation Format",
    0x1800: "Generic Access (GAP)",
    0x1801: "Generic Attribute (GATT)",
    0x180A: "Device Information",
    0x180F: "Battery Service",
    0x1812: "Human Interface Device (HID)",
    0x2A00: "Device Name",
    0x2A01: "Appearance",
    0x2A04: "Peripheral Preferred Connection Parameters",
    0x2A19: "Battery Level",
    0x2A24: "Model Number String",
    0x2A25: "Serial Number String",
    0x2A26: "Firmware Revision String",
    0x2A27: "Hardware Revision String",
    0x2A28: "Software Revision String",
    0x2A29: "Manufacturer Name String",
    0x2A50: "PnP ID",
    0x2A4A: "HID Information",
    0x2A4B: "HID Control Point",
    0x2A4C: "HID Report Map",
    0x2A4D: "HID Report",
    0x2A4E: "HID Protocol Mode",
    0xFE40: "Vendor-specific 0xFE40 (Honor private service)",
    0xFEF5: "Vendor-specific 0xFEF5",
}

TAIL = bytes.fromhex("00001000800000805f9b34fb")  # 12 bytes, UUID bytes 4..15


def main(path):
    data = open(path, "rb").read()
    found = []
    start = 0
    while True:
        i = data.find(TAIL, start)
        if i < 0:
            break
        u_start = i - 4
        if u_start >= 0:
            raw = data[u_start:u_start + 16]
            if raw[0:2] == b"\x00\x00" and raw[4:16] == TAIL:
                val = struct.unpack(">H", raw[2:4])[0]
                key = f"0x{val:04X}"
                label = SIG_NAMES.get(val, "")
            else:
                key = str(uuidlib.UUID(bytes_le=raw))
                label = ""
            found.append((u_start, key, label))
        start = i + 1
    # Stable order by appearance in the cache; deduplicate per (uuid)
    seen = {}
    for off, key, label in found:
        if key not in seen:
            seen[key] = (off, label)
    print(f"# {path}  size={len(data)}  hits={len(found)}  unique_uuids={len(seen)}")
    print("| Offset | UUID | Meaning |")
    print("|---|---|---|")
    for key, (off, label) in seen.items():
        print(f"| 0x{off:04X} | {key} | {label} |")


if __name__ == "__main__":
    main(sys.argv[1])
