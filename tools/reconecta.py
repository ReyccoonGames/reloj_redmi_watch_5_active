"""reconecta.py - intenta reconectar al reloj varias veces y dice si responde."""
import asyncio, sys, time
sys.path.insert(0, r"C:\lchz")
from watch_lib import WatchClient, pb_varint, pb_bytes, parse_fields, aes_ctr


async def main():
    for intento in range(1, 6):
        try:
            async with WatchClient() as w:
                print(f"intento {intento}: CONECTADO y autenticado a las {time.strftime('%H:%M:%S')}")
                return
        except Exception as e:
            print(f"intento {intento}: fallo {type(e).__name__}: {str(e)[:100]}")
            await asyncio.sleep(3)


asyncio.run(main())
