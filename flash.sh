#!/bin/bash
# Usage: sudo bash flash.sh patched.bin
# Internal flash from Debian on a MacBook4,1 (kernel option: iomem=relaxed).
set -e
[ "$(id -u)" = 0 ] || { echo "run as root"; exit 1; }
F=$1
[ -f "$F" ] && [ "$(stat -c %s "$F")" = 2097152 ] || { echo "give a 2 MiB image"; exit 1; }
grep -q iomem=relaxed /proc/cmdline || { echo "boot with iomem=relaxed first"; exit 1; }

# count differences, ignoring NVRAM (0x1a0000-0x1affff), which changes by itself
diffs() { cmp -l "$1" "$2" | awk '{o=$1-1; if (o<1703936 || o>=1769472) n++} END{print n+0}'; }

stamp=$(date +%Y%m%d-%H%M%S)
flashrom -p internal -r "backup-$stamp.bin"
flashrom -p internal -r "backup2-$stamp.bin"
[ "$(diffs "backup-$stamp.bin" "backup2-$stamp.bin")" = 0 ] || { echo "two reads differ, stopping"; exit 1; }

n=$(diffs "backup-$stamp.bin" "$F")
echo "image differs from the chip in $n bytes"
[ "$n" -le 100 ] || { echo "too many: not made from this Mac's dump? stopping"; exit 1; }
read -r -p "Charger connected, backup copied off this Mac? Type FLASH: " ok
[ "$ok" = FLASH ] || exit 1

systemctl mask --runtime --now sleep.target suspend.target hibernate.target hybrid-sleep.target
flashrom -p internal -w "$F"
flashrom -p internal -r "check-$stamp.bin"
n=$(diffs "check-$stamp.bin" "$F")
echo "DIFFS: $n"
[ "$n" = 0 ] && echo "OK: shut down fully, then power on" || echo "FAILED: do not power off"
