# Respaldo del sistema - Redmi Watch 5 Active

Fecha: 2026-12-16
Carpeta: `C:\lchz\firmware\respaldo_2.2.111\`

## Archivos y huellas (verificadas)

| Archivo | Tamaño | MD5 |
|---|---|---|
| `upd_lchz.watch.n65agl.2.2.111.bin` | 3,452,039 B | `3B86D2FA0B2572E42BD09B4BFD2DA6EB` |
| `app_main_full.bin` | 5,578,752 B | `3C1B11C0655D038564A7640F32F67395` |

- El `.bin` OTA es el **paquete oficial firmado por Xiaomi** (el mismo que
  instaló la app). Su MD5 coincide con el que esperaba Mi Fitness.
- `app_main_full.bin` es el firmware principal ya descomprimido (para
  análisis; NO es un paquete flasheable tal cual).

## Por qué este respaldo sirve

- El reloj solo acepta firmware **firmado por Xiaomi**: este archivo es
  justo eso, así que es lo que se necesitaría para reinstalar 2.2.111 si algo
  pasa.
- Mientras Xiaomi no borre el CDN, también se puede volver a bajar con la
  URL firmada (guardada en los logs: válida hasta 2027).

## Cómo se usaría (si algún día hace falta)

1. Vía Mi Fitness: cuando la app actualiza el reloj, toma el paquete del
   servidor (o de su cache) y lo manda por Bluetooth.
2. Vía DFU del bootloader: el reloj tiene un modo DFU que acepta el paquete
   por su protocolo. NO usar sin entenderlo: flashear mal puede dejar el
   reloj inservible.

## Advertencia

- Un respaldo en el mismo PC no protege de que falle el disco.
  Copiar esta carpeta a una USB o a la nube cuando se pueda.
- No compartir `token.txt` ni `sn.txt` junto con estos archivos.
