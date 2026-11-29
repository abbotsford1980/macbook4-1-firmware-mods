#!/bin/bash
# MacBook4,1: SATA speed switch in the firmware 'Setup' variable, from macOS.
#   sudo bash sata3g-mac.sh        show (read only)
#   sudo bash sata3g-mac.sh on     3 Gb/s
#   sudo bash sata3g-mac.sh off    1.5 Gb/s
NVRAM=${NVRAM:-/usr/sbin/nvram}
VAR=4DFBBAAB-1392-4FDE-ABB8-C41CC5AD7D5D:Setup
die() { echo "ERROR: $1" >&2; exit 1; }

readhex() {   # the whole variable as one hex string
    "$NVRAM" -x "$VAR" | tr -d ' \t\n' | sed -n 's/.*<data>\(.*\)<\/data>.*/\1/p' |
        base64 --decode | od -An -v -tx1 | tr -d ' \n'
}

case "$1" in ""|on|off) ;; *) die "use: on, off, or nothing";; esac
cur=$(readhex)
[ ${#cur} = 652 ] || die "variable not readable or wrong size ($((${#cur}/2)) bytes), nothing changed"
flag=${cur:150:2}                      # byte 0x4b
case $flag in 00) echo "now: 1.5 Gb/s";; 01) echo "now: 3 Gb/s";; *) die "unexpected value $flag";; esac
[ -n "$1" ] || exit 0
[ "$1" = on ] && want=01 || want=00
[ $flag = $want ] && { echo "already set"; exit 0; }
new=${cur:0:150}$want${cur:152}
backup=Setup-backup-$(date +%Y%m%d-%H%M%S).txt
echo "$cur" > "$backup" || die "cannot save backup"
echo "backup saved: $backup"
"$NVRAM" "$VAR=$(echo "$new" | sed 's/../%&/g')" || die "write refused"
[ "$(readhex)" = "$new" ] || die "read back does not match; send me the output"
echo "written. Shut down fully, then power on."
