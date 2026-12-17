# 05 — Mapa del firmware 2.2.111

Convenciones: la **app** tiene base VA `0x12026000` (offset de archivo = VA − 0x12026000);
el **bootloader** base VA `0x20000000`. `firmware/app_main_full.bin` es la app
descomprimida; `boot_sec1.bin` el bootloader.

## Bootloader (`boot_sec1.bin`, base `0x20000000`)

| VA | Función |
|---|---|
| `0x2001095C` | Resolver de base `(tipo, flags)` (ver doc 01) |
| `0x20011D98` | Parser FCES: lee contenedor en `0x13000000` (magic FCES, count u8@+1, info_len u32@+5, entradas de 12 B `{id u8, len u32}`) |
| `0x20011FAC` | Wrapper borrado de flash |
| `0x2001203C` | Wrapper lectura de flash |
| `0x2001206E` | Wrapper escritura de flash |
| `0x20011ED8` | Escritura de `dfu_ram_info` (`0x12F01000`) |
| `0x20033C48` | Global `hcpu_offset` |

Drivers de flash: `0x2001891C`, `0x20018B7C`, `0x20018CE4`.
Sin SHA-256/RSA en software: la verificación está en la app.

## App (`app_main_full.bin`, base `0x12026000`)

### DFU

| VA | Función |
|---|---|
| `0x12126090` | Dispatcher DFU (archivo `0x100090`); tabla TBH en `0x1000B0` |
| `0x12125C28` | `dfu_ctrl_request_init_handler` (INIT_REQUEST; exige paquete firmado) |
| `0x12125ED0` | Escritura de `dfu_ram_info` |
| `0x12125FD0` | Wrapper lectura de flash |
| `0x1216DC7C` | `dfu_packet_erase_flash` (HCPU comprimido > 0x352000 asserts) |
| `0x1218A900` | Wrapper escritura de flash (→ `0x121883BA`) |
| `0x1218A2xx`–`0x1218A42A` | `dfu_img_verification` (RSA/SHA-256) |
| `0x122390` | Resolver de bases de la app |
| `0x13E97C` | Verificación RSA del paquete de control |

Mensajes del dispatcher (entradas de la tabla): 0 INIT_REQ, 2, 3 RESUME, 5, 6 IMG_SEND_START,
8 IMG_SEND_END, 10 IMG_SEND_PACKET, 12 TRANSMISSION_END, 14, 16 RETRANSMISSION,
18 READ_VERSION (`0x1005EE`), 20 POWER_OFF, 32 INIT_EXT, 34, 36 LINK_LOSE_CHECK.

`IMAGE_SEND_PACKET`:
- payload en `pkt+0x2E`, longitud `u16[pkt+8] − 0x24`, offset `u32[pkt+0x2A]`,
  índice de paquete `+6`, hash por paquete en `+0xA` validado por `0xFFA80`
  (calculable por un atacante).
- Escribe en `base(img_id, flags) + offset` mediante `0x1218A900` **sin comprobación de
  límites de offset observada** (línea a explorar; bloqueada por el INIT_REQUEST firmado).
- Cabecera de imagen en el array de entorno (`+0x6C`): len `+0x100`, flags `+0x104`,
  img_id `+0x106`, size `+0x108`.

### Tabla de handlers BLE (`0x124C1F68`, archivo `0x49BF68`)

Parejas `{handler|1, id}`: `{0x120FD4B0, 3}`, `{0x120FEC00, 4}`, `{0x120FC2CC, 1}`.

- Handler id 4 (`0x120FEC00`, archivo `0xD8C00`): datos de esfera. Eventos:
  0 = preparar (guarda id en estado), 1 = datos (exige `desc[1]==4`), 4 = fin.
- Handler id 1 (`0x120FC2CC`, archivo `0xD62CC`): reenvía al dispatcher DFU.
  Eventos: 0 = preparar (`state[8]=1`, `state[9]=desc[0]`), 1 = datos (exige `desc[1]==1`,
  llama `0x100090(ptr=desc[4], len=u16[desc+2])`), 3/4 = fin.
- Handler id 3 (`0x120FD4B0`): no analizado a fondo.

### Otros

- `0x12F01000`: `dfu_ram_info` (magia FCES, `ota_addr=0x120a2000`, `dfu_state`).
- Shell de comandos: tabla en `0x49B9A4+` (~80 comandos reales;
  `firmware/shell_comandos_completos.txt`).
- Strings de la app con offsets: `firmware/strings_app.txt`.
- Tabla de apps de notificaciones y drivers: ver `firmware/radiografia_app.txt` y notas.
