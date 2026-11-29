# MacBook4,1 (Early 2008): 8 GB DDR2-800 and SATA II

1. Two firmware patches so a MacBook4,1 boots two 4 GB DDR2-800 sticks and runs all 8 GB at full speed.
2. A one-byte NVRAM setting that enables SATA 3 Gb/s ([no flashing](#sata-ii-3-gbs-no-flashing-needed)).

> **Risk (RAM patches):** this rewrites the boot ROM, including the boot block. A bad flash leaves a dead Mac that only an external SPI programmer can recover. Tested on **one machine**. Use at your own risk.

## Tested on

- MacBook4,1, Core 2 Duo T8300
- Boot ROM `MB41.88Z.00C1.B00.0802091535` (the patcher refuses any other)
- 2 x 4 GB DDR2-800 SO-DIMM
- Debian 13 (kernel 6.12, flashrom 1.4.0); macOS Monterey 12.7.6 via OpenCore Legacy Patcher

## The two problems

| Symptom on stock firmware | Cause | Patch |
|---|---|---|
| Two DDR2-800 sticks would not boot (mixing in a 667 stick did) | With an 800 MHz bus the firmware does not cap memory speed, but the GM965 chipset tops out at 667 (my reading of the code) | Cap at 667 |
| Very slow with 8 GB | Early boot adds up RAM above 4 GB using only the low 32 bits of the size. 5 GB becomes 1 GB, leaving 4 GB uncached | Use the full 64-bit size |

The second bug also explains why 6 GB is fine: only 3 GB sits above 4 GB, which fits in 32 bits.

### Measured (Linux, write speed)

| Physical memory | Before | After |
|---|---|---|
| 0-3 GB, 4-5 GB | ~3,700 MB/s | ~3,720 MB/s |
| 5-6 GB | **149 MB/s** | ~3,720 MB/s |
| 6-9 GB | not tested | ~3,720 MB/s |

"Before" was booted with `mem=6G`. After patching: 7.7 GiB visible in Linux, cache ranges survive sleep/wake in Linux, macOS reports 8 GB at 667 MHz.

## What you need

- RAM the **stock** firmware boots (needed to run Debian and flash the first time)
- Debian on the Mac, with `flashrom` and `python3`
- Add `iomem=relaxed` to `GRUB_CMDLINE_LINUX_DEFAULT` in `/etc/default/grub`, run `update-grub`, reboot
- **Strongly recommended:** a CH341A programmer **set to 3.3 V** and a SOIC clip, tested before you flash. Reaching the chip means removing the logic board.

## Steps

1. **Dump your firmware twice** and compare:
   ```
   sudo flashrom -p internal -r original.bin
   sudo flashrom -p internal -r original2.bin
   cmp original.bin original2.bin
   ```
   A difference only inside `0x1a0000-0x1affff` (NVRAM) is normal. Anything else: stop.
2. **Copy `original.bin` to another computer.** Never publish it: it likely contains your serial number.
3. **Patch your own dump:**
   ```
   python3 patch.py original.bin patched.bin
   ```
4. **Flash** (charger connected, original RAM still fitted):
   ```
   sudo bash flash.sh patched.bin
   ```
   Continue only on `DIFFS: 0`.
5. **Shut down fully**, power on with the same RAM and check it boots.
6. Shut down, fit the DDR2-800 sticks, boot.
7. **Check:**
   ```
   free -h
   sudo python3 memcheck.py
   ```
   Every GB should show a similar speed.

Keep `patched.bin` somewhere safe. Restoring or updating Apple firmware would likely remove the patch, and the Mac may then not boot with the 800 sticks fitted.

## Recovery with a CH341A

- Chip: **SST25VF016B**, designator **U6100**, on the logic board side **without** the CPU and RAM slots, near the Intel NH82801HBM
- Pin 1 (dot) is bottom left when the chip print reads upright; the clip's red wire goes to pin 1
- Board unpowered

```
flashrom -p ch341a_spi -c SST25VF016B -r broken.bin
flashrom -p ch341a_spi -c SST25VF016B -w original.bin
```

Expect `VERIFIED`. If you restore `original.bin`, refit RAM that stock firmware boots.

## SATA II (3 Gb/s): no flashing needed

Apple's firmware limits the link to 1.5 Gb/s, but it already has a switch for 3 Gb/s. The SATA driver takes the speed from byte `0x4b` of the 326-byte `Setup` NVRAM variable (GUID `4dfbbaab-1392-4fde-abb8-c41cc5ad7d5d`): `00` = 1.5 Gb/s, `01` = 3 Gb/s. This is independent of the RAM patches.

From macOS:
```
sudo bash sata3g-mac.sh        # show, changes nothing
sudo bash sata3g-mac.sh on
```

Or from Debian booted in EFI mode:
```
sudo python3 sata3g.py         # show, changes nothing
sudo python3 sata3g.py on
```

Shut down fully, power on, then check in macOS:
```
system_profiler SPSerialATADataType | grep -i "link speed"
```

Confirmed on the test machine: macOS Monterey reports `Negotiated Link Speed: 3 Gigabit`.

- Both scripts save a backup of the variable and read the value back. Undo with `off`, then shut down.
- Flashing a full firmware image replaces NVRAM, so set it again afterwards. A PRAM reset will probably revert it too (not tested).
- Sleep/wake under macOS with this setting has not been tested.
- Tested on boot ROM `MB41.88Z.00C1.B00.0802091535` only.

Do **not** patch the SATA driver in the firmware: that caused a reset loop with no chime, and only an external programmer recovered it.

## Files

| File | Purpose |
|---|---|
| `patch.py` | Applies both RAM patches to your own dump |
| `flash.sh` | Backs up, flashes and verifies |
| `memcheck.py` | Write speed per GB of physical memory, plus cache ranges |
| `sata3g-mac.sh` | SATA speed switch from macOS |
| `sata3g.py` | SATA speed switch from Linux |

No Apple firmware images are included or should be added to this repository.
