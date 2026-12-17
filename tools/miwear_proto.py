"""miwear_proto.py - constructores de mensajes MiWear (protobuf) del Redmi Watch 5 Active.

Reune lo aprendido de las pruebas en vivo y del APK de Mi Fitness:
  * Command 4/x  -> esferas (lista, installStart, activar)
  * Command 22/0 -> dataUpload: DataUploadRequest{type, md5, size}
  * Command 2/5  -> prepareOta (lo que Mi Fitness manda antes del OTA)
  * Seccion MASS -> [0][tipo][md5(16)][size u32 LE][datos][crc32 u32 LE]

Tipos MASS (byte de tipo = type*16 + detailType, ver MassDataDispatcher):
  * 16  (0x10) = esfera        (DataUploadRequest.type = 16)
  * 32  (0x20) = firmware/OTA  (DataUploadRequest.type = 32)
  * 1   (0x01) = canal especial (unico otro aceptado en barridos)
"""
import hashlib
import struct
import zlib

from watch_lib import pb_bytes, pb_varint

TIPO_ESFERA = 16
TIPO_OTA = 32
TIPO_ESPECIAL = 1


# ------------------------------------------------------------------ comandos
def cmd_list_watchfaces() -> bytes:
    return pb_varint(1, 4) + pb_varint(2, 0)


def cmd_install_start(wf_id: str, size: int) -> bytes:
    start = pb_bytes(1, wf_id.encode()) + pb_varint(2, size)
    return pb_varint(1, 4) + pb_varint(2, 4) + pb_bytes(6, pb_bytes(6, start))


def cmd_set_watchface(wf_id: str) -> bytes:
    return pb_varint(1, 4) + pb_varint(2, 1) + pb_bytes(6, pb_bytes(2, wf_id.encode()))


def cmd_upload_request(tipo: int, md5: bytes, size: int) -> bytes:
    """Command{1:22, 2:0, 24: DataUpload{1: DataUploadRequest{1:tipo,2:md5,3:size}}}"""
    req = pb_varint(1, tipo) + pb_bytes(2, md5) + pb_varint(3, size)
    return pb_varint(1, 22) + pb_varint(2, 0) + pb_bytes(24, pb_bytes(1, req))


def cmd_prepare_ota(version: str, md5_hex: str, force: bool = False) -> bytes:
    """Command{1:2, 2:5, 4: sir}; sir{16: hir}; hir{1:force, 3:version, 4:md5}."""
    hir = b""
    if force:
        hir += pb_varint(1, 1)
    hir += pb_bytes(3, version.encode())
    hir += pb_bytes(4, md5_hex.encode())
    sir = pb_bytes(16, hir)
    return pb_varint(1, 2) + pb_varint(2, 5) + pb_bytes(4, sir)


# ------------------------------------------------------------------ seccion MASS
def seccion_mass(tipo: int, datos: bytes, md5: bytes | None = None) -> bytes:
    md5 = md5 or hashlib.md5(datos).digest()
    s = bytes([0, tipo & 0xFF]) + md5 + struct.pack("<I", len(datos)) + datos
    s += struct.pack("<I", zlib.crc32(s) & 0xFFFFFFFF)
    return s


def partes_mass(seccion: bytes, chunk: int) -> list[bytes]:
    """Trocea la seccion en partes [total u16][idx u16 (1..total)][trozo]."""
    parte = max(1, chunk - 4)
    total = (len(seccion) + parte - 1) // parte
    return [struct.pack("<HH", total, i + 1) + seccion[i * parte:(i + 1) * parte]
            for i in range(total)]
