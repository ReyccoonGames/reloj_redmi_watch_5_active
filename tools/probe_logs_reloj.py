"""probe_logs_reloj.py - pide los logs al reloj (Command 2/80 con sir{50:{1:1}})
y muestra lo que llegue (DeviceLogDataHandler del APK espera paquetes Command).
Solo lectura: no modifica nada en el reloj.
"""
import asyncio, sys, time
sys.path.insert(0, r"C:\lchz")
from watch_lib import WatchClient, pb_varint, pb_bytes, parse_fields, aes_ctr


def cmd_pedir_logs():
    nir = pb_varint(1, 1)          # Lnir.a = 1
    sir = pb_bytes(50, nir)        # Lsir.a = 50 via l0()
    return pb_varint(1, 2) + pb_varint(2, 80) + pb_bytes(4, sir)


async def main():
    segs = float(sys.argv[1]) if len(sys.argv) > 1 else 20.0
    async with WatchClient() as w:
        print("autenticado")
        p = cmd_pedir_logs()
        print("pedir logs ->", p.hex())
        await w.send_command(p)
        t0 = time.monotonic()
        n = 0
        while time.monotonic() - t0 < segs:
            try:
                ptype, seq, payload = await asyncio.wait_for(w.queue.get(), 0.5)
            except asyncio.TimeoutError:
                continue
            if ptype == 1:
                continue
            n += 1
            print(f"[{time.monotonic()-t0:5.1f}s] RX type={ptype} seq={seq} len={len(payload)} raw={payload[:40].hex()}")
            if len(payload) >= 2 and payload[1] == 2:
                try:
                    cmd = parse_fields(aes_ctr(w.decryption_key, payload[2:], True))
                    vista = {k: (v.hex()[:60] if isinstance(v, bytes) else v) for k, v in cmd.items()}
                    print("    cmd:", vista)
                    for k, v in cmd.items():
                        if isinstance(v, bytes) and len(v) > 1:
                            try:
                                sub = parse_fields(v)
                                print(f"      sub{k}:", {a: (b.hex()[:50] if isinstance(b, bytes) else b) for a, b in sub.items()})
                            except Exception:
                                pass
                except Exception as e:
                    print("    parse err", e)
            if n >= 60:
                break
        print("fin, paquetes recibidos:", n)


asyncio.run(main())
