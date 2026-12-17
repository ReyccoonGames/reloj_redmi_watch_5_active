# 01 — Arquitectura del dispositivo

## Hardware / software observado

| Dato | Valor |
|---|---|
| Modelo comercial | Redmi Watch 5 Active (M2351W1) |
| Nombre interno | `lchz.watch.n65agl` |
| SoC | SiFli SF32LB551 (Cortex-M33, doble núcleo HCPU/LCPU) |
| RTOS | RT-Thread |
| GUI | LVGL |
| BLE | SIBLES |
| Almacenamiento KV | FlashDB / FAL |
| Flash principal | 16 MB @ `0x12000000` (memoria mapeada XIP) |
| Flash de datos | 8 MB @ `0x13000000` (mapeada) |
| Pantalla | 320×385 |
| Firmware inicial | 2.2.110 → actualizado a 2.2.111 durante la investigación |

## Mapa de memoria relevante

- `0x12000000` — base de la flash principal (imágenes de arranque/app, tablas FAL, etc.).
- `0x13000000` — base de la flash de datos; el parser FCES del bootloader lee aquí el
  contenedor de ficheros/recursos.
- `0x12F01000` — bloque `dfu_ram_info` (32 B + cabecera FCES): guarda `ota_addr` (0x120a2000),
  estado DFU, etc. Lo escriben el bootloader y la app.
- `0x120a2000` — `ota_addr` / zona de staging OTA referenciada por `dfu_ram_info`.
- `0x20000000` — RAM de ejecución del bootloader (las direcciones del bootloader son de
  ejecución; el binario `boot_sec1.bin` se mapea ahí).
- `0x603...` — PSRAM (algunos globales de la app viven ahí).

## Arranque

1. Boot ROM / primera etapa → bootloader (en RAM `0x20000000`).
2. El bootloader:
   - evalúa el estado DFU (`dfu_ram_info`, `dfu_state`, `ota_addr`),
   - parsea el contenedor FCES (cabecera en `0x13000000`) y localiza el offset HCPU,
   - si hay actualización pendiente válida, instala; si no, arranca la app en `0x12026000`.
3. Resolver de bases del bootloader `0x2001095C(tipo, flags)`:
   - HCPU (0) → `0x12026000` o `0x13000000 + hcpu_offset` si `flags & 0x10`
     (`DFU_FLAG_COMPRESS`),
   - LCPU (6) → `0x13567000` / `0x13000000`,
   - 3 → `0x12578000`; 4 → `0x12C8B000`; 5 → `0x13800000`; 7/8 → `0x13000000`;
     11 → `0x12004000`.

## Verificación de seguridad

- El bootloader **no** contiene constantes SHA-256/RSA en software: la verificación
  `dfu_img_verification` vive en la app (alrededor de `0x1218A2xx`–`0x1218A42A`,
  string `dfu_img_verification`, offset de archivo `0x164434`).
- `INIT_REQUEST` del protocolo DFU exige un paquete de control firmado
  (Hash32 + contenido + Sig256; verificación RSA en `0x13E97C`).
- Existe una clave pública RSA-2048 extraída del bootloader (`firmware/ota_pubkey.der`).
- El efuse `SECURE_ENABLED` no se pudo leer remotamente (línea de investigación aparte).

Ver `05_firmware_mapa.md` para direcciones concretas.
