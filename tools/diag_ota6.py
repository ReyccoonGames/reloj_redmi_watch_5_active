"""diag_ota6.py - sube prefijo OTA con la VERSION de cabecera cambiada (2.2.112) y
prepareOta 2.2.112; captura logs antes/despues para ver los OTA_TAG.
Uso: python diag_ota6.py [byte_version=0x70] [version_str=2.2.112] [usar_prepare=1]
"""
import asyncio, hashlib, sys, time
sys.path.insert(0, r"C:\lchz")
from watch_lib import WatchClient, pb_varint, pb_bytes, parse_fields, aes_ctr, CH_DATA
from miwear_proto import cmd_prepare_ota, cmd_upload_request, seccion_mass, partes_mass

OTA = r"C:\lchz\firmware\upd_lchz.watch.n65agl.2.2.111.bin"
PREFIJO = 4096

BYTE_VER = int(sys.argv[1], 0) if len(sys.argv) > 1 else 0x70
VER_STR = sys.argv[2] if len(sys.argv) > 2 else "2.2.112"
USAR_PREP = (sys.argv[3] != "0") if len(sys.argv) > 3 else True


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


def imprime(t, etiqueta):
    print(f"--- {etiqueta} ---")
    for ln in t.splitlines():
        if ln.strip():
            print("   ", ln[:200])


async def main():
    datos = open(OTA, "rb").read()
    pref = bytearray(datos[:PREFIJO])
    print("version cabecera original:", pref[4:8].hex(), "-> nueva:", bytes([BYTE_VER, 2, 2, 0]).hex())
    pref[4] = BYTE_VER
    pref = bytes(pref)
    md5_pref = hashlib.md5(pref).digest()
    md5_total = hashlib.md5(datos).hexdigest()
    corto = True
    try:
        async with WatchClient() as w:
            print("autenticado", time.strftime("%H:%M:%S"))
            imprime(await bajar_logs(w, 2.0), "log previo")
            if USAR_PREP:
                await w.send_command(cmd_prepare_ota(VER_STR, md5_total, True))
                await asyncio.sleep(0.4)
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
                await w.send_command(cuerpo, encrypted=False, channel=CH_DATA)
                print(f"  parte {i+1}/{len(partes)} enviada {time.strftime('%H:%M:%S')}")
                await asyncio.sleep(0.01)
            t0 = time.monotonic()
            while time.monotonic() - t0 < 5:
                try:
                    ptype, seq, payload = await asyncio.wait_for(w.queue.get(), 0.3)
                except asyncio.TimeoutError:
                    continue
                if ptype != 1:
                    print("  RX:", ptype, len(payload), payload[:40].hex())
            # seguimos conectados: leer logs
            imprime(await bajar_logs(w, 3.0), "log tras subida (sin corte)")
            corto = False
    except Exception as e:
        print("  excepcion:", type(e).__name__, str(e)[:90], time.strftime("%H:%M:%S"))
    if corto:
        print("poll reconexion...")
        for intento in range(45):
            await asyncio.sleep(1)
            try:
                async with WatchClient() as w:
                    ts = time.strftime("%H:%M:%S")
                    t = await bajar_logs(w, 2.5)
                    print(f"== reconectado {ts}")
                    imprime(t, "log tras reconexion")
                    open(rf"C:\lchz\logs_ota6_{ts.replace(':','')}.txt", "w", encoding="utf-8").write(t)
                    break
            except Exception:
                if intento % 8 == 0:
                    print("  esperando...", intento, time.strftime("%H:%M:%S"))
    print("fin")


asyncio.run(main())
