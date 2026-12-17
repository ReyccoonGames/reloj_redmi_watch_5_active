"""baja_logs_reloj2.py - pide logs al reloj, descifra cada paquete del canal 2 y los
guarda en claro. Solo lectura.
"""
import asyncio, sys, time
sys.path.insert(0, r"C:\lchz")
from watch_lib import WatchClient, pb_varint, pb_bytes, aes_ctr


def cmd_pedir_logs():
    nir = pb_varint(1, 1)
    sir = pb_bytes(50, nir)
    return pb_varint(1, 2) + pb_varint(2, 80) + pb_bytes(4, sir)


async def main():
    segs = float(sys.argv[1]) if len(sys.argv) > 1 else 15.0
    salida = sys.argv[2] if len(sys.argv) > 2 else r"C:\lchz\logs_reloj.txt"
    async with WatchClient() as w:
        print("autenticado")
        await w.send_command(cmd_pedir_logs())
        t0 = time.monotonic()
        f = open(salida, "wb")
        n = 0
        total = 0
        while time.monotonic() - t0 < segs:
            try:
                ptype, seq, payload = await asyncio.wait_for(w.queue.get(), 0.5)
            except asyncio.TimeoutError:
                continue
            if ptype == 1 or len(payload) < 3:
                continue
            n += 1
            if payload[0] == 2 and payload[1] == 2:
                dec = aes_ctr(w.decryption_key, payload[2:], True)
            else:
                dec = bytes([payload[0], payload[1]]) + payload[2:]
            f.write(dec)
            total += len(dec)
            if n % 20 == 0:
                print(f"  ... {n} paquetes, {total} B")
                f.flush()
        f.close()
        print("fin:", n, "paquetes,", total, "B ->", salida)


asyncio.run(main())
