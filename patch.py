#!/usr/bin/env python3
"""MacBook4,1 firmware patcher: DDR2-800 boot and >6 GB cache fix.

Usage: python3 patch.py my_dump.bin patched.bin
Patches YOUR OWN dump. Refuses anything it does not recognise.
"""
import hashlib, sys, uuid

VERSION = b'MB41.88Z.00C1.B00.0802091535'

PATCHES = [
    ('DDR2-800: default memory speed limit 800 -> 667',
     '4862eff6-667c-4455-b274-a1f62df8ba80',
     '0000f0c0e806a801 c645ff03 7404c645',
     '0000f0c0e806a801 c645ff02 7404c645'),
    ('Upper memory: use the full 64-bit size when setting cache ranges',
     None,
     '83f901 7211 7704 3bd7 720b 8b4828 014dc4 117dc8 eb09 8b4828 014df4 117df8',
     '90909090 85c9 740e 8b4828 014dc4 8b482c 114dc8 eb09 8b4828 014df4 117df8'),
]
MTRR_FILE = '233df097-3218-47b2-9e09-fe58c2b20d22'

def die(msg):
    sys.exit('ERROR: ' + msg)

def find_file(img, guid, pos):
    """Return (start, size) of the firmware file containing pos."""
    key = uuid.UUID(guid).bytes_le
    start = img.rfind(key, 0, pos)
    if start < 0:
        die('firmware file %s not found' % guid)
    size = int.from_bytes(img[start + 20:start + 23], 'little')
    head = bytearray(img[start:start + 24])
    head[17] = head[23] = 0
    if start + size <= pos or sum(head) & 0xff or not head[19] & 0x40:
        die('unexpected file header for %s' % guid)
    if (sum(img[start + 24:start + size]) + img[start + 17]) & 0xff:
        die('bad checksum before patching in %s' % guid)
    return start, size

def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    img = bytearray(open(sys.argv[1], 'rb').read())
    if len(img) != 2 * 1024 * 1024:
        die('dump must be exactly 2 MiB')
    if VERSION not in img and VERSION.decode().encode('utf-16le') not in img:
        die('not boot ROM %s - untested, stopping' % VERSION.decode())
    for name, guid, old, new in PATCHES:
        old, new = bytes.fromhex(old), bytes.fromhex(new)
        if img.count(old) != 1:
            if img.count(new) == 1:
                print('already applied:', name)
                continue
            die('pattern not found exactly once: ' + name)
        pos = img.find(old)
        start, size = find_file(img, guid or MTRR_FILE, pos)
        img[pos:pos + len(old)] = new
        img[start + 17] = -sum(img[start + 24:start + size]) & 0xff
        print('patched at 0x%06x: %s' % (pos, name))
    with open(sys.argv[2], 'xb') as f:
        f.write(img)
    print('wrote', sys.argv[2])
    print('sha256', hashlib.sha256(img).hexdigest())

if __name__ == '__main__':
    main()
