"""sube_archivo.py - sube un archivo al reloj por el canal MASS (dataUpload) y escucha.

Uso:
  python sube_archivo.py <archivo> [tipo=32] [--prepare version md5hex] [--force]

Ejemplos:
  python sube_archivo.py firmware/dfu_read_version.bin 32
  python sube_archivo.py firmware/dfu_read_version.bin 1
  python sube_archivo.py firmware/dfu_read_version.bin 32 --prepare 2.2.111 3b86...eb

OJO: este script NO sabe si el reloj instalara el archivo; solo replica el
transporte (DataUpload + seccion MASS). Usar solo con datos inertes hasta
que exista backup y diseno de prueba seguro.
"""
import asyncio
import hashlib
import sys
import time

sys.path.insert(0, r"C:\lchz")
from watch_lib import WatchClient, parse_fields, aes_ctr, CH_DATA
from miwear_proto import cmd_upload_request, cmd_prepare_ota, seccion_mass, partes_mass


async def escuchar(w, segundos, etiqueta, max_items=40):
    print(f"-- escuchando {segundos}s ({etiqueta})")
    t0 = time.monotonic()
    n = 0
    while time.monotonic() - t0 < segundos and n < max_items:
        try:
            ptype, seq, payload = await asyncio.wait_for(w.queue.get(), 0.4)
        except asyncio.TimeoutError:
            continue
        if ptype == 1:  # ACK de enlace
            continue
        n += 1
        print(f"  RX type={ptype} seq={seq} len={len(payload)} raw={payload[:60].hex()}")
        if len(payload) >= 2 and payload[1] == 2:
            try:
                cmd = parse_fields(aes_ctr(w.decryption_key, payload[2:], True))
                print("     cmd:", {k: (v.hex()[:80] if isinstance(v, bytes) else v) for k, v in cmd.items()})
            except Exception as e:
                print("     parse err", e)


async def main():
    args = sys.argv[1:]
    if not args:
        print(__doc__)
        return
    path = args[0]
    tipo = 32
    prepare = None
    force = False
    i = 1
    while i < len(args):
        if args[i] == "--prepare":
            prepare = (args[i + 1], args[i + 2])
            i += 3
        elif args[i] == "--force":
            force = True
            i += 1
        else:
            tipo = int(args[i], 0)
            i += 1
    datos = open(path, "rb").read()
    md5 = hashlib.md5(datos).digest()
    print(f"archivo {path}: {len(datos)} B, md5 {md5.hex()}, tipo {tipo}")

    async with WatchClient() as w:
        print("autenticado")
        if prepare:
            p = cmd_prepare_ota(prepare[0], prepare[1], force)
            await w.send_command(p)
            print("prepareOta ->", p.hex())
            await escuchar(w, 4, "respuesta a prepareOta")
        await w.send_command(cmd_upload_request(tipo, md5, len(datos)))
        chunk = 1024
        deadline = time.monotonic() + 4
        while time.monotonic() < deadline:
            try:
                ptype, seq, payload = await asyncio.wait_for(w.queue.get(), 0.5)
            except asyncio.TimeoutError:
                continue
            if ptype == 1:
                continue
            print(f"  RX type={ptype} seq={seq} len={len(payload)} raw={payload[:50].hex()}")
            if len(payload) >= 2 and payload[1] == 2:
                try:
                    cmd = parse_fields(aes_ctr(w.decryption_key, payload[2:], True))
                except Exception:
                    continue
                if cmd.get(1) == 22:
                    du = parse_fields(cmd.get(24, b""))
                    ack = parse_fields(du.get(2, b""))
                    chunk = ack.get(5, 1024)
                    print(f"  dataUpload ACK: status={ack.get(2)} chunk={chunk} resume={ack.get(4)}")
                    if ack.get(2) != 0:
                        print("  RECHAZADO / busy")
                        return
                    break
        else:
            print("  sin ACK de dataUpload")
            return
        seccion = seccion_mass(tipo, datos, md5)
        partes = partes_mass(seccion, chunk)
        for idx, cuerpo in enumerate(partes, 1):
            await w.send_command(cuerpo, encrypted=False, channel=CH_DATA)
            print(f"  parte {idx}/{len(partes)} enviada ({len(cuerpo)} B)")
            await asyncio.sleep(0.02)
        await escuchar(w, 6, f"respuesta tras subir tipo {tipo}")
        print("fin")


asyncio.run(main())
