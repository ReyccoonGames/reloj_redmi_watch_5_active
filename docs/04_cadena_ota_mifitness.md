# 04 — Cadena OTA de Mi Fitness (APK 3.60.0i)

Reconstruida con androguard sobre `classes7.dex`, `classes9.dex` y `classes12.dex`.

## Flujo

```
CheckUpdate / BluetoothUpgradeViewModel.startGeneralOta
   ├─ DeviceSender.prepareOta(force, 0, version, md5, null, null, onResult, onError)
   │     → Command{1:2, 2:5, 4:{16:{1:force, 3:version, 4:md5}}}   (ver doc 02)
   └─ (onResult OK) DeviceSender.startOta(otaMode=2, otaType=0, path, 4096, listener)
         → GeneralOtaExecutor.start → sendOtaFile()
               → DeviceContact.sendFile(did, 2, getOtaDetailType()=0, path, 4096, listener, 0)
                     → DeviceContactImpl.sendFile
                           → remote.a.sendFile(did, 2, detailType, path, seg, linkType=0, cb)
                                 → DeviceContactEngineImpl.sendFile
                                       → sendMassFile(did, type=2, detailType=0, path, seg, linkType=0, cb)
                                             → MassTransferImpl.sendFile(did, linkType=0, type=2, detailType=0, path, seg, cb, devInfo)
                                                   → FileTask → MassCoreClient.sendFile → MassDataDispatcher
```

## Mapeo de parámetros de `sendFile`

`DeviceContact.sendFile(String did, int a, int b, String path, int seg, listener, int c)`

- `a = 2` → **type**
- `b = getOtaDetailType()` (0 si otaType=0; 15 si otaType=1) → **detailType**
- `c = 0` → **linkType**

`MassDataDispatcher` / `MassCoreClient.getDataTypeByte(a, b)` = `a * 16 + b`:

| Archivo | type | detailType | byte MASS |
|---|---:|---:|---:|
| Esfera | 1 | 0 | **16** (`0x10`) |
| OTA | 2 | 0 | **32** (`0x20`) |

## Cabecera del paquete OTA (`upd_lchz.watch.n65agl.2.2.111.bin`)

Tamaño 3,452,039 B; md5 `3b86d2fa0b2572e42bd09b4bfd2da6eb`.

| Offset | Valor | Interpretación |
|---:|---|---|
| `0x00` | `AD EF CD AF` (`0xAFCDEFAD`) | magia |
| `0x04` | `6F 02 02 00` | versión empaquetada 2.2.111 (b0=mayor, b1=menor, b2=patch) |
| `0x08` | 4 | nº de imágenes |
| `0x0c` | `0x2E718` = 190,232 | tamaño bootloader |
| `0x14` | `0x92807DF0` | ¿CRC/checksum? |
| `0x18` | `0x10003` | flags/versión de formato |
| `0x1c` | `0x31C4C7` = 3,261,639 | app comprimida |
| `0x20` | `0x552000` = 5,578,752 | app descomprimida |
| `0x24` | `0x089A571D` | timestamp/constante |

- El paquete contiene un segundo `ADEFCDAF` en `0x10618` y el primer `FCES` en `0x11F70`.
- La app viene comprimida en 545 bloques deflate; `firmware/app_main_full.bin` es la
  reconstrucción descomprimida (5,578,752 B).
- `firmware/ota_pubkey.der` es la clave pública RSA-2048 extraída del bootloader.

## Lo que envía realmente el teléfono durante el OTA

1. `prepareOta` (Command 2/5) — respuesta no observada con nuestro cliente.
2. `dataUploadRequest{type=32, md5, size}` (Command 22/0) → ACK.
3. Sección MASS con el `.bin` partida en trozos de `chunkSize - 4` bytes (4096).
4. El reloj corta el enlace y procesa el paquete (módulo OTA/bigfile del firmware).

## Módulo OTA/bigfile en el firmware del reloj

- Handler aproximado en `0x173C00`–`0x1743XX`; magia `ADEFCDAF` en `0x34AB4` y `0x173DB0`.
- Tabla de direcciones flash por tipo (1..12): `0x12004000+...`, `0x12064000`,
  `0x120C7000`, `0x13800000`, `0x12000000+0x64000`, `+0xC7000`, etc.
- Strings de log (tag `OTA_TAG`): `mass_file_bin_header=0x%x,file_bin_version=0x%x,%x,%d,%d`,
  `bigfile_revice_processing write_error`, `not_match_head`, `not_match_version`,
  `not_match_version_2`, `file_header`, `end_file_crc`, `Recode_ota_erase_Read`,
  `Recode_ota_write_Read`, `OTA done. wait reboot`, `OTA .fail=%d,%d`, `crc error`,
  `ble dis`, `other mass: %d`.
- Con datos que no son OTA: `[OTA_TAG]not_match_head` → `[OTA_TAG]other mass: 0` → corte
  BLE `ble_dis=22` (el reloj sigue vivo).
- Con el prefijo de 4096 B del paquete real (cabecera válida): el reloj corta BLE y se
  reinicia; vuelve a arrancar 2.2.111 normal tras ~35–40 s. Ver doc 08 (incidente).
