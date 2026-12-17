# 02 — Protocolo BLE MiWear (SPPv2)

## GATT

| UUID | Uso |
|---|---|
| `0000005e-0000-1000-8000-00805f9b34fb` | Notificaciones (RX desde el reloj) |
| `0000005f-0000-1000-8000-00805f9b34fb` | Escrituras (TX hacia el reloj) |

- El enlace debe estar emparejado/cifrado (bond) para usar `005e`.
- Las escrituras deben trocearse en **20 bytes** (`write_gatt_char(..., response=False)`):
  algunos stacks BLE negocian un MTU optimista y el reloj corta el enlace con escrituras
  mayores.

## Framing SPPv2

```
A5 A5 | type (1 byte, nibble bajo) | seq (1 byte) | len u16 LE | crc16-arc u16 LE | payload
```

- `type`: 1 = ACK, 2 = SESSION, 3 = DATA.
- `seq`: contador por paquete DATA; el receptor confirma cada DATA con un paquete ACK
  (`type=1, seq=el mismo, payload vacío`).
- `crc16-arc` = CRC-16/ARC del payload (implementación exacta en `tools/watch_lib.py`,
  port de `XiaomiSppPacketV2.calculatePayloadChecksum`).

## Payload de DATA

```
[canal & 0xF][op] + cuerpo
```

- Canales: `1` = protobuf (comandos), `2` = datos (ficheros), `5` = actividad.
- `op`: `1` = plano, `2` = cifrado.

## Autenticación y cifrado

- Handshake `miwear-auth` (estilo Gadgetbridge):
  - Clave de 16 bytes = token de 32 hex que Mi Fitness guarda en sus logs
    (`XiaomiFit.main.log`). Script: `tools/extrae_llave_nuevo.py`.
  - Derivación HKDF con nonces de teléfono y reloj (`hkdf_miwear_auth`).
- Comandos protobuf (canal 1): **AES-CTR** con la clave derivada.
- Datos de fichero (canal 2): normalmente `op=1` (plano) en subidas; en bajadas (logs) cada
  paquete viene cifrado AES-CTR de forma independiente (`payload[2:]` se descifra por paquete).
- El token cambia tras cada restablecimiento de fábrica del reloj.
- La sesión de la PC con el reloj dura ~1 hora; después el reloj deja de aceptar/renovar y
  hay que repetir el ritual: reset de fábrica → vincular con Mi Fitness → apagar BT del
  celular → modo vinculación del reloj → conectar la PC → extraer token nuevo.

## Comandos (protobuf `Command`)

`Command{ campo1 = type (varint), campo2 = subtype (varint), campoN = payload }`

| Comando | Significado | Payload |
|---|---|---|
| `4/0` | Listar esferas | — |
| `4/4` | Install start de esfera | campo 6 → `{6:{1:id, 2:size}}` |
| `4/1` | Activar esfera | campo 6 → `{2:id}` |
| `22/0` | dataUpload | campo 24 → `DataUpload{1: DataUploadRequest}` |
| `2/5` | prepareOta | campo 4 → `sir{16: hir{1:force, 3:version, 4:md5}}` |
| `2/80` | Pedir logs del reloj | campo 4 → `sir{50: nir{1:1}}` |

### dataUpload (Command 22/0)

```
DataUploadRequest { 1: type, 2: md5 (16 B), 3: size }
DataUploadAck     { 1: md5, 2: status (0 ok, 1 rechazo), 4: resume, 5: chunkSize }
```

- `type` = byte MASS `type*16 + detailType` calculado por `MassDataDispatcher`:

  | tipo | uso |
  |---:|---|
  | 16 (`0x10`) | esfera (watchface) |
  | 32 (`0x20`) | firmware / OTA |
  | 1 | canal especial (reenvía al dispatcher DFU si el byte de sección es 1) |

- Barridos en vivo: `1..20` → solo 1 y 16 aceptados; `0..80` → solo 0 (estado "busy" tras
  sesiones pendientes); 32 aceptado con status 0 y chunk 4096 (ver `07_experimentos_en_vivo.md`).

### prepareOta (Command 2/5)

Bytes exactos observados al reconstruir `DeviceSender.prepareOta`:

```
08 02 10 05 22 <len> 82 01 <len> 1a 07 "2.2.111" 22 20 "<md5 hex 32>"
```

- `hir{1: force (bool, se omite si false), 3: version (p.ej. "2.2.111"), 4: md5 (hex)}`
- `sir{16: hir}`, dentro de `Command{1:2, 2:5, 4: sir}`.
- En vivo el reloj no respondió a este comando (solo ACK de enlace), con varias versiones
  y `force` 0/1.

Ver `tools/miwear_proto.py` para construir todos estos mensajes.
