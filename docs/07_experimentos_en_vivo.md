# 07 — Experimentos en vivo (cronología y resultados)

Todas las pruebas fueron sobre un único reloj real, en ventanas de ~1 hora tras el ritual
de vinculación (reset → Mi Fitness → BT del celular apagado → modo vinculación → PC).

## Fase 1 — Esferas (éxito)

- Auth con token del log de Mi Fitness: OK.
- Listado de esferas (`Command 4/0`): 128 B de respuesta.
- Instalación completa de una esfera propia con `push_esfera.py` (Command 4/4,
  dataUpload tipo 16, sección MASS, Command 4/1): **funciona**.

## Fase 2 — Sondeo de dataUpload

- Barrido `DataUploadRequest.type` 1..20 con size=0 y md5 ceros:
  - solo `type=1` aceptado (chunk 10240), el resto rechazado (status=1);
    `type=16` (esfera) también válido.
- Barrido 0..80 (tras sesiones previas): solo `type=0` aceptado; los demás rechazados
  (el canal queda "busy" un rato tras un upload pendiente/rechazado).
- Subida de `READ_VERSION` DFU (`12 00 04 00 02 00 00 00`) o `INIT_REQUEST` basura por
  `type=1`: ACK de dataUpload OK, parte ACK-eada, **sin respuesta DFU** en 6–12 s por
  ninguna característica notificable (`005e`, `aa03`, `aa04`, `fdab0002`, `fdab0003`,
  `4a02`).

## Fase 3 — Ingeniería inversa del APK

- Cadena completa del OTA y `prepareOta` (ver doc 04).
- Tipo MASS real del OTA = **32** (`type=2, detailType=0`).

## Fase 4 — Tipo 32 y prepareOta

- `prepareOta` (Command 2/5) con versiones 2.2.111/110/112, 3.0.0, 9.9.9 y `force` 0/1:
  el reloj solo responde ACK de enlace, ninguna respuesta de comando.
- Subida de `READ_VERSION` por `type=32`: ACK status=0 chunk=4096, parte ACK-eada;
  logs del reloj: `[OTA_TAG]not_match_head` → `[OTA_TAG]other mass: 0` → corte BLE
  (`ble_dis=22`), el reloj sigue vivo y reconecta.

## Fase 5 — Logs del reloj

- Descubrimiento del comando `Command 2/80` para bajar los logs del reloj (doc 06).
- Se observó que `other mass: N` varía (0, 3, 6) y que el log ring se pierde al reiniciar.

## Fase 6 — Prefijos del paquete OTA real (⚠️ germen del incidente)

- Subida de los primeros **4096 B** del paquete real 2.2.111 (cabecera `AD EF CD AF`) con
  `prepareOta`: el reloj corta BLE y **se reinicia** (~35–40 s sin estar disponible);
  vuelve a arrancar 2.2.111 normal (log `[Power]open_power=1,170,V2.2.111,...`).
  Repetido varias veces con el mismo resultado.
- Variante con la versión de cabecera cambiada a 2.2.112: mismo comportamiento (reinicio).
- Subida **parcial** (solo parte 1/2 de la sección): ACK, sin corte inmediato; a los ~9 s
  `[OTA_TAG]other mass: 6` y `ble_dis=34`.
- Subida de solo **64 B** (cabecera sin payload): el reloj no corta ni reinicia.
- Tras varias repeticiones (incluido un script en segundo plano con tamaños 256/512 B que
  pudo reconectar), el reloj dejó de responder y la pantalla quedó negra (ver doc 08).

## Conclusión de las pruebas

El camino `dataUpload tipo 32` **sí entra al módulo OTA** del reloj (no al dispatcher DFU
directamente), pero las validaciones/escritura del módulo no se llegaron a caracterizar
por completo antes del bloqueo. El dispatcher DFU (`0x12126090`) sigue siendo la otra vía
(línea de investigación pendiente, bloqueada por el `INIT_REQUEST` firmado).
