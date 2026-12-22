# Validación SPICE · mezclador v2 (revisión 2.0)

Ensayos en ngspice 47 del circuito completo del
[esquemático de la revisión 2.0](../PCB/mixer_audio.kicad_sch): mezcla, volumen, potencia,
control, barra de LED, encendido y alimentación.

**Resultado.** Cumplen **602 de 602** comprobaciones. De ellas, 198 confirman que el circuito
simulado y el esquemático de KiCad tienen las mismas piezas, valores y conexiones. Todo es
simulación; falta comprobarlo con la placa armada.

## Resultados con ±12 V y parlantes de 8 Ω

| Ensayo | Resultado |
| --- | --- |
| Mezcla, 7 combinaciones, 150 mV de pico por entrada | 2,207 a 2,215 V por canal (teoría: 2,217 V) |
| Canal apagado | −94 dB |
| Ganancia a volumen máximo | 23,4 dB |
| Banda (−3 dB) | 5,3 Hz a 107 kHz |
| Variación entre 20 Hz y 20 kHz | −0,25 dB y −0,12 dB en los extremos |
| Volumen | 8 niveles, de −18,0 a +23,4 dB |
| Paso entre niveles | 5,78 a 6,12 dB; 5,71 a 6,19 dB con tolerancias |
| Diferencia entre L y R | ≤ 0,20 dB con tolerancias |
| Potencia sin recorte | 4,9 W por salida, con 0,6 V de pico en una entrada |
| Relación señal/ruido a potencia máxima | 94,6 a 96,6 dB según el nivel |
| Corriente de cada LED | 5,63 a 5,74 mA en 328 casos |
| Contador | 1920 pulsaciones con rebote de hasta 5 ms, sin errores |
| VOL + y VOL − a la vez | la cuenta cambia 2 pasos como máximo (96 casos) |
| Encendido | arranca en el nivel 0 y en silencio durante 0,88 s |
| Golpe de encendido en el parlante | 20 mV típico, 22 mV máximo |
| Consumo en reposo | 172 mA en +12 V y 121 mA en −12 V |
| Polaridad invertida | menos de 0,01 mA |

Con ±15 V la potencia sin recorte sube a 7,9 W por salida.

## Calor en los LM1875

| Alimentación | Disipación por integrado | Disipador común para U4 y U5 |
| --- | ---: | ---: |
| ±12 V | 4,6 W; 5,8 W con el reposo máximo de la hoja de datos | **≤ 6,4 °C/W** |
| ±15 V | 6,9 W; 8,3 W con el reposo máximo | **≤ 3,7 °C/W** |

Se calculó con 50 °C de ambiente, 150 °C en la unión, 3 °C/W de unión a cápsula y 1,6 °C/W
del aislador, que es el valor de la hoja de datos para mica con pasta térmica. El disipador es obligatorio. Con 4 Ω cada integrado disipa 8 W a ±12 V, por lo que
la placa se especifica solo para 8 Ω.

## Tierra de la placa

[`tierra.py`](tierra.py) resuelve el cobre GND de la placa como una malla de resistencias.

| 1 A por | Retorno hasta C31 | Error en L | Error en R |
| --- | ---: | ---: | ---: |
| Parlante L | 2,5 mΩ | −3,5 mV | −1,6 mV |
| Parlante R | 0,7 mΩ | −0,8 mV | 0,5 mV |

A potencia máxima, la diafonía que causa la tierra queda en torno a −74 dB de L a R y a −80 dB
de R a L.

## Alcance de los modelos

- Los modelos de [`modelos.lib`](modelos.lib) son funcionales y se ajustaron con las hojas de datos.
  Reproducen ganancia, banda, límites de salida, consumo y umbrales. **No reproducen la distorsión**
  del LM1875, sus protecciones ni la temperatura.
- El cambio de nivel no produce clic en la simulación, pero el modelo del CD4051 no incluye la
  inyección de carga: hay que escucharlo en la placa.
- El golpe de encendido se mide desde ±8 V, la alimentación mínima del LM1875. Por debajo, su
  modelo no es válido y ese tramo queda sin comprobar.
- El cableado, el ruido captado y la fuente real no están modelados.

## Reproducir

```sh
python3 validar.py             # todos los ensayos; termina con error si algo no cumple
python3 validar.py volumen     # solo los indicados
python3 tierra.py              # caída en la tierra (numpy, scipy y Pillow)
```

Requiere ngspice y KiCad 10. Ensayos: `mezcla`, `frecuencia`, `volumen`, `potencia`, `margenes`,
`ruido`, `leds`, `contador`, `encendido`, `alimentacion`, `sistema` y `kicad`. Pueden correrse
varios grupos en paralelo.

| Archivo | Contenido |
| --- | --- |
| [`audio.inc`](audio.inc) | Selección, mezcla, volumen y potencia |
| [`control.inc`](control.inc) | Pulsadores, contador y barra de LED |
| [`alimentacion.inc`](alimentacion.inc) | Entrada de ±12 V, +5 V y −5 V |
| [`resultados/`](resultados) | Datos en CSV y [`resumen.json`](resultados/resumen.json) |
