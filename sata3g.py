#!/usr/bin/env python3
"""MacBook4,1: SATA speed switch in the firmware's 'Setup' NVRAM variable.

sudo python3 sata3g.py          show the setting (read only)
sudo python3 sata3g.py on       3 Gb/s
sudo python3 sata3g.py off      1.5 Gb/s (Apple default)
"""
import os, subprocess, sys, time

PATH = '/sys/firmware/efi/efivars/Setup-4dfbbaab-1392-4fde-abb8-c41cc5ad7d5d'
SIZE = 4 + 0x146          # attributes + data
POS = 4 + 0x4b            # SATA 3 Gb/s flag

def die(msg):
    sys.exit('ERROR: ' + msg)

def main(path=PATH, argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if argv not in ([], ['on'], ['off']):
        sys.exit(__doc__)
    try:
        cur = open(path, 'rb').read()
    except OSError as e:
        die('cannot read the variable: %s' % e)
    if len(cur) != SIZE or cur[:4] != b'\x07\0\0\0' or cur[POS] > 1:
        die('variable is not as expected (%d bytes), nothing changed' % len(cur))
    print('now: %s Gb/s' % ('3' if cur[POS] else '1.5'))
    if not argv:
        return
    new = bytearray(cur)
    new[POS] = 1 if argv[0] == 'on' else 0
    if bytes(new) == cur:
        print('already set')
        return
    backup = 'Setup-backup-%s.bin' % time.strftime('%Y%m%d-%H%M%S')
    with open(backup, 'xb') as f:
        f.write(cur)
    print('backup saved to', os.path.abspath(backup))
    if path == PATH:
        subprocess.check_call(['chattr', '-i', path])
    fd = os.open(path, os.O_WRONLY)
    try:
        if os.write(fd, bytes(new)) != SIZE:   # must be one single write
            die('short write')
    finally:
        os.close(fd)
    if open(path, 'rb').read() != bytes(new):
        die('read back does not match')
    print('set to %s Gb/s. Shut down fully, then power on.' % ('3' if new[POS] else '1.5'))

if __name__ == '__main__':
    main()
