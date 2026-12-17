# Créditos y agradecimientos / Credits & Acknowledgements

## Autor / Author

**Reyccoon** — investigación, ingeniería inversa, documentación y herramientas.

## Trabajos previos y comunidad (gracias / thanks)

Este proyecto no parte de cero: se apoya en el trabajo abierto de otras personas y
proyectos. Todo el mérito de esas bases es suyo.

### Protocolo y herramientas de la comunidad

- **Gadgetbridge** — implementación abierta del protocolo MiWear / SPPv2, autenticación
  `miwear-auth`, framing de paquetes, CRC-16/ARC y manejo BLE de relojes/pulseras
  Xiaomi. `tools/watch_lib.py` está basado en ese protocolo (port del checksum
  `XiaomiSppPacketV2.calculatePayloadChecksum`). Gracias a sus desarrolladores y
  contribuidores.
- **Comunidad de ingeniería inversa de relojes Mi / Mi Wear** — documentación abierta de
  protocolos, comandos protobuf, formatos de firmware y análisis de la app Mi Fitness.
  Gracias a todas las personas que comparten hallazgos.

### Investigación específica de este reloj

- **Byteria** — investigación comunitaria previa sobre el Redmi Watch 5 Active
  (`lchz.watch.n65agl`); referencia importante para entender el dispositivo.

### Herramientas de esferas

- **Mi-Create** — herramienta open source de creación de esferas; su soporte para este
  modelo y su código fueron referencia para el formato y protocolo de esferas.
- **EasyFace Gen2** — diseñador de esferas para relojes Xiaomi; referencia para el
  formato de esfera y el flujo de instalación.

### Plataforma y componentes abiertos

- **SiFli Technologies** — SoC SF32LB551, SDK (`sifli-sdk`), middleware DFU, drivers de
  flash y documentación de memoria/efuse usados como referencia.
- **RT-Thread**, **LVGL**, **FlashDB / FAL**, **SIBLES** — componentes open source que
  corre el dispositivo y cuya documentación/código se usó para análisis.
- **Unicorn Engine** y **Capstone** — emulación y desensamblado usados en la
  investigación.
- **bleak**, **pycryptodome**, **androguard** — librerías Python usadas por las
  herramientas.

### Dispositivo y aplicación estudiados

- **Xiaomi / Mi Fitness** — el reloj y la app analizados. Sin afiliación, patrocinio ni
  respaldo. "Xiaomi", "Redmi", "Mi Fitness" y similares son marcas de sus titulares y se
  usan solo para identificación. El APK y el firmware incluidos en el repo son propiedad
  de Xiaomi y se incluyen únicamente como referencia de estudio (ver `NOTICE.md`).

## Nota

Los créditos se dan con gratitud. Si algún proyecto o persona considera que su
atribución es incorrecta, incompleta o prefiere no aparecer, basta con abrir un *issue*
y se corrige/retira de inmediato. Cualquier error u omisión es involuntario.
