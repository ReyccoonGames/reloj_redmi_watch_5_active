import struct, sys
data = open(r"C:\lchz\firmware\app_main_full.bin", "rb").read()
BASE = 0x12026000
off = int(sys.argv[1], 16)
va = BASE + off
pat = struct.pack("<I", va)
i = 0
res = []
while True:
    j = data.find(pat, i)
    if j < 0:
        break
    res.append(j)
    i = j + 1
print(f"str off 0x{off:x} VA 0x{va:08x} -> xrefs en offsets: {[hex(x) for x in res]}")
