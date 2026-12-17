"""Cliente BLE reutilizable para el Redmi Watch 5 Active.

Implementa el framing SPPv2, la sesion y el handshake de autenticacion
(miwear-auth) sobre BLE, basado en el protocolo de Gadgetbridge.
"""
import asyncio
import hashlib
import hmac
import os
import struct
import time

from bleak import BleakClient
from Crypto.Cipher import AES

ADDR = os.environ.get("WATCH_MAC", "")  # MAC del reloj (definir variable de entorno WATCH_MAC)
RX_UUID = "0000005e-0000-1000-8000-00805f9b34fb"
TX_UUID = "0000005f-0000-1000-8000-00805f9b34fb"

TYPE_ACK, TYPE_SESSION, TYPE_DATA = 1, 2, 3
CH_PROTOBUF, CH_DATA, CH_ACTIVITY = 1, 2, 5
OP_PLAIN, OP_ENCRYPTED = 1, 2

# ---------------------------------------------------------------- utilidades


def crc16_arc(data: bytes) -> int:
    """CRC-16/ARC, port exacto de XiaomiSppPacketV2.calculatePayloadChecksum."""
    crc = 0
    for b in data:
        for j in range(8):
            crc = (crc << 1) & 0xFFFFFFFF
            if (((crc >> 16) & 1) ^ ((b >> j) & 1)) == 1:
                crc ^= 0x8005
    r = 0
    for i in range(32):
        r = (r << 1) | ((crc >> i) & 1)
    return r >> 16


def frame(packet_type: int, seq: int, payload: bytes) -> bytes:
    return (
        b"\xa5\xa5"
        + bytes([packet_type & 0xF, seq & 0xFF])
        + struct.pack("<H", len(payload))
        + struct.pack("<H", crc16_arc(payload))
        + payload
    )


def varint(n: int) -> bytes:
    out = bytearray()
    while True:
        b = n & 0x7F
        n >>= 7
        out.append(b | (0x80 if n else 0))
        if not n:
            return bytes(out)


def pb_bytes(field: int, value: bytes) -> bytes:
    return varint((field << 3) | 2) + varint(len(value)) + value


def pb_varint(field: int, value: int) -> bytes:
    return varint((field << 3) | 0) + varint(value)


def pb_float(field: int, value: float) -> bytes:
    return varint((field << 3) | 5) + struct.pack("<f", value)


def _read_varint(data: bytes, i: int):
    n, shift = 0, 0
    while True:
        if i >= len(data):
            raise ValueError("varint truncado")
        b = data[i]
        i += 1
        n |= (b & 0x7F) << shift
        if not b & 0x80:
            return n, i
        shift += 7


def parse_fields(data: bytes) -> dict:
    """Parser protobuf minimo: {numero_campo: valor}."""
    out, i = {}, 0
    while i < len(data):
        tag, i = _read_varint(data, i)
        field, wire = tag >> 3, tag & 7
        if wire == 0:
            val, i = _read_varint(data, i)
        elif wire == 2:
            ln, i = _read_varint(data, i)
            val, i = data[i:i + ln], i + ln
        elif wire == 1:
            val, i = data[i:i + 8], i + 8
        elif wire == 5:
            val, i = data[i:i + 4], i + 4
        elif wire == 3:
            # grupo (deprecado): saltar hasta su end group
            depth = 1
            while depth and i < len(data):
                tag2, i = _read_varint(data, i)
                w2 = tag2 & 7
                if w2 == 3:
                    depth += 1
                elif w2 == 4:
                    depth -= 1
                elif w2 == 0:
                    _, i = _read_varint(data, i)
                elif w2 == 2:
                    ln, i = _read_varint(data, i)
                    i += ln
                elif w2 == 1:
                    i += 8
                elif w2 == 5:
                    i += 4
            continue
        elif wire == 4:
            continue
        else:
            raise ValueError(f"wire type {wire} no soportado")
        out[field] = val
    return out


def hkdf_miwear_auth(secret: bytes, phone_nonce: bytes, watch_nonce: bytes) -> bytes:
    """HKDF-SHA256 (salt = nonces, ikm = secret, info = 'miwear-auth'), 64 bytes."""
    salt = phone_nonce + watch_nonce
    prk = hmac.new(salt, secret, hashlib.sha256).digest()
    out, t = b"", b""
    for i in range(1, 3):
        t = hmac.new(prk, t + b"miwear-auth" + bytes([i]), hashlib.sha256).digest()
        out += t
    return out


def aes_ctr(key: bytes, data: bytes, decrypt: bool) -> bytes:
    """AES-128-CTR con IV = key (asi lo hace el reloj)."""
    cipher = AES.new(key, AES.MODE_CTR, nonce=b"", initial_value=int.from_bytes(key, "big"))
    return cipher.decrypt(data) if decrypt else cipher.encrypt(data)


def aes_ccm_encrypt(key: bytes, nonce12: bytes, data: bytes) -> bytes:
    cipher = AES.new(key, AES.MODE_CCM, nonce=nonce12, mac_len=4)
    ct, tag = cipher.encrypt_and_digest(data)
    return ct + tag


def load_key(path: str = None) -> bytes:
    if path is None:
        path = os.environ.get("RELOJ_TOKEN") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "token.txt")
    key = bytes.fromhex(open(path).read().strip())
    if len(key) != 16:
        raise ValueError("token.txt no tiene 16 bytes")
    return key


# ---------------------------------------------------------------- cliente


class WatchClient:
    """Contexto async: conecta, autentica y deja lista la sesion cifrada."""

    def __init__(self, addr: str = ADDR):
        self.addr = addr
        self.client: BleakClient | None = None
        self.buf = bytearray()
        self.queue: asyncio.Queue = asyncio.Queue()
        self.out_seq = 0
        self.encryption_key: bytes | None = None
        self.decryption_key: bytes | None = None

    async def __aenter__(self):
        self.client = BleakClient(self.addr, timeout=30.0)
        await self.client.connect()
        await self.client.start_notify(RX_UUID, self._on_notify)
        await self._handshake()
        return self

    async def __aexit__(self, *_exc):
        try:
            await self.client.stop_notify(RX_UUID)
        except Exception:
            pass
        try:
            await self.client.disconnect()
        except Exception:
            pass

    # ---- transporte
    def _on_notify(self, _sender, data: bytearray) -> None:
        self.buf.extend(data)
        while True:
            if len(self.buf) < 8 or self.buf[0:2] != b"\xa5\xa5":
                return
            plen = struct.unpack("<H", self.buf[4:6])[0]
            total = 8 + plen
            if len(self.buf) < total:
                return
            pkt = bytes(self.buf[:total])
            del self.buf[:total]
            ptype, seq = pkt[2] & 0xF, pkt[3]
            if ptype == TYPE_DATA:
                asyncio.get_running_loop().create_task(self._send_ack(seq))
            self.queue.put_nowait((ptype, seq, pkt[8:]))

    async def _send_ack(self, seq: int) -> None:
        try:
            await self._write(frame(TYPE_ACK, seq, b""))
        except OSError:
            pass

    async def _write(self, pkt: bytes) -> None:
        # 20 bytes fijos: el reloj corta el enlace con escrituras sin respuesta
        # mas grandes que su MTU real (algunos stacks reportan un maximo optimista).
        for i in range(0, len(pkt), 20):
            await self.client.write_gatt_char(TX_UUID, pkt[i:i + 20], response=False)

    async def _wait_packet(self, ptype: int, timeout: float):
        async def _wait():
            while True:
                item = await self.queue.get()
                if item[0] == ptype:
                    return item
        return await asyncio.wait_for(_wait(), timeout)

    # ---- comandos
    async def send_command(self, payload: bytes, encrypted: bool = True,
                           channel: int = CH_PROTOBUF) -> int:
        seq = self.out_seq
        self.out_seq = (self.out_seq + 1) & 0xFF
        if encrypted:
            assert self.encryption_key is not None
            body = bytes([channel & 0xF, OP_ENCRYPTED]) + aes_ctr(self.encryption_key, payload, False)
        else:
            body = bytes([channel & 0xF, OP_PLAIN]) + payload
        await self._write(frame(TYPE_DATA, seq, body))
        return seq

    async def wait_ack(self, seq: int, timeout: float = 5.0) -> None:
        """Espera el ACK del reloj para un paquete DATA concreto (control de flujo)."""
        async def _wait():
            while True:
                item = await self.queue.get()
                if item[0] == TYPE_ACK and item[1] == seq:
                    return
        await asyncio.wait_for(_wait(), timeout)

    async def wait_command(self, timeout: float, want=None) -> dict:
        deadline = time.monotonic() + timeout
        while True:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise asyncio.TimeoutError
            _, _, payload = await self._wait_packet(TYPE_DATA, remaining)
            opcode = payload[1]
            body = payload[2:]
            if opcode == OP_ENCRYPTED:
                if self.decryption_key is None:
                    continue
                body = aes_ctr(self.decryption_key, body, True)
            try:
                cmd = parse_fields(body)
            except (ValueError, IndexError):
                continue  # mensaje con formato inesperado: se ignora
            if want is None or want(cmd):
                return cmd

    # ---- handshake
    async def _handshake(self) -> None:
        key = load_key()

        sc_payload = bytes([
            0x01,
            0x01, 0x03, 0x00, 0x01, 0x00, 0x00,
            0x02, 0x02, 0x00, 0x00, 0xFC,
            0x03, 0x02, 0x00, 0x20, 0x00,
            0x04, 0x02, 0x10, 0x27,
        ])
        await self._write(frame(TYPE_SESSION, 0, sc_payload))
        await self._wait_packet(TYPE_SESSION, timeout=15)

        # paso 1: nonce del telefono
        phone_nonce = os.urandom(16)
        cmd = pb_varint(1, 1) + pb_varint(2, 26) + pb_bytes(3, pb_bytes(30, pb_bytes(1, phone_nonce)))
        await self.send_command(cmd, encrypted=False)

        # paso 2: nonce + hmac del reloj
        cmd = await self.wait_command(15)
        auth = parse_fields(cmd.get(3, b""))
        watch = parse_fields(auth.get(31, b""))
        watch_nonce, watch_hmac = watch.get(1, b""), watch.get(2, b"")

        derived = hkdf_miwear_auth(key, phone_nonce, watch_nonce)
        self.decryption_key = derived[0:16]
        self.encryption_key = derived[16:32]
        decryption_nonce = derived[32:36]
        encryption_nonce = derived[36:40]

        expected = hmac.new(self.decryption_key, watch_nonce + phone_nonce, hashlib.sha256).digest()
        if not hmac.compare_digest(expected, watch_hmac):
            raise RuntimeError("LLAVE INCORRECTA: el HMAC del reloj no cuadra")

        # paso 3: confirmar identidad
        device_info = (
            pb_varint(1, 0)
            + pb_float(2, 36.0)
            + pb_bytes(3, b"PC")
            + pb_varint(4, 224)
            + pb_bytes(5, b"MX")
        )
        nonce12 = encryption_nonce + struct.pack("<I", 0) + struct.pack("<I", 0)
        step3 = (
            pb_bytes(1, hmac.new(self.encryption_key, phone_nonce + watch_nonce, hashlib.sha256).digest())
            + pb_bytes(2, aes_ccm_encrypt(self.encryption_key, nonce12, device_info))
        )
        cmd = pb_varint(1, 1) + pb_varint(2, 27) + pb_bytes(3, pb_bytes(32, step3))
        await self.send_command(cmd, encrypted=False)

        await self.wait_command(15, want=lambda c: c.get(1) == 1 and c.get(2) == 27)
