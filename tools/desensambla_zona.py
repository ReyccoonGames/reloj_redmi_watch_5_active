"""Desensambla linealmente una zona del firmware y la guarda en texto.

Uso: python desensambla_zona.py <ini> <fin> [salida.txt]
"""
import sys

from capstone import CS_ARCH_ARM, CS_MODE_THUMB, Cs

RUTA = r"C:\lchz\firmware\app_main_full.bin"
data = open(RUTA, "rb").read()
ini = int(sys.argv[1], 16)
fin = int(sys.argv[2], 16)
salida = sys.argv[3] if len(sys.argv) > 3 else r"C:\lchz\fuzz_hallazgos\desensamblado_zona.txt"

md = Cs(CS_ARCH_ARM, CS_MODE_THUMB)
md.skipdata = True

with open(salida, "w", encoding="utf-8") as f:
    for ins in md.disasm(data[ini:fin], ini):
        f.write(f"0x{ins.address:06X}: {ins.mnemonic:8} {ins.op_str}\n")
print("->", salida)
