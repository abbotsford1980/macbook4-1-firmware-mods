# Run as root. Times writes across free RAM and groups them by physical address.
import ctypes, mmap, struct, time

HUGE = 2 << 20
info = dict(l.split(':') for l in open('/proc/meminfo'))
kb = lambda k: int(info[k].split()[0])
size = (kb('MemAvailable') * 1024 - (800 << 20)) // HUGE * HUGE
print("RAM seen: %.2f GB, testing %.2f GB" % (kb('MemTotal') / 2**20, size / 2**30))
try:
    print("--- MTRR ---\n" + open('/proc/mtrr').read().strip())
except OSError as e:
    print("no /proc/mtrr:", e)

m = mmap.mmap(-1, size + HUGE, flags=mmap.MAP_PRIVATE | mmap.MAP_ANONYMOUS)
if hasattr(mmap, 'MADV_HUGEPAGE'):
    m.madvise(mmap.MADV_HUGEPAGE)
base = ctypes.addressof(ctypes.c_char.from_buffer(m))
start = -base % HUGE
src = bytes([0x5a]) * HUGE
offs = range(start, start + size, HUGE)
for o in offs:
    m[o:o + HUGE] = src

pm = open('/proc/self/pagemap', 'rb', buffering=0)
res = {}
for o in offs:
    t = time.perf_counter()
    m[o:o + HUGE] = src
    t = time.perf_counter() - t
    pm.seek((base + o) // 4096 * 8)
    pfn = struct.unpack('<Q', pm.read(8))[0] & ((1 << 55) - 1)
    res.setdefault(pfn * 4096 >> 30, []).append(HUGE / t / 1e6)

print("--- write speed by physical GB ---")
for gb in sorted(res):
    v = sorted(res[gb])
    print("GB %2d-%-2d  median %6.0f MB/s  slowest %6.0f MB/s  (%d MB tested)"
          % (gb, gb + 1, v[len(v) // 2], v[0], len(v) * 2))
