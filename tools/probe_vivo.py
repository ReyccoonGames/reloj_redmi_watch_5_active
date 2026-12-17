"""Prueba viva segura: conecta, autentica y pide la lista de esferas (solo lectura)."""
import asyncio
import sys

sys.path.insert(0, r"C:\lchz")
from watch_lib import WatchClient, pb_varint, pb_bytes, parse_fields


async def main():
    cmd = pb_varint(1, 4) + pb_varint(2, 0)
    async with WatchClient() as w:
        print("AUTENTICADO OK")
        await w.send_command(cmd)
        try:
            r = await w.wait_command(10, want=lambda c: c.get(1) == 4 and c.get(2) == 0)
            raw = r.get(6, b"")
            print("respuesta lista esferas: len", len(raw))
            if raw:
                inner = parse_fields(raw)
                print("campos:", {k: (len(v) if isinstance(v, bytes) else v) for k, v in inner.items()})
        except asyncio.TimeoutError:
            print("sin respuesta a lista de esferas (timeout)")


asyncio.run(main())
