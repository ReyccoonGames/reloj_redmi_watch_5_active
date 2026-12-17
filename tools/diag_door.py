"""diag_door.py - diagnostico de la puerta: baja logs del reloj, manda prepareOta +
dataUpload tipo 32 con READ_VERSION, y vuelve a bajar logs para ver que registro el reloj.
Solo lectura / datos inertes.
"""
import asyncio, hashlib, struct, sys, time, zlib
sys.path.insert(0, r"C:\lchz")
from watch_lib import WatchClient, pb_varint, pb_bytes, parse_fields, aes_ctr, CH_DATA
from miwear_proto import cmd_prepare_ota, cmd_upload_request, seccion_mass, partes_mass


def cmd_pedir_logs():
    nir = pb_varint(1, 1)
    sir = pb_bytes(50, nir)
    return pb_varint(1, 2) + pb_varint(2, 80) + pb_bytes(4, sir)


async def bajar_logs(w, segundos, ruta):
    await w.send_command(cmd_pedir_logs())
    t0 = time.monotonic()
    buf = bytearray()
    while time.monotonic() - t0 < segundos:
        try:
            ptype, seq, payload = await asyncio.wait_for(w.queue.get(), 0.4)
        except asyncio.TimeoutError:
            continue
        if ptype == 1 or len(payload) < 3:
            continue
        if payload[0] == 2 and payload[1] == 2:
            buf += aes_ctr(w.decryption_key, payload[2:], True)
        elif payload[0] == 2 and payload[1] == 1:
            buf += payload[2:]
    open(ruta, "wb").write(bytes(buf))
    return bytes(buf)


def texto_log(raw):
    i = raw.find(b"\r\n")
    if i < 0:
        return ""
    return raw[i + 2:].replace(b"\x00", b"").decode("utf-8", "replace")


async def main():
    async with WatchClient() as w:
        print("autenticado")
        L1 = texto_log(await bajar_logs(w, 4, r"C:\lchz\logs_antes.bin"))
        print("--- log antes (ultimas lineas) ---")
        for ln in L1.splitlines()[-6:]:
            print("   ", ln[:200])
        # prepareOta
        p = cmd_prepare_ota("2.2.112", "3b86d2fa0b2572e42bd09b4bfd2da6eb", True)
        await w.send_command(p)
        print("prepareOta enviado", p.hex()[:30], "...")
        t0 = time.monotonic()
        while time.monotonic() - t0 < 2:
            try:
                ptype, seq, payload = await asyncio.wait_for(w.queue.get(), 0.3)
            except asyncio.TimeoutError:
                continue
            if ptype != 1:
                print("  RX tras prepare:", ptype, len(payload), payload[:40].hex())
        # dataUpload tipo 32 READ_VERSION
        rv = struct.pack("<HH", 18, 4) + b"\x02\x00\x00\x00"
        md5 = hashlib.md5(rv).digest()
        await w.send_command(cmd_upload_request(32, md5, len(rv)))
        chunk = 1024
        t0 = time.monotonic()
        while time.monotonic() - t0 < 3:
            try:
                ptype, seq, payload = await asyncio.wait_for(w.queue.get(), 0.4)
            except asyncio.TimeoutError:
                continue
            if ptype == 1:
                continue
            print("  RX upload:", ptype, len(payload), payload[:40].hex())
            if len(payload) >= 2 and payload[1] == 2:
                try:
                    cmd = parse_fields(aes_ctr(w.decryption_key, payload[2:], True))
                except Exception:
                    continue
                if cmd.get(1) == 22:
                    du = parse_fields(cmd.get(24, b""))
                    ack = parse_fields(du.get(2, b""))
                    chunk = ack.get(5, 1024)
                    print("  ack tipo 32:", ack.get(2), chunk)
                    break
        for cuerpo in partes_mass(seccion_mass(32, rv, md5), chunk):
            await w.send_command(cuerpo, encrypted=False, channel=CH_DATA)
        print("  parte enviada; esperando 3s...")
        t0 = time.monotonic()
        while time.monotonic() - t0 < 3:
            try:
                ptype, seq, payload = await asyncio.wait_for(w.queue.get(), 0.3)
            except asyncio.TimeoutError:
                continue
            if ptype != 1:
                print("  RX final:", ptype, len(payload), payload[:50].hex())
        L2 = texto_log(await bajar_logs(w, 4, r"C:\lchz\logs_despues.bin"))
        print("--- log despues (completo) ---")
        for ln in L2.splitlines():
            print("   ", ln[:220])
        print("fin")


asyncio.run(main())
