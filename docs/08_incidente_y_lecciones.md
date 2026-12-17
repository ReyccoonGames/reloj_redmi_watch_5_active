# 08 — Incidente del reloj bloqueado y lecciones

## Qué pasó

1. Durante la investigación se descubrió que `dataUpload tipo 32` con la cabecera real
   del paquete OTA (`AD EF CD AF`) + `prepareOta` hacía que el reloj cortara el BLE y se
   **reiniciara**, volviendo a arrancar en 2.2.111 a los ~35–40 s. El log tras cada
   reinicio mostraba `[Power]open_power=1,170,V2.2.111,0x1200,0x0,4,1`.
2. Como cada reinicio parecía "recuperarse", se repitió la prueba varias veces (4096 B,
   cabecera con versión cambiada, 64 B, subida parcial) y se dejó un script en segundo
   plano (`diag_ota9.py`, tamaños 256/512 B) que podía reconectar y subir más prefijos.
3. En algún momento el reloj **dejó de encender**: pantalla 100% negra, no se anuncia por
   BLE (su MAC no aparece en escaneos), no vibra ni reacciona al cargador tras varios
   minutos. Quedó bloqueado.

## Por qué (hipótesis)

- El módulo OTA/bigfile del reloj estaba escribiendo los prefijos en su zona de staging
  (o marcando estado de actualización pendiente). Cada reinicio era el intento del sistema
  de procesar un staging inválido y caer de vuelta a la app; al acumular escrituras /
  reinicios, el bootloader pudo quedarse con un estado o staging inconsistente, o la
  batería se agotó en el bucle. No hay evidencia de daño físico.
- La regla autoimpuesta era "**nada de flashear sin backup verificado y diseño de prueba
  seguro**". Se violó al insistir con escrituras OTA reales sin haber caracterizado antes
  qué valida y dónde escribe el módulo. El aviso estaba en los propios logs
  (`OTA done. wait reboot`, `Recode_ota_erase/write`, `file_header`, `not_match_version`)
  y no se detuvo a tiempo.

## Lecciones

1. **Un reinicio no es una recuperación.** Si un módulo de firmware reinicia el
   dispositivo tras recibir datos, asumir que "vuelve a arrancar" no significa que no esté
   escribiendo/alterando estado persistente.
2. **Nunca subir datos con cabecera válida de OTA** (ni prefijos) sin entender antes la
   validación y destino de escritura. Un fallo puede dejar el dispositivo sin boot.
3. **No dejar scripts automáticos en segundo plano** que puedan reconectar y repetir
   operaciones de riesgo sin supervisión.
4. **Tener siempre plan de recuperación antes de la prueba**: en este reloj no había forma
   software de forzar recuperación (sin pantalla no hay QR de emparejamiento; el
   bootloader DFU no se anunciaba).
5. **Documentar el incidente** para que otros no repitan el error.

## Recuperación intentada

- Cargador (más de un minuto; se recomendó dejarlo 30–60 min).
- Pulsación larga del botón lateral, doble pulsación, etc.
- Escaneo BLE continuo: el reloj no aparece.
- Cuando revive (si revive): **solo** dejarlo que Mi Fitness le reenvíe el 2.2.111
  oficial firmado; no usar los scripts de este repo para escribir OTA.

## Si te pasó lo mismo

- Deja el reloj en el cargador original varias horas; prueba pulsación larga de 20–30 s.
- Si no reacciona, servicio técnico / garantía (reflasheo con herramientas oficiales).
