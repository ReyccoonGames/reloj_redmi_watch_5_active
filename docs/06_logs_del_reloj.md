# 06 — Logs internos del reloj por BLE

Se descubrió que el reloj expone un volcado de su log interno (texto con tags tipo
`[CONNECT_TAG]`, `[OTA_TAG]`, `[SYSTEM_OP]`, `[SLEEP_TAG]`, `[CHARGE_TAG]`,
`[DISCONN_TAG]`, `[Power]open_power=...`) a través del comando de sincronización de logs
que usa Mi Fitness (`GetDeviceLog.syncLogFromBleDevice`, `Lnir{1:1}`).

## Petición

```
Command{1:2, 2:80, 4:{50:{1:1}}}
bytes: 08 02 10 50 22 05 92 03 02 08 01
```

- `sir` = campo 4 del Command; `sir.a = 50` vía `Lsir.l0(Lnir)`; `Lnir{1:1}` (campo 1 varint).
- Se envía cifrado por el canal protobuf (1), como cualquier comando.

## Respuesta

- El reloj responde por el canal 2 (payload DATA `[02][02]...` o `[02][01]...`) en paquetes
  de ~4098 B.
- Cada paquete con `payload[1]==2` viene **cifrado AES-CTR de forma independiente**:
  descifrar `payload[2:]` con la clave de sesión y concatenar con los demás.
- El resultado es el contenido del log ring del reloj (texto `\r\n[MM-DD-HH:MM:SS]-[TAG]...`).
- El log ring es pequeño (~4 KB) y **se pierde en cada reinicio**; tras un reboot solo
  contiene mensajes de arranque (`[Power]open_power=1,170,V2.2.111,0x1200,0x0,4,1`).
- Algunas lecturas devuelven registros binarios mezclados (log de fitness comprimido);
  conviene filtrar por texto imprimible o por tags.

## Herramientas

- `tools/baja_logs_reloj2.py` — pide los logs, descifra cada paquete y guarda el texto.
- `tools/probe_logs_reloj.py` — pide y muestra los paquetes crudos.
- `tools/diag_door.py`, `tools/diag_ota*.py` — combinan subidas con lectura de logs para
  diagnosticar qué registró el reloj.

## Ejemplos de mensajes observados

```
[OTA_TAG]not_match_head
[OTA_TAG]other mass: 0
[OTA_TAG]other mass: 3
[OTA_TAG]other mass: 6
[DISCONN_TAG]ble_dis=22
[DISCONN_TAG]ble_dis=34
[Power]open_power=1,170,V2.2.111,0x1200,0x0,4,1
```
