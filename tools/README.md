# Herramientas

Scripts Python usados durante la investigación. Están saneados: no contienen tokens,
MAC, seriales ni rutas de usuario. Se leen de variables de entorno:

- `WATCH_MAC` — MAC del reloj (`watch_lib.py`, `vigila_reloj.py`).
- `RELOJ_TOKEN` — token de 16 bytes en hex (32 caracteres) o `token.txt` junto al script.

Muchos scripts usan la ruta base de ejemplo `C:\lchz` y esperan el firmware en
`firmware/`. Cámbiala si tu carpeta está en otro sitio.

## Dependencias

```bash
pip install -r requirements.txt
```

## Lista

| Script | Qué hace |
|---|---|
| `watch_lib.py` | Cliente BLE MiWear: framing SPPv2, handshake/auth, AES-CTR/CCM, envío de comandos |
| `miwear_proto.py` | Constructores de mensajes: comandos esfera, dataUpload, prepareOta, sección MASS, troceado |
| `push_esfera.py` | Instala una esfera `.bin` desde la PC (protocolo completo) |
| `sube_archivo.py` | CLI: sube un archivo por dataUpload con tipo N y `--prepare` opcional (⚠️ no usar con OTA) |
| `baja_logs_reloj2.py` | Pide los logs internos del reloj, descifra y guarda |
| `probe_logs_reloj.py` | Pide logs y muestra paquetes crudos |
| `probe_vivo.py` | Prueba de conexión: lista esferas |
| `reconecta.py` | Reintenta conexión/auth |
| `vigila_reloj.py` | Escanea BLE buscando el reloj (`WATCH_MAC`) |
| `extrae_llave_nuevo.py` | Extrae el token de los logs de Mi Fitness a `token.txt` |
| `desensambla_zona.py` | Desensambla una zona del binario de la app (capstone) |
| `xref_str.py` | Busca referencias (literales) a una cadena del binario |
| `hex_header.py` | Muestra la cabecera del paquete OTA |
| `emula_dfu_header.py` | Emulación con Unicorn del parser offline del bootloader |
| `diag_door.py` | Diagnóstico: logs → prepareOta + dataUpload tipo 32 → logs |
| `diag_ota4.py`, `diag_ota6.py`, `diag_ota7.py`, `diag_ota8.py`, `diag_ota9.py` | Pruebas de subida de prefijos OTA con distinto tamaño/versión y lectura de logs (⚠️ fueron las que bloquearon el reloj; ver `docs/08_incidente_y_lecciones.md`) |

## ⚠️ Advertencia

`sube_archivo.py`, `diag_ota*.py` y todo lo relacionado con `dataUpload tipo 32` /
`prepareOta` **pueden bloquear el reloj de forma irreversible**. No los uses en tu reloj
principal. Ver `DISCLAIMER.md` y `docs/08_incidente_y_lecciones.md`.
