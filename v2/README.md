# Mixer de audio – v2

Mezclador estéreo de tres canales con volumen digital por pulsadores, barra de ocho LED y salida
para dos parlantes de 8 Ω. No usa microcontrolador y todos los componentes son through-hole.

![Placa del mezclador v2](PCB/docs/render_3d.png)

| Carpeta | Contenido |
| --- | --- |
| [`validacion/`](validacion/README.md) | Simulación en ngspice: 602 de 602 comprobaciones cumplen |
| [`PCB/`](PCB/README.md) | Proyecto KiCad, gerbers, esquemático en PDF y lista de compra de LCSC |
| [`paper/`](paper/Mixer_Audio_v2.pdf) | Artículo en formato IEEE. `compilar.sh` genera el PDF y `datos/generar.py`, los datos de las figuras |
| [`../3D/`](../3D/README.md) | Carcasa para imprimir, con la consola y la base de parlantes |

## Cambios respecto a la v1

| | v1 (archivos de diseño) | v2 |
| --- | --- | --- |
| Salida | un canal | estéreo |
| Mezcla | pasiva; cada canal baja a 1/2, 1/3 o 1/4 | activa; el nivel no depende de los demás |
| Rango de volumen | 13,8 dB en el módulo; 4,6 dB al unir los módulos | 41,4 dB en pasos de 6 dB |
| Volumen y barra de LED | en sentidos opuestos | en el mismo sentido |
| 4051 del audio | sin alimentación negativa | ±5 V |
| Pulsadores | sin antirrebote | RC y 74HC14 |
| Encendido | nivel sin definir | nivel 0, con 0,9 s de silencio |
| Amplificador | LM3875 | LM1875, disponible en LCSC |
| Potencia sin recorte, 8 Ω y ±12 V | 5 W | 4,9 W por salida |
| Estado | módulos separados y protoboard | una sola placa lista para fabricar |

Las limitaciones de la v1 salen de su [artículo](../v1/4-paper/Mixer_Audio_v1.pdf).

**La v2 aún no se ha armado.** Sus cifras son de simulación. Los LM1875 necesitan disipador
aislado; vea [Antes de encender](PCB/README.md#antes-de-encender).

Autores: Maickol A. Fernández Obando y Yerbis Vargas Morales. Escuela de Ingeniería Electrónica,
Tecnológico de Costa Rica.
