"""vigila_reloj.py - escanea BLE en bucle buscando el reloj (<WATCH_MAC>) o
cualquier dispositivo con pinta de Xiaomi/Redmi/Watch. Uso: python vigila_reloj.py [minutos=5]
"""
import asyncio, os, sys, time
from bleak import BleakScanner

OBJETIVO = os.environ.get("WATCH_MAC", "").upper()  # definir WATCH_MAC
MINUTOS = float(sys.argv[1]) if len(sys.argv) > 1 else 5.0


async def main():
    fin = time.monotonic() + MINUTOS * 60
    vistos = {}
    print(f"vigilando {MINUTOS} min...", flush=True)
    while time.monotonic() < fin:
        try:
            devs = await BleakScanner.discover(timeout=8.0, return_adv=True)
        except Exception as e:
            print("scan err", type(e).__name__, str(e)[:80], flush=True)
            await asyncio.sleep(2)
            continue
        for addr, (d, adv) in devs.items():
            nombre = (d.name or "")
            if addr.upper() == OBJETIVO or any(k in nombre.lower() for k in ("redmi", "xiaomi", "watch", "mi ")):
                if addr not in vistos:
                    print(f"*** {time.strftime('%H:%M:%S')} ENCONTRADO {addr} {nombre!r} rssi={adv.rssi}", flush=True)
                vistos[addr] = time.time()
        if not devs:
            pass
    print("fin vigilancia; vistos:", vistos, flush=True)


asyncio.run(main())
