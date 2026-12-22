<div align="center">

# Mixer de audio

Mezclador de tres canales con volumen digital por pulsadores y barra de ocho LED,
sin microcontrolador. El repositorio reúne dos versiones del proyecto.

![KiCad](https://img.shields.io/badge/KiCad-PCB%20rev.%202.0-314CB0?logo=kicad&logoColor=white)
![ngspice](https://img.shields.io/badge/ngspice-simulaci%C3%B3n-e16737)
![Autodesk Fusion](https://img.shields.io/badge/Fusion-dise%C3%B1o%203D-0696D7?logo=autodesk&logoColor=white)
![Control](https://img.shields.io/badge/control-sin%20microcontrolador-1f6feb)
![Estado](https://img.shields.io/badge/estado-v1%20construida%20%C2%B7%20v2%20simulada-yellow)

<table>
  <tr>
    <th align="center" width="50%">Versión 1</th>
    <th align="center" width="50%">Versión 2 (actual)</th>
  </tr>
  <tr>
    <td align="center" width="50%">
      <img src="v1/4-paper/figuras/protoboard.jpg" alt="Montaje de la versión 1 en protoboard" width="420"><br>
      <sub>Módulos separados y montaje en protoboard</sub>
    </td>
    <td align="center" width="50%">
      <img src="3D/docs/vista_general.png" alt="Modelo 3D de la versión 2 con la consola sobre la base de parlantes" width="420"><br>
      <sub>PCB estéreo y carcasa con parlantes, diseñada en 3D</sub>
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <a href="#versión-1-prototipo-en-protoboard"><b>Ver versión 1</b></a> ·
      <a href="v1/4-paper/Mixer_Audio_v1.pdf">Paper</a> ·
      <a href="v1/README.md">Proteus y Multisim</a>
    </td>
    <td align="center" width="50%">
      <a href="#versión-2-mezclador-estéreo-en-pcb"><b>Ver versión 2</b></a> ·
      <a href="v2/paper/Mixer_Audio_v2.pdf">Paper</a> ·
      <a href="v2/PCB/README.md">PCB</a> ·
      <a href="3D/README.md">Diseño 3D</a>
    </td>
  </tr>
</table>

</div>

## Principio de funcionamiento

Las dos versiones siguen la misma idea:

1. Tres interruptores eligen qué fuentes se oyen, solas o en cualquier combinación.
2. Una etapa de suma las mezcla.
3. Dos pulsadores suben o bajan un contador de 0 a 7, con topes en los extremos.
4. El código del contador selecciona uno de ocho niveles de volumen en un
   multiplexor 4051 y fija cuántos LED se encienden.
5. Un amplificador de potencia mueve parlantes de 8 Ω.

Lo que cambia es cómo se resuelve cada etapa, cómo se unen entre sí y cómo está
construido el equipo.

## Diferencias entre versiones

| | Versión 1 | Versión 2 |
| --- | --- | --- |
| Salida | Mono en los archivos de diseño; estéreo en el protoboard | Estéreo |
| Mezcla | Red de resistencias; cada canal baja a 1/2, 1/3 o 1/4 | Sumador activo con NE5532; el nivel no depende de los demás canales |
| Rango de volumen | 13,8 dB en el módulo; 4,6 dB al unir los módulos ya corregidos | 41,4 dB en pasos de 6 dB |
| Volumen y barra de LED | En sentidos opuestos | En el mismo sentido |
| Contador | 74LS192, que recarga el valor límite en los topes | 74HC193, con el reloj bloqueado en los topes |
| Pulsadores | Sin antirrebote | RC y 74HC14 |
| Barra de LED | 4051, transistores BC547 y cadena de diodos | LM3914, con la misma corriente en todos los LED |
| Encendido | Nivel sin definir | Nivel 0, con 0,9 s de silencio |
| Amplificador | LM3875 en el diseño; LM384N en el protoboard | LM1875 |
| Potencia sin recorte, 8 Ω y ±12 V | 5 W, simulada con el LM3875 | 4,9 W por salida, simulada |
| Montaje del circuito | Protoboard | PCB de 100 × 100 mm, componentes through-hole |
| Mecánica | Sin carcasa | Consola y base de parlantes para impresión 3D, diseñadas en Autodesk Fusion |
| Simulación | Multisim, Proteus y ngspice | ngspice |
| Estado | Montada en protoboard; funcionó, sin mediciones registradas | Diseñada y simulada; falta armarla y probarla en físico |
| Documentación | [Paper](v1/4-paper/Mixer_Audio_v1.pdf) y [archivos de diseño](v1/README.md) | [Paper](v2/paper/Mixer_Audio_v2.pdf), [PCB](v2/PCB/README.md), [3D](3D/README.md) y [validación](v2/validacion/README.md) |

## Versión 1: prototipo en protoboard

Es el diseño original, hecho para el curso EL-3217 Taller de Diseño Analógico, y el
que describe su [paper](v1/4-paper/Mixer_Audio_v1.pdf). Cada función se diseñó como
un módulo en su propio archivo, y un quinto archivo reúne parte de ellos.

### Arquitectura

<p align="center">
  <img src="docs/images/v1_bloques.png" alt="Diagrama de bloques de la versión 1" width="520"><br>
  <sub>Camino de audio (arriba) y de control (abajo).</sub>
</p>

### Circuito

Las tres fuentes se suman con resistencias. Un 4051 conecta una de ocho resistencias
para fijar la atenuación y el LM3875 amplifica el resultado. Un segundo 4051 activa
la barra: una cadena de diodos enciende también los LED de los niveles inferiores.

<table>
  <tr>
    <td align="center" width="62%">
      <img src="docs/images/v1_audio.png" alt="Camino de audio de la versión 1 con la derivación a tierra en naranja" width="500"><br>
      <sub>Camino de audio; en naranja, la resistencia a tierra que falta en el archivo integrado</sub>
    </td>
    <td align="center" width="38%">
      <img src="docs/images/v1_barra_led.png" alt="Barra de LED de la versión 1 con transistores y diodos" width="290"><br>
      <sub>Barra de LED: tres de sus ocho etapas</sub>
    </td>
  </tr>
</table>

### Montaje

El mezclador se montó en septiembre de 2023, en estéreo, y llegó a funcionar. Usa dos
LM384N porque no se consiguió el LM3875.

<p align="center">
  <img src="docs/images/v1_protoboard.jpg" alt="Montaje en protoboard con sus partes numeradas" width="720"><br>
  <sub>1: entradas; 2: interruptores de selección; 3: resistencias de los atenuadores; 4: amplificadores LM384N; 5: pulsadores; 6: lógica del contador; 7: barra de LED.</sub>
</p>

### Archivos de simulación

| Archivo | Programa | Contenido |
| --- | --- | --- |
| [`Sistema_Audio.pdsprj`](v1/1-diseno-final/Sistema_Audio.pdsprj) | Proteus | Sistema integrado |
| [`MUX_Ganancia.pdsprj`](v1/1-diseno-final/MUX_Ganancia.pdsprj) | Proteus | Atenuador de ocho niveles |
| [`MUX_LED.pdsprj`](v1/1-diseno-final/MUX_LED.pdsprj) | Proteus | Barra de LED |
| [`Deadlock.pdsprj`](v1/1-diseno-final/Deadlock.pdsprj) | Proteus | Contador con topes |
| [`Suma_de_canales.ms14`](v1/1-diseno-final/Suma_de_canales.ms14) | Multisim | Selección, suma y amplificador |

En el archivo integrado el volumen no varía, porque la resistencia del atenuador
quedó en serie en lugar de ir a tierra. El paper explica esa corrección y las
demás que requiere la unión de los módulos. La versión 2 resuelve esos problemas con un
circuito nuevo.

### Paper

[`Mixer_Audio_v1.pdf`](v1/4-paper/Mixer_Audio_v1.pdf) documenta solo la versión 1:
modelo analítico de cada módulo, simulaciones, unión de los módulos y montaje en
protoboard.

## Versión 2: mezclador estéreo en PCB

Es un rediseño completo que corrige los problemas de la versión 1 y reúne todo el
circuito en una placa. Lo describe su propio [paper](v2/paper/Mixer_Audio_v2.pdf). Los
detalles de cada parte están en las carpetas [`PCB`](v2/PCB/README.md),
[`3D`](3D/README.md) y [`validacion`](v2/validacion/README.md).

### Arquitectura

<p align="center">
  <img src="docs/images/v2_bloques.png" alt="Diagrama de bloques de la versión 2" width="520"><br>
  <sub>El mismo código <i>k</i> fija el volumen de las dos salidas y los LED encendidos.</sub>
</p>

### Circuito y PCB

El NE5532 suma los canales y excita una escalera de resistencias con tomas cada 6 dB.
Un CD4051B por salida, alimentado con ±5 V, elige la toma, y un LM1875 mueve cada
parlante.

<p align="center">
  <img src="docs/images/v2_audio.png" alt="Camino de audio de la salida izquierda de la versión 2" width="820"><br>
  <sub>Camino de audio de la salida izquierda; el de la derecha es igual.</sub>
</p>

<table>
  <tr>
    <td align="center" width="50%">
      <img src="docs/images/v2_contador.png" alt="Antirrebote y contador con topes" width="390"><br>
      <sub>Antirrebote y contador con topes</sub>
    </td>
    <td align="center" width="50%">
      <img src="docs/images/v2_barra_led.png" alt="Barra de LED con el LM3914" width="390"><br>
      <sub>Barra de LED</sub>
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <img src="docs/images/v2_auxiliares.png" alt="Señales de tope y reinicio al encender" width="390"><br>
      <sub>Señales de tope y reinicio al encender</sub>
    </td>
    <td align="center" width="50%">
      <img src="docs/images/v2_alimentacion.png" alt="Alimentación de ±12 V, +5 V y −5 V" width="390"><br>
      <sub>Alimentación</sub>
    </td>
  </tr>
</table>

<p align="center">
  <img src="v2/PCB/docs/render_3d.png" alt="Vista 3D de la PCB rev. 2.0 con sus componentes y conectores" width="620"><br>
  <sub>PCB rev. 2.0 en KiCad. El modelo muestra todos los LED en rojo; son tres verdes, tres amarillos y dos rojos.</sub>
</p>

La placa actual es la **revisión 2.0**: dos capas, 116 componentes y sin errores en las
revisiones de KiCad (ERC y DRC). Los LM1875 necesitan un disipador aislado; antes de
conectarla, lea [Antes de encender](v2/PCB/README.md#antes-de-encender).

- [Documentación de la PCB](v2/PCB/README.md)
- [Esquemático en PDF](v2/PCB/docs/esquematico.pdf)
- [Gerbers para fabricar](v2/PCB/fabricacion/README.md)
- [Lista de compra](v2/PCB/BOM/BOM_LCSC.csv)

### Diseño 3D

La [carcasa](3D/README.md) tiene dos módulos: una consola con la PCB y los controles, y
una base con una cámara para cada parlante de 78 mm. La consola también funciona sola.
La carpeta incluye el archivo nativo de Fusion, el STEP, los STL y las instrucciones de
impresión y armado.

<table>
  <tr>
    <td align="center" width="50%">
      <img src="3D/docs/interior_consola.png" alt="Consola sin tapa con la PCB y el disipador" width="390"><br>
      <sub>Interior de la consola</sub>
    </td>
    <td align="center" width="50%">
      <img src="3D/docs/explosionado.png" alt="Despiece de la consola y la base de parlantes" width="330"><br>
      <sub>Despiece</sub>
    </td>
  </tr>
</table>

La carcasa no se ha impreso. La posición de los agujeros del parlante se midió sobre
una foto del anuncio, así que conviene confirmarla con la pieza real antes de imprimir
la base.

### Validación en ngspice

El circuito cumple en [ngspice](v2/validacion/README.md) las 602 comprobaciones; 198 de
ellas confirman que lo simulado coincide con el esquemático de KiCad. Con ±12 V y
parlantes de 8 Ω:

| Ensayo | Resultado |
| --- | --- |
| Potencia sin recorte | 4,9 W por salida |
| Banda (−3 dB) | 5,3 Hz a 107 kHz |
| Volumen | 8 niveles, de −18,0 a +23,4 dB |
| Relación señal/ruido a volumen máximo | 94,6 dB |
| Contador | 1920 pulsaciones con rebote, sin errores |

<p align="center">
  <img src="docs/images/volumen_v1_v2.png" alt="Ganancia en cada nivel de volumen de las versiones 1 y 2" width="520"><br>
  <sub>Volumen en cada nivel: la versión 2 recorre 41,4 dB; la versión 1, con los módulos unidos y corregidos, 4,6 dB. La ecuación (4) es la del paper.</sub>
</p>

Quedan por comprobar en físico la distorsión, que los modelos no representan, el clic
al cambiar de nivel, el golpe de encendido y la temperatura de los LM1875.

### Paper

[`Mixer_Audio_v2.pdf`](v2/paper/Mixer_Audio_v2.pdf) documenta solo la versión 2:
circuito, PCB, carcasa, método de validación, resultados en ngspice, cálculo térmico y
comparación con la versión 1.

## Estructura del repositorio

| Ruta | Versión | Contenido |
| --- | --- | --- |
| [`v1/1-diseno-final/`](v1/README.md#diseños-finales) | 1 | Diseños definitivos de Proteus y Multisim |
| [`v1/3-desarrollo/`](v1/README.md#notas-sobre-3-desarrollo) | 1 | Versiones anteriores, pruebas y respaldos |
| [`v1/4-paper/`](v1/4-paper/Mixer_Audio_v1.pdf) | 1 | Paper, con su fuente en LaTeX y los datos de simulación |
| [`v2/PCB/`](v2/PCB/README.md) | 2 | Proyecto de KiCad, lista de materiales y archivos de fabricación |
| [`v2/validacion/`](v2/validacion/README.md) | 2 | Simulaciones en ngspice |
| [`v2/paper/`](v2/paper/Mixer_Audio_v2.pdf) | 2 | Paper, con su fuente en LaTeX y los datos de las figuras |
| [`3D/`](3D/README.md) | 2 | Diseño mecánico y piezas para imprimir |
| `docs/images/` | 1 y 2 | Imágenes de este README |

## Autores

- Maickol A. Fernández Obando — Escuela de Ingeniería Electrónica, Tecnológico de Costa Rica.
- Yerbis Vargas Morales — Escuela de Ingeniería Electrónica, Tecnológico de Costa Rica.

## Licencia

Este trabajo se distribuye bajo los términos indicados en [LICENSE](LICENSE).
