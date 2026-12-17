# 09 — Plan futuro

## Si el reloj se recupera (o para quien lo reintente con otro)

1. **No repetir el error**: nada de subir prefijos/prefijos con cabecera OTA válida.
2. **Caracterizar antes de escribir**:
   - Desensamblar con direcciones reales el handler OTA/bigfile (`0x173C00`–`0x1743XX`) y
     las funciones que usan `ADEFCDAF`, `mass_file_bin_header`, `not_match_version`,
     `Recode_ota_erase/write`, para saber qué campos valida, en qué dirección de flash
     escribe (tabla de direcciones por tipo) y qué dispara el reinicio.
   - Emular con Unicorn ese handler (ya se emuló con éxito el parser offline del
     bootloader: `tools/emula_dfu_header.py`).
3. **Capturar más logs** justo antes de un reinicio (el log ring se pierde al reiniciar):
   - Probar subidas incompletas o tamaños intermedios con volcado de log en crudo
     (`tools/diag_ota9.py`, ya saneado) sin dejarlo desatendido.
4. **Vía del dispatcher DFU (`0x12126090`)**:
   - `INIT_REQUEST` exige paquete firmado (RSA en `0x13E97C`).
   - Buscar bypass/estado que permita activar `IMG_SEND_PACKET` sin INIT (p. ej. estado
     residual en `dfu_ram_info`, RESUME, INIT_EXT, otro handler).
5. **Backup de flash**: bloqueado por la falta de primitiva de lectura. Candidatos: shell
   de la app, parser FCES, funciones de lectura envueltas por BLE, o un bootloader propio
   una vez se pueda escribir.

## Ecosistema

- El protocolo BLE MiWear ya está implementado en Python (`tools/watch_lib.py`), y las
  esferas se instalan desde PC (`tools/push_esfera.py`).
- Proyectos comunitarios de referencia: Byteria, Mi-Create, EasyFace (diseño de esferas).
- Siguiente meta original: firmware propio completo (app + bootloader) para el reloj,
  pasando por backup verificado.

## Cómo ayudar

- Revisando el desensamblado del handler OTA con Ghidra (base app `0x12026000`, boot
  `0x20000000`) — `firmware/app_main_full.bin` y `boot_sec1.bin` están en el repo.
- Analizando la verificación RSA (`dfu_img_verification`, `0x13E97C`) por si hay fallos.
- Documentando variantes de hardware/firmware equivalentes (`lchz.watch.n65agl`).
