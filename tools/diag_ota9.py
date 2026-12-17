"""diag_ota9.py - sube prefijos de tamano intermedio del paquete OTA real y lee los logs
en crudo (extrayendo texto imprimible) para cazar OTA_TAG antes de un posible reinicio.
Uso: python diag_ota9.py [N1 N2 ...]
"""
import asyncio, hashlib, re, sys, time
sys.path.insert(0, r"C:\lchz")
from watch_lib import WatchClient, pb_varint, pb_bytes, parse_fields, aes_ctr, CH_DATA
from miwear_proto import cmd_prepare_ota, cmd_upload_request, seccion_mass, partes_mass

OTA = r"C:\lchz\firmware\upd_lchz.watch.n65agl.2.2.111.bin"
VER = "2.2.111"
TAMANOS = [int(x) for x in sys.argv[1:]] or [256, 512, 1024, 2048]


def cmd_pedir_logs():
    return pb_varint(1, 2) + pb_varint(2, 80) + pb_bytes(4, pb_bytes(50, pb_varint(1, 1)))


def lineas(raw):
    txt = raw.decode("utf-8", "replace")
    out = []
    for ln in re.split(r"[\r\n]+", txt):
        ln = "".join(ch for ch in ln if ch == "\t" or 32 <= ord(ch) < 127 or ord(ch) > 160)
        if re.search(r"\[(OTA_TAG|CONNECT_TAG|DISCONN_TAG|Power|SYSTEM_OP|SLEEP_TAG|CHARGE_TAG|SPP|DFU|dfu)", ln):
            out.append(ln[:210])
    return out


async def pedir_logs_crudo(w, segundos=2.5):
    await w.send_command(cmd_pedir_logs())
    buf = bytearray()
    t0 = time.monotonic()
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
    return bytes(buf)


async def main():
    datos = open(OTA, "rb").read()
    md5_total = hashlib.md5(datos).hexdigest()
    for n in TAMANOS:
        pref = datos[:n]
        md5_pref = hashlib.md5(pref).digest()
        print("=" * 70)
        print(f"N={n} md5={md5_pref.hex()}")
        vivo = True
        rc = True
        try:
            async with WatchClient() as w:
                try:
                    await w.send_command(cmd_prepare_ota(VER, md5_total, True))
                    await asyncio.sleep(0.2)
                    await w.send_command(cmd_upload_request(32, md5_pref, len(pref)))
                    chunk = 4096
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
                                chunk = ack.get(5, 4096)
                                print("  ack:", ack.get(2), chunk)
                                break
                    partes = partes_mass(seccion_mass(32, pref, md5_pref), chunk)
                    for i, cuerpo in enumerate(partes):
                        await w.send_command(cuerpo, encrypted=False, channel=CH_DATA)
                    print(f"  enviadas {len(partes)} parte(s) {time.strftime('%H:%M:%S')}")
                    await asyncio.sleep(1.0)
                    raw = await pedir_logs_crudo(w, 3.0)
                    print(f"  log crudo {len(raw)} B:")
                    for ln in lineas(raw):
                        print("    ", ln)
                    open(rf"C:\lchz\logs_n{n}.bin", "wb").write(raw)
                    await asyncio.sleep(2.0)
                    raw2 = await pedir_logs_crudo(w, 2.5)
                    nuevas = [l for l in lineas(raw2) if l not in lineas(raw)]
                    if nuevas:
                        print("  log actualizado (+2s):")
                        for ln in nuevas:
                            print("    ", ln)
                        open(rf"C:\lchz\logs_n{n}_b.bin", "wb").write(raw2)
                    print("  -> sigue vivo (sin corte)")
                    vivo = True
                    rc = False
                except Exception as e:
                    print("  excepcion:", type(e).__name__, str(e)[:90], time.strftime("%H:%M:%S"))
                    vivo = False
                    rc = True
        except Exception as e:
            print("  conexion fallo:", type(e).__name__, str(e)[:90])
            vivo = False
            rc = True
        if not vivo and rc:
            print("  poll reconexion...")
            for intento in range(45):
                await asyncio.sleep(1)
                try:
                    async with WatchClient() as w:
                        ts = time.strftime("%H:%M:%S")
                        raw = await pedir_logs_crudo(w, 2.5)
                        print(f"  == reconectado {ts} (intento {intento}) log:")
                        for ln in lineas(raw):
                            print("    ", ln)
                        open(rf"C:\lchz\logs_n{n}_recon_{ts.replace(':','')}.bin", "wb").write(raw)
                        break
                except Exception:
                    if intento % 8 == 0:
                        print("    esperando...", intento, time.strftime("%H:%M:%S"))
        await asyncio.sleep(1)
    print("fin")


asyncio.run(main())
