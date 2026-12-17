# 03 — Esferas y protocolo MASS

## Esfera (watchface)

- Fichero `.bin` con magia `5A A5 34 12` al inicio.
- `+0x28` id (cadena ASCII, hasta 64 B), `+0x68` nombre (hasta 64 B).
- Tabla de recursos y estructura interna analizadas en las notas originales; para instalar
  no hace falta entenderla.

## Secuencia de instalación (funciona desde PC)

1. `Command 4/4` (`install_start`) con `{watchface{6:{id, size}}}`.
   Respuesta `4/4` con `installStatus` (0 = proceder, 2 = ya instalada).
2. `Command 22/0` dataUpload con `type=16`, `md5(archivo)`, `size`.
   Respuesta `DataUploadAck` con `chunkSize` (4096 típicamente; 10240 con size=0).
3. Sección MASS (canal 2, en claro, `op=1`):

   ```
   [00][tipo][md5 16B][size u32 LE][datos...][crc32 u32 LE]
   ```

   troceada en partes:

   ```
   [total u16 LE][índice u16 LE (1..total)][trozo de la sección]
   ```

   cada parte se envía como DATA (previo framing SPPv2) y se espera su ACK de enlace.
   Tamaño de trozo = `chunkSize - 4`.
4. `Command 4/1` para activar la esfera (`{2: id}`).

Script funcional: `tools/push_esfera.py`.

## Módulo MASS DL del firmware (lado reloj)

- `mass_pb_handle` (offset de archivo `0x1104D4`): recibe el "mass pb" decodificado:
  - `+0` u16, `+2` u16, `+4` u16 **cmd** (1 = prepare), `+6` byte (nibble alto = **tipo**
    MASS), `+7` byte, `+8..+0x17` md5 (16 B), `+0x18` u32 tamaño total.
  - `cmd=1` → prepare: copia md5 y tamaño al contexto, notifica a la app con
    `0x20a3f4(1, byte+7, md5, 0x10, total, ...)`.
- `mass_prepare_cb` (`0x1101B8`): busca el contexto (`0x15a1e8`), el **downloader** en
  `ctx+0x70`, llama a `0x158ff8` (notificar a la app) y `0x159210` (responder).
  Strings: `mass_prepare_cb fail %d(-1 busy, -2 duplicated, -3 low_storage, -4 low_battery, -5 others)`,
  `motify apps prepare command fail`, `mass_prepare_cb ok ...`.
- `mass_notify_apps` (`0x10FEB4`): recorre downloaders; en `cmd==1` copia 0x16 bytes desde
  `data+6` al callback de la app y llama a `0x20a580`/`0x46b0`.
- El downloader se elige por el nibble alto del byte de tipo: `1` = ficheros/esfera
  (`miwear_file_flinger_download_mass_data_handle`), `2` = firmware/OTA.
- Strings de log: `[I] MASS DL: ## ...` (offsets `0x2c9354..0x2ca43c`), con comprobaciones
  de CRC y MD5 al final de la transferencia.

## Respuesta del dispatcher DFU

- `0x164934(tipo, len)` asigna un buffer de respuesta con cabecera; `0x164990` →
  `0x16419c` → `0x19f970(cola = state[9], struct{..., len, ptr})` encola la respuesta.
- `READ_VERSION` del dispatcher DFU (entrada `0x1005EE`) arma la respuesta y la encola;
  nunca llegó nada al cliente en las pruebas con dataUpload tipo 1.
