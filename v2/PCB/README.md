# PCB del mezclador de audio · revisión 2.0

Proyecto KiCad 10 de la [versión 2 del mezclador](../README.md): tres entradas estéreo, volumen
digital de 8 niveles sin microcontrolador y dos salidas para parlantes de 8 Ω. La placa mide
**100 × 100 mm**, tiene 2 capas y es **toda through-hole**.

<table>
  <tr>
    <td align="center" width="50%">
      <img src="docs/render_3d_top.png" alt="Cara superior de la PCB rev 2.0" width="420"><br>
      <sub>Cara superior: logo del TEC y autores</sub>
    </td>
    <td align="center" width="50%">
      <img src="docs/render_3d_bottom.png" alt="Cara inferior de la PCB rev 2.0" width="420"><br>
      <sub>Cara inferior: ecuaciones del circuito</sub>
    </td>
  </tr>
</table>

| Archivo | Uso |
| --- | --- |
| [Proyecto KiCad](mixer_audio.kicad_pro) | Esquemático y placa. |
| [Esquemático PDF](docs/esquematico.pdf) | Conexiones y notas de diseño. |
| [Gerbers para fabricar](fabricacion/mixer_audio_gerbers.zip) | Paquete listo para JLCPCB. |
| [BOM de la placa](BOM/BOM.csv) | Valores, referencias y huellas. |
| [BOM de compra LCSC](BOM/BOM_LCSC.csv) | Códigos LCSC, existencias y precios para una placa. |
| [Validación en ngspice](../validacion/README.md) | Audio, potencia, control, encendido y alimentación. |

## Antes de encender

1. **Monte U4 y U5 en un disipador** de 6,4 °C/W o menos si lo comparten (3,7 °C/W a ±15 V).
2. **Aísle las pestañas.** Las de U4 y U5 están a −12 V: use mica con pasta térmica y arandela
   aislante. Si usa silicona, elija un aislador de 1,6 °C/W o menos.
3. Use una fuente simétrica de ±12 V y **1,5 A por rama**. A potencia máxima la placa toma 0,9 A.
   Admite hasta ±15 V.
4. Conecte parlantes de 8 Ω. No use parlantes de 4 Ω.

## Audio

- **Selección.** SW1–SW3 conectan cada entrada o la llevan a tierra. Un canal apagado, o un jack
  vacío, no deja entradas al aire.
- **Mezcla.** U1 (NE5532) suma los canales con ganancia −1. El nivel de cada uno no depende de
  cuántos estén encendidos.
- **Volumen.** R9–R17 (L) y R18–R26 (R) forman escaleras con tomas cada 6 dB. U2 y U3 (CD4051)
  eligen la toma y trabajan con ±5 V, así que dejan pasar el audio centrado en cero.
- **Potencia.** U4 y U5 (LM1875) tienen ganancia 31. C5 y C6 separan su corriente de entrada de
  los CD4051 para que cambiar de nivel no mueva la continua de la salida.

## Control

- **Pulsadores.** RC de 100 kΩ y 100 nF más U6 (74HC14) eliminan el rebote. La cuenta avanza al
  soltar el pulsador.
- **Topes.** U7 (74HC10) bloquea el reloj de U8 (74HC193) en 7 al subir y en 0 al bajar.
- **Encendido.** R39 y C25 mantienen el reinicio unos 0,9 s: el volumen arranca en el nivel 0 y los
  CD4051 quedan abiertos mientras tanto.
- **Barra.** R41–R45 convierten la cuenta en tensión y U9 (LM3914) enciende de 1 a 8 LED:
  tres verdes, tres amarillos y dos rojos (en el render 3D todos salen rojos).

## Conectores

| Conector | Pines |
| --- | --- |
| J1–J3 | Entradas estéreo de 3,5 mm. |
| J4 | 1 = +12 V, 2 = GND, 3 = −12 V. D1 y D2 protegen contra la polaridad invertida. |
| J5 / J6 | Parlantes L / R: 1 = salida (+), 2 = GND (−). |

## Fabricación (JLCPCB)

Suba [`fabricacion/mixer_audio_gerbers.zip`](fabricacion/mixer_audio_gerbers.zip) con 2 capas,
FR-4, 1,6 mm y cobre de 1 oz. El DRC con las reglas de JLCPCB
([`mixer_audio.kicad_dru`](mixer_audio.kicad_dru)) y el ERC no dan errores ni avisos, no quedan
conexiones pendientes y la placa coincide con el esquemático.

| Parámetro | Diseño | Mínimo JLCPCB |
| --- | --- | --- |
| Tamaño y espesor | 100 × 100 mm, 1,6 mm | 3 × 3 mm |
| Pistas | 0,35 mm señal, 0,5 mm +5 V y −5 V, 1,2 mm troncales de ±12 V y parlantes | 0,10 mm |
| Separación | 0,25 mm señal, 0,3 mm potencia, 0,4 mm planos de GND | 0,10 mm |
| Cobre al borde | 0,5 mm | 0,2 mm |
| Vías (taladro / diámetro) | 0,3 / 0,65 mm la menor | 0,15 / 0,25 mm |
| Anillo de los pads | 0,25 mm | 0,18 mm; recomendado 0,25 mm |
| Taladro de componentes | 0,8 mm el menor | 0,15 mm |
| Ranuras metalizadas (J1–J3) | 1,0 × 2,0 mm | 0,5 mm de ancho; largo ≥ 2 veces el ancho |
| Separación entre agujeros | 0,7 mm | 0,45 mm |
| Serigrafía | texto ≥ 1,0 mm, líneas ≥ 0,15 mm | 1,0 / 0,15 mm |

Mínimos según la [página de capacidades de JLCPCB](https://jlcpcb.com/capabilities/pcb-capabilities),
consultada el 22 de diciembre de 2026. Algunos trazos finos del logo quedan algo por debajo de
0,15 mm y pueden salir más tenues; no afectan al circuito.

## Lista de compra

La [lista de compra](BOM/BOM_LCSC.csv) tiene 42 líneas y 116 componentes, todos con existencias
en LCSC (consulta del 22 de diciembre de 2026). Una placa cuesta **18,66 USD**; con los pedidos
mínimos de cada código, la compra queda en 42,45 USD sin envío. Para actualizar precios y
existencias, ejecute `python3 BOM/bom_lcsc.py --live` desde esta carpeta.

El 74HC193 es el código con menos existencias (253). Los LM1875 de TI son lo más caro (4,77 USD
el par); la nota de su fila indica una alternativa. No se incluyen la fuente, los parlantes, el
disipador ni los aisladores.

## Pendiente de comprobar en físico

- Las patas del LM1875: el plano de TI indica 4,0 mm entre filas y la huella usa 3,7 mm. La
  diferencia cabe en la holgura del taladro, pero conviene probar una pieza antes de soldar.
- La temperatura de U4 y U5 con el disipador elegido.
- Distorsión, ruido, clic al cambiar de nivel y golpe de encendido.
- El ajuste de los jacks y los interruptores en sus huellas, que son propias.
