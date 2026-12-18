# Redmi Watch 5 Active — investigación y herramientas

Documentación y utilidades de ingeniería inversa **software-only** (sin abrir el reloj, sin
soldar, sin JTAG/SWD) sobre el **Redmi Watch 5 Active** (modelo M2351W1).

Datos internos del modelo, por si sirven de referencia: su nombre clave es
`lchz.watch.n65agl` y usa el SoC SiFli SF32LB551 (Cortex-M33, RT-Thread, LVGL, SIBLES,
FlashDB).

> ⚠️ **AVISO IMPORTANTE — LEER ANTES DE USAR CUALQUIER COSA**
> Este repositorio documenta experimentos reales. **El reloj con el que se investigó quedó
> bloqueado (no enciende) tras las pruebas de subida OTA descritas en
> [`docs/08_incidente_y_lecciones.md`](docs/08_incidente_y_lecciones.md).** No uses los
> scripts de escritura/OTA en tu único reloj. Todo es con fines educativos y de
> investigación; sin garantía de ningún tipo. Ver [`DISCLAIMER.md`](DISCLAIMER.md) y
> [`NOTICE.md`](NOTICE.md).
>
> **Sin afiliación con Xiaomi / Mi Fitness / SiFli.** Las marcas pertenecen a sus dueños y
> se usan solo para identificar el dispositivo. El APK y el firmware de `apk/` y
> `firmware/` son propiedad de Xiaomi, se incluyen solo con fines de estudio y **no** están
> cubiertos por la licencia del repo; cualquier titular puede pedir su retirada vía issue.

## Estado de la investigación (~90% de conocimiento, dispositivo bloqueado)

| Área | Estado |
|---|---|
| Protocolo BLE MiWear (auth, cifrado, framing) | ✅ Implementado y funcionando desde PC |
| Instalación de esferas propias desde PC | ✅ Funciona (`tools/push_esfera.py`) |
| Cadena OTA de Mi Fitness (APK → mass → dataUpload) | ✅ Reconstruida estáticamente |
| Firmware (bootloader + app) | ✅ Mapeado en lo esencial (DFU, FCES, flash, MASS DL, OTA) |
| Logs internos del reloj por BLE | ✅ Descarga y descifrado funcional |
| Primitiva nativa (lectura/escritura/ejecución) | ❌ No conseguida |
| Backup de flash | ❌ Bloqueado por lo anterior |
| Propio firmware / bootloader | ❌ Pendiente |
| Recuperación del reloj bloqueado | ⏳ Pendiente (cargador / servicio técnico) |

El detalle cronológico del trabajo está resumido en `docs/`; las notas internas de la
investigación no se publican (contenían datos personales, ya eliminados).

## Contenido

```
docs/
  01_arquitectura.md          SoC, memoria, particiones, arranque
  02_protocolo_ble_miwear.md  SPPv2, auth HKDF, AES, comandos protobuf
  03_esferas_y_mass.md        Formato de esfera y protocolo MASS (dataUpload tipo 16)
  04_cadena_ota_mifitness.md  Lo que hace Mi Fitness 3.60.0i para el OTA
  05_firmware_mapa.md         Direcciones y funciones clave del firmware 2.2.111
  06_logs_del_reloj.md        Cómo pedir y descifrar los logs del reloj
  07_experimentos_en_vivo.md  Cronología de pruebas y resultados
  08_incidente_y_lecciones.md Qué se hizo mal y por qué se bloqueó el reloj
  09_plan_futuro.md           Siguientes pasos si el reloj revive / para otros
tools/                        Scripts Python (ver tools/README.md)
firmware/                     Paquete OTA 2.2.111, app reconstruida, strings, etc.
apk/                          Mi Fitness 3.60.0i (base + arm64)
```

## Inicio rápido

```bash
pip install -r tools/requirements.txt
export WATCH_MAC="XX:XX:XX:XX:XX:XX"     # MAC de tu reloj (NO viene en el repo)
export RELOJ_TOKEN="<32 hex>"            # token de 16 bytes (ver docs/02)
python tools/watch_lib.py               # prueba de conexión/auth
```

- El token de 16 bytes (32 hex) se obtiene de los logs de Mi Fitness en el teléfono
  (`XiaomiFit.main.log`): ver `tools/extrae_llave_nuevo.py`.
- La MAC del reloj no está en el repo; se obtiene escaneando BLE.
- Varios scripts usan una ruta base de ejemplo `C:\lchz`; cámbiala por la ruta donde
tengas el proyecto (o define las variables de entorno) si no coincide.
- `apk/mifitness_base.apk` pesa ~136 MB y **supera el límite de 100 MB por archivo de
  GitHub** para git normal: usa **Git LFS** (`git lfs track "*.apk"`) o súbelo como
  *release asset* en lugar de incluirlo en el commit.

## Autor

**Reyccoon** — investigación, ingeniería inversa, documentación y herramientas.

## Créditos y agradecimientos

Este trabajo se apoya en investigaciones y proyectos abiertos de la comunidad. Todo el
mérito de las bases previas es de sus autores (ver [`CREDITS.md`](CREDITS.md) para el
detalle):

- **Gadgetbridge** — implementación abierta del protocolo MiWear/SPPv2, autenticación
  `miwear-auth`, framing y CRC; `tools/watch_lib.py` se basa en ese protocolo.
- **Byteria** — investigación comunitaria previa sobre este mismo reloj.
- **Mi-Create** y **EasyFace Gen2** — herramientas open source de creación de esferas
  para relojes Xiaomi (referencia para el formato de esfera).
- **SiFli SDK / RT-Thread / LVGL / FlashDB / SIBLES** — documentación y código de los
  componentes del SoC SF32LB551.
- **Comunidad de ingeniería inversa de relojes Mi / Mi Wear** — documentación abierta
  de protocolos y firmware.
- **Xiaomi / Mi Fitness** — el dispositivo y la app estudiados (sin afiliación; marcas de
  sus titulares; APK/firmware incluidos solo como referencia de estudio, ver `NOTICE.md`).

## Licencia

Código: MIT. Documentación: CC BY-SA 4.0. Ver [`LICENSE`](LICENSE).
