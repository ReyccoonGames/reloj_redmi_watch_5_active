"""push_esfera.py - instala una esfera (.bin) en el Redmi Watch 5 Active por BLE.

Protocolo (Mi Wear protobuf + canal de datos):
  1) Command{type=4, subtype=4, watchface{installStart{id, size}}}
     -> el reloj responde Command{type=4, subtype=4, watchface{installStatus}}
        installStatus 0 = proceder, 2 = ya instalada.
  2) Command{type=22, subtype=0, dataUpload{dataUploadRequest{type=16, md5, size}}}
     -> responde dataUploadAck{chunkSize, resumePosition}
  3) Seccion binaria: [00][10][md5 16B][size u32 LE][archivo][crc32 u32 LE]
     partida en trozos: [total u16 LE][parte u16 LE][seccion]
     enviados por el canal de datos (2) en claro, esperando el ACK de cada uno.
  4) Command{type=4, subtype=1, watchface{watchfaceId}} para activarla.

Uso:
  python push_esfera.py esfera_original.bin --solo-inicio   (solo paso 1)
  python push_esfera.py esfera_original.bin              (instalacion completa)
"""
import asyncio
import hashlib
import struct
import sys
import time
import zlib

from watch_lib import (
    CH_DATA,
    WatchClient,
    _read_varint,
    parse_fields,
    pb_bytes,
    pb_varint,
)

TIPO_ESFERA = 16  # DataUploadRequest.type


def leer_esfera(path: str):
    data = open(path, "rb").read()
    if data[:4] != b"\x5a\xa5\x34\x12":
        raise SystemExit("No es una esfera: falta el magic 5A A5 34 12")
    wf_id = data[0x28:0x68].split(b"\x00")[0].decode(errors="replace")
    wf_name = data[0x68:0xA8].split(b"\x00")[0].decode(errors="replace")
    return wf_id, wf_name, data


def cmd_install_start(wf_id: str, size: int) -> bytes:
    start = pb_bytes(1, wf_id.encode()) + pb_varint(2, size)
    return pb_varint(1, 4) + pb_varint(2, 4) + pb_bytes(6, pb_bytes(6, start))


def cmd_upload_request(md5: bytes, size: int) -> bytes:
    req = pb_varint(1, TIPO_ESFERA) + pb_bytes(2, md5) + pb_varint(3, size)
    return pb_varint(1, 22) + pb_varint(2, 0) + pb_bytes(24, pb_bytes(1, req))


def cmd_set_watchface(wf_id: str) -> bytes:
    return pb_varint(1, 4) + pb_varint(2, 1) + pb_bytes(6, pb_bytes(2, wf_id.encode()))


def cmd_list_watchfaces() -> bytes:
    return pb_varint(1, 4) + pb_varint(2, 0)


def imprime_lista(lista: bytes) -> None:
    i = 0
    while i < len(lista):
        tag, i = _read_varint(lista, i)
        campo, wire = tag >> 3, tag & 7
        if wire != 2:
            break
        ln, i = _read_varint(lista, i)
        cuerpo, i = lista[i:i + ln], i + ln
        if campo != 1:
            continue
        f = parse_fields(cuerpo)
        wid = f.get(1, b"").decode(errors="replace")
        nombre = f.get(2, b"").decode(errors="replace")
        activa = "ACTIVA" if f.get(3) else ""
        borrable = "borrable" if f.get(4) else "fija"
        print(f"   esfera id={wid:14} {nombre:20} {activa:6} {borrable}")


async def main() -> int:
    args = sys.argv[1:]
    if not args:
        print(__doc__)
        return 1
    path = args[0]
    solo_inicio = "--solo-inicio" in args

    wf_id, wf_name, data = leer_esfera(path)
    md5 = hashlib.md5(data).digest()
    print(f"Esfera: {wf_name} (id {wf_id}) - {len(data)} bytes - md5 {md5.hex()}")

    async with WatchClient() as w:
        print("Autenticado. Enviando install_start...")
        await w.send_command(cmd_install_start(wf_id, len(data)))
        cmd = await w.wait_command(20, want=lambda c: c.get(1) == 4 and c.get(2) == 4)
        wf = parse_fields(cmd.get(6, b""))
        status = wf.get(5, 0)
        print(f"install_status = {status}  (0 = nueva, 2 = ya instalada)")
        if solo_inicio:
            return 0

        print("Enviando data upload request...")
        await w.send_command(cmd_upload_request(md5, len(data)))
        cmd = await w.wait_command(20, want=lambda c: c.get(1) == 22 and c.get(2) == 0)
        du = parse_fields(cmd.get(24, b""))
        ack = parse_fields(du.get(2, b""))
        chunk = ack.get(5, 2048)
        resume = ack.get(4, 0)
        print(f"chunkSize = {chunk}  resumePosition = {resume}")

        seccion = bytes([0, TIPO_ESFERA]) + md5 + struct.pack("<I", len(data)) + data
        seccion += struct.pack("<I", zlib.crc32(seccion) & 0xFFFFFFFF)
        parte = chunk - 4
        total = (len(seccion) + parte - 1) // parte

        primera = 1
        if 0 < resume < len(seccion) and resume % parte == 0:
            primera = resume // parte + 1
            print(f"Reanudando desde la parte {primera}/{total}")
        else:
            resume = 0

        print(f"Subiendo {len(seccion) - resume} bytes en {total - primera + 1} partes...")
        t0 = time.monotonic()
        enviados = 0
        for i in range(primera - 1, total):
            trozo = seccion[i * parte:(i + 1) * parte]
            cuerpo = struct.pack("<HH", total, i + 1) + trozo
            seq = await w.send_command(cuerpo, encrypted=False, channel=CH_DATA)
            await w.wait_ack(seq, timeout=10)
            enviados += 1
            if enviados % 20 == 0 or i + 1 == total:
                vel = enviados * parte / max(time.monotonic() - t0, 0.001)
                print(f"   parte {i + 1}/{total}  ({vel / 1024:.0f} KB/s)", flush=True)

        print("Subida completa. Activando esfera...")
        await w.send_command(cmd_set_watchface(wf_id))
        try:
            cmd = await w.wait_command(10, want=lambda c: c.get(1) == 4 and c.get(2) == 1)
            print("set watchface ack:", cmd.get(4, "?"))
        except asyncio.TimeoutError:
            print("Sin ack de set watchface (puede ser normal)")
        await w.send_command(cmd_list_watchfaces())
        cmd = await w.wait_command(15, want=lambda c: c.get(1) == 4 and c.get(2) == 0)
        print("Lista de esferas en el reloj:")
        imprime_lista(cmd.get(6, b""))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(asyncio.run(main()))
    except asyncio.TimeoutError:
        print("\nEl reloj no respondio a tiempo.")
        sys.exit(2)
    except Exception as exc:  # noqa: BLE001 - perdida de conexion BLE
        print(f"\nSe perdio la conexion: {type(exc).__name__}: {exc}")
        print("El reloj conserva lo recibido: vuelve a correr el script y se reanuda.")
        sys.exit(2)
