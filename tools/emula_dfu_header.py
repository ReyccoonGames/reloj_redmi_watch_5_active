"""Emula dfu_offline_header_alloc (0x20011D98) con Unicorn.

Objetivo: entender el header offline FCES fuzzeando sus campos.
Se engancha la lectura de flash (0x20010914) y el malloc (0x20016028).
"""
import struct
import sys

from unicorn import Uc, UC_ARCH_ARM, UC_MODE_THUMB, UC_HOOK_CODE, UcError
from unicorn.arm_const import (
    UC_ARM_REG_LR,
    UC_ARM_REG_PC,
    UC_ARM_REG_R0,
    UC_ARM_REG_R1,
    UC_ARM_REG_R2,
    UC_ARM_REG_SP,
)

RUTA_BOOT = r"C:\lchz\firmware\upd_lchz.watch.n65agl.2.2.111.bin"
boot = open(RUTA_BOOT, "rb").read()[0xA8:0x2E7C0]

RAM_BASE, RAM_SIZE = 0x20000000, 0x80000
FLASH_BASE, FLASH_SIZE = 0x13000000, 0x10000
STACK_TOP = 0x20078000
HEAP_INI = 0x20060000
HEAP_FIN = 0x20070000

ENTRADA = 0x20011D98
RETORNO = 0x200FFFF0  # direccion centinela para detectar el fin
FLASH_READ = 0x20010914
MALLOC = 0x20016028
IRQ_OFF = 0x200009FC  # mrs r0, primask; cpsid i; bx lr
IRQ_ON = 0x20000A04   # msr primask, r0; bx lr

# flash falsa: header FCES empaquetado {magic, ver u8, len u32, payload...}
flash = bytearray(b"\x00" * FLASH_SIZE)
magic = b"FCES"
ver = 1
largo = 0x20
flash[0:4] = magic
flash[4] = ver
struct.pack_into("<I", flash, 5, largo)
for k in range(largo):
    flash[9 + k] = (k + 1) & 0xFF

uc = Uc(UC_ARCH_ARM, UC_MODE_THUMB)
uc.mem_map(RAM_BASE, RAM_SIZE)
uc.mem_write(RAM_BASE, boot)
uc.mem_map(FLASH_BASE, FLASH_SIZE)
uc.mem_write(FLASH_BASE, bytes(flash))
uc.reg_write(UC_ARM_REG_SP, STACK_TOP)
uc.reg_write(UC_ARM_REG_LR, RETORNO | 1)

heap_ptr = [HEAP_INI]
log = []


def hook_code(uc, address, size, user):
    if address == FLASH_READ:
        addr = uc.reg_read(UC_ARM_REG_R0)
        dst = uc.reg_read(UC_ARM_REG_R1)
        ln = uc.reg_read(UC_ARM_REG_R2)
        origen = addr - FLASH_BASE
        datos = bytes(flash[origen:origen + ln]) if 0 <= origen < FLASH_SIZE else b"\0" * ln
        uc.mem_write(dst, datos)
        log.append(f"flash_read(0x{addr:08x}, 0x{dst:08x}, {ln}) -> {datos.hex()}")
        uc.reg_write(UC_ARM_REG_PC, uc.reg_read(UC_ARM_REG_LR) | 1)
        return
    if address == MALLOC:
        tam = uc.reg_read(UC_ARM_REG_R0)
        ptr = heap_ptr[0]
        heap_ptr[0] = (heap_ptr[0] + tam + 7) & ~7
        log.append(f"malloc({tam}) -> 0x{ptr:08x}")
        uc.reg_write(UC_ARM_REG_R0, ptr)
        uc.reg_write(UC_ARM_REG_PC, uc.reg_read(UC_ARM_REG_LR) | 1)
        return
    if address in (IRQ_OFF, IRQ_ON):
        log.append(f"irq {'off' if address == IRQ_OFF else 'on'} neutralizado")
        if address == IRQ_OFF:
            uc.reg_write(UC_ARM_REG_R0, 0)
        uc.reg_write(UC_ARM_REG_PC, uc.reg_read(UC_ARM_REG_LR) | 1)
        return
    if address == RETORNO:
        log.append("RETORNO alcanzado")
        uc.emu_stop()


uc.hook_add(UC_HOOK_CODE, hook_code)

try:
    uc.emu_start(ENTRADA | 1, RETORNO, count=2_000_000)
except UcError as e:
    print("ERROR:", e)
    print("PC = 0x%08x  LR = 0x%08x" % (uc.reg_read(UC_ARM_REG_PC), uc.reg_read(UC_ARM_REG_LR)))
    r0 = uc.reg_read(UC_ARM_REG_R0)
    print("R0 = 0x%08x" % r0)

print("--- log ---")
for l in log[:60]:
    print("  ", l)
print("PC final: 0x%08x" % uc.reg_read(UC_ARM_REG_PC))
print("R0 final: 0x%08x" % uc.reg_read(UC_ARM_REG_R0))
