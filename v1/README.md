# Mixer de audio – v1

Proyecto 1 de EL-3217 Taller de Diseño Analógico: mezcla de tres fuentes de audio, con selección
por switches y volumen digital (pulsadores) visualizado en LEDs.

## Estructura

| Carpeta | Contenido |
|---|---|
| `1-diseno-final/` | Los cinco diseños definitivos |
| `2-documentacion/` | Enunciado del proyecto, hoja de datos y pinout del LM3875. Es material de terceros: queda en la copia local y no se publica |
| `3-desarrollo/` | Versiones anteriores, pruebas y respaldos |
| `4-paper/` | Artículo en formato IEEE (`Mixer_Audio_v1.tex` y `.pdf`), foto del primer montaje y datos de simulación |

## Diseños finales

Son los mismos archivos que se entregaron en `Fernandez_Vargas.zip`.

| Archivo | Programa | Integrados principales | Última modificación |
|---|---|---|---|
| `Sistema_Audio.pdsprj` | Proteus 8.13 | 4051, 74LS192, LM3875, LEDs (sistema integrado) | 2023-09-21 |
| `MUX_Ganancia.pdsprj` | Proteus 8.13 | 4051 y red de resistencias (ganancia/volumen) | 2023-08-19 |
| `MUX_LED.pdsprj` | Proteus 8.13 | 4051 y LEDs (indicador de nivel) | 2023-08-19 |
| `Deadlock.pdsprj` | Proteus 8.13 | 74LS192, 74LS257 y compuertas (lógica del contador) | 2023-09-09 |
| `Suma_de_canales.ms14` | Multisim 14 | LM3875 (suma de canales) | 2023-08-06 |

## Notas sobre `3-desarrollo/`

- `multisim/LM3875.ms14` es idéntico a `Suma_de_canales.ms14`.
- `multisim/MixerByMe.ms14 (Security copy)` solo existe como copia de seguridad; para abrirlo,
  hacer una copia con la extensión `.ms14`.
- `proteus/proteus_demultiplexer_led.pdsprj` es la versión previa de `MUX_LED.pdsprj`.
- `proteus/Deadlock.pdsprj` y `proteus/MUX_Ganancia.pdsprj` son versiones **anteriores** a las finales.
- `proteus/workspaces/` guarda la posición de ventanas de Proteus; no contiene diseño. Es una carpeta
  local: el `.gitignore` la excluye y no aparece en el repositorio publicado.
- `simus by yerbisan/` contiene la simulación de Yerbis Vargas, coautor del proyecto.

## Artículo

- `4-paper/compilar.sh` genera el PDF.
- `4-paper/figuras/` contiene la foto de la primera implementación en protoboard, recortada y sin metadatos.
  El montaje es estéreo, llegó a funcionar y usa dos LM384N porque no se consiguió el LM3875.
- `4-paper/datos/generar.py` repite las simulaciones (requiere ngspice). Lee las conexiones de
  `1-diseno-final/` con `extraer.py`, así que esa carpeta debe conservar su nombre.
