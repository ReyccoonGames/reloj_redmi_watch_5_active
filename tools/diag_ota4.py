"""diag_ota4.py - prefijo real del OTA + prepareOta, luego poll rapido de reconexion
y captura de logs para ver los OTA_TAG antes/despues del reinicio."""
import asyncio, hashlib, struct, sys, time
sys.path.insert(0, r"C:\lchz")
from watch_lib import WatchClient, pb_varint, pb_bytes, parse_fields, aes_ctr, CH_DATA
from miwear_proto import cmd_prepare_ota, cmd_upload_request, seccion_mass, partes_mass

OTA = r"C:\lchz\firmware\upd_lchz.watch.n65agl.2.2.111.bin"
PREFIJO = 4096
VERSION = "2.2.111"


def cmd_pedir_logs():
    return pb_varint(1, 2) + pb_varint(2, 80) + pb_bytes(4, pb_bytes(50, pb_varint(1, 1)))


def texto_log(raw):
    i = raw.find(b"\r\n")
    return raw[i + 2:].replace(b"\x00", b"").decode("utf-8", "replace") if i >= 0 else ""


async def bajar_logs(w, segundos=2.5):
    await w.send_command(cmd_pedir_logs())
    t0 = time.monotonic()
    buf = bytearray()
    while time.monotonic() - t0 < segundos:
        try:
            ptype, seq, payload = await asyncio.wait_for(w.queue.get(), 0.3)
        except asyncio.TimeoutError:
            continue
        if ptype == 1 or len(payload) < 3:
            continue
        if payload[0] == 2 and payload[1] == 2:
            buf += aes_ctr(w.decryption_key, payload[2:], True)
        elif payload[0] == 2 and payload[1] == 1:
            buf += payload[2:]
    return texto_log(bytes(buf))


async def main():
    datos = open(OTA, "rb").read()
    md5_total = hashlib.md5(datos).hexdigest()
    pref = datos[:PREFIJO]
    md5_pref = hashlib.md5(pref).digest()
    try:
        async with WatchClient() as w:
            print("autenticado", time.strftime("%H:%M:%S"))
            # ver logs previos (por si quedo algo del intento anterior)
            t = await bajar_logs(w, 2.5)
            print("--- log previo (OTA/Power) ---")
            for ln in t.splitlines():
                if "OTA_TAG" in ln or "Power" in ln or "DISCONN" in ln:
                    print("   ", ln[:190])
            await w.send_command(cmd_prepare_ota(VERSION, md5_total, True))
            await asyncio.sleep(0.5)
            await w.send_command(cmd_upload_request(32, md5_pref, len(pref)))
            chunk = 1024
            t0 = time.monotonic()
            while time.monotonic() - t0 < 3:
                try:
                    ptype, seq, payload = await asyncio.wait_for(w.queue.get(), 0.4)
                except asyncio.TimeoutError:
                    continue
                if ptype == 1:
                    continue
                if len(payload) >= 2 and payload[1] == 2:
                    try:
                        cmd = parse_fields(aes_ctr(w.decryption_key, payload[2:], True))
                    except Exception:
                        continue
                    if cmd.get(1) == 22:
                        du = parse_fields(cmd.get(24, b""))
                        ack = parse_fields(du.get(2, b""))
                        chunk = ack.get(5, 1024)
                        print("  ack:", ack.get(2), chunk)
                        break
            partes = partes_mass(seccion_mass(32, pref, md5_pref), chunk)
            for i, cuerpo in enumerate(partes):
                try:
                    await w.send_command(cuerpo, encrypted=False, channel=CH_DATA)
                    print(f"  parte {i+1}/{len(partes)} enviada {time.strftime('%H:%M:%S')}")
                except Exception as e:
                    print("  fallo envio:", type(e).__name__, str(e)[:70]); break
                await asyncio.sleep(0.01)
            t0 = time.monotonic()
            while time.monotonic() - t0 < 6:
                try:
                    ptype, seq, payload = await asyncio.wait_for(w.queue.get(), 0.3)
                except asyncio.TimeoutError:
                    continue
                if ptype != 1:
                    print("  RX:", ptype, len(payload), payload[:40].hex())
    except Exception as e:
        print("  excepcion:", type(e).__name__, str(e)[:80], time.strftime("%H:%M:%S"))

    print("poll reconexion...")
    for intento in range(40):
        await asyncio.sleep(1)
        try:
            async with WatchClient() as w:
                ts = time.strftime("%H:%M:%S")
                t = await bajar_logs(w, 2.5)
                print(f"== reconectado {ts} (intento {intento}) log:")
                for ln in t.splitlines():
                    if ln.strip():
                        print("   ", ln[:200])
                open(rf"C:\lchz\logs_ota4_{ts.replace(':','')}.txt", "w", encoding="utf-8").write(t)
                # segunda lectura por si cambio
                await asyncio.sleep(2)
                t2 = await bajar_logs(w, 2.5)
                if t2 != t:
                    print(f"== log actualizado {time.strftime('%H:%M:%S')}:")
                    for ln in t2.splitlines():
                        if ln.strip():
                            print("   ", ln[:200])
                break
        except Exception as e:
            if intento % 5 == 0:
                print("  esperando...", intento, time.strftime("%H:%M:%S"), type(e).__name__)
    print("fin")


asyncio.run(main())
