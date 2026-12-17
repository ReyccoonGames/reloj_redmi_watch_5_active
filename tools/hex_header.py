import struct
d = open(r"C:\lchz\firmware\upd_lchz.watch.n65agl.2.2.111.bin", "rb").read()
h = d[:0xA8]
for i in range(0, 0xA8, 16):
    row = h[i:i + 16]
    print(f"{i:04x}  {row.hex(' '):<48}  " + "".join(chr(b) if 32 <= b < 127 else "." for b in row))
print()
for off in range(0, 0xA8, 4):
    v = struct.unpack("<I", h[off:off + 4])[0]
    print(hex(off), hex(v), v)
