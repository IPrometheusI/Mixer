# Carcasa del mezclador v2

Carcasa imprimible para la [PCB v2](../v2/PCB/README.md) y dos parlantes Shutao de 78 mm, 8 Ω y 10 W
([eBay 227663629694](https://www.ebay.com/itm/227663629694)). Son dos módulos: la **consola**, con la
PCB y los controles, y la **base de parlantes**, donde se atornilla. La consola también sirve sola.

![Vista general](docs/vista_general.png)

| Archivo | Uso |
| --- | --- |
| [`mixer_v2_case.f3d`](mixer_v2_case.f3d) | Modelo paramétrico de Fusion. Las cotas están en *Modificar → Cambiar parámetros*. |
| [`mixer_v2_case.step`](mixer_v2_case.step) | Ensamble completo para otros programas de CAD. |
| [`stl/`](stl) | Piezas ya orientadas para imprimir. |

Medidas del conjunto: 176 × 143,5 × 143 mm (ancho × fondo × alto).

## Antes de imprimir

La carcasa no se ha impreso ni armado. Revise primero estas cotas con las piezas en la mano:

| Cota | Valor usado | Origen | Parámetro |
| --- | --- | --- | --- |
| Agujeros del parlante | 60 × 60 mm | **Medido sobre la foto del anuncio**; el vendedor no lo indica | `par_aguj` |
| Corte para la canasta | Ø 72 mm | **Estimado con la foto** (canasta de unos 70 mm) | `par_corte` |
| Marco, fondo e imán | 77 × 77, 40 y Ø 48 mm | Plano del anuncio | `par_marco` |
| Alto de los pulsadores | 5 mm | Nombre de la pieza en LCSC (6 × 6 × 5) | `h_puls` |
| Disipador | 45 × 30 × 37,5 mm | Fischer SK 481 37,5 | `dis_ancho`, `dis_prof`, `dis_alto` |

Imprima primero una rejilla (la pieza chica): si calza con los agujeros del parlante, imprima la caja.

## Controles

| Lugar | Función |
| --- | --- |
| Arriba | Barra de ocho LED y botones de volumen − y + |
| Frente | Canales 1, 2 y 3: `I` encendido, `O` apagado |
| Izquierda | Entradas 1, 2 y 3 de 3,5 mm |
| Atrás | Cable de ±12 V y disipador |

![Vista trasera](docs/vista_trasera.png)

## Impresión

Todas las piezas caben en una cama de 220 × 220 mm (Creality K1C) y están pensadas para ir sin soportes.

| Pieza | Cantidad | Tamaño en la cama | Cara apoyada |
| --- | --- | --- | --- |
| `consola_bandeja` | 1 | 119 × 136 × 46 mm | Piso |
| `consola_tapa` | 1 | 119 × 139 × 15 mm | Cara superior |
| `selector_canal` | 3 | 6 × 9 × 8 mm | Lado de la horquilla |
| `boton_vol_menos`, `boton_vol_mas` | 1 de cada uno | 10 × 11 × 11 mm | Tecla |
| `base_caja` | 1 | 94 × 176 × 136 mm | Frente |
| `base_panel_trasero` | 1 | 86 × 168 × 4 mm | Cara interior |
| `base_rejilla` | 2 | 84 × 84 × 8 mm | Frente |

- **Bandeja y tapa: ASA o ABS.** Con 5 °C/W, el disipador queda unos 46 °C sobre el ambiente a potencia
  máxima continua (9,3 W entre los dos LM1875): cerca de 70 °C en un cuarto a 25 °C. El PLA se
  deforma antes; el PETG queda con poco margen.
- **El resto:** PLA o PETG.
- Boquilla de 0,4 mm, capa de 0,2 mm, 4 perímetros y 15–20 % de relleno.
- Los rótulos tienen 0,6 mm de profundidad y se pueden rellenar con pintura.

## Tornillería

| Uso | Tornillo | Inserto ruthex RX-M3x5.7 |
| --- | --- | --- |
| PCB a la bandeja | 4 × M3×6 Allen, ISO 4762 | 4 |
| Consola a la base | 4 × M3×8 Allen, ISO 4762 | 4 |
| Tapa | 2 × M3×10 botón, ISO 7380 | 2 |
| Rejillas y parlantes | 8 × M3×12 Allen, ISO 4762 | 8 |
| Panel trasero | 5 × M3×10 botón, ISO 7380 | 5 |

Son 23 tornillos y 23 insertos. Están en el modelo, en los grupos `Fijaciones - …`, y siguen a los
agujeros si estos se mueven. El panel trasero necesita cabeza de botón: su alojamiento tiene 2 mm de
profundidad y una cabeza cilíndrica, de 3 mm, sobresaldría.

Los insertos térmicos van en agujeros de Ø 4 mm y miden 5,7 mm de largo como máximo. Faltan además:
el disipador, dos juegos de aislador y arandela para TO-220 con sus tornillos M3, un prensaestopas PG7,
cable para los parlantes y cuatro patas adhesivas de Ø 12 mm.

## Armado

![Vista explosionada](docs/explosionado.png)

1. Coloque los 23 insertos con el cautín.
2. Atornille la **bandeja vacía** a la base. Los cuatro tornillos quedan debajo de la PCB.
3. Pase los cables de los parlantes por la ranura del piso. El del parlante izquierdo cruza por la
   muesca del divisor. Selle ambos pasos con silicona.
4. Suelde los cables a los parlantes, póngalos por el frente y sujételos con las rejillas. Cierre el
   panel trasero.
5. **LED:** no los suelde al ras. El domo va a **16 mm** de la cara superior de la PCB; use la tapa como
   plantilla.
6. **Disipador:** perfore dos agujeros a 18 mm entre centros, a 21,9 y 39,9 mm del borde izquierdo visto
   desde la PCB y a unos 30 mm de la base. Marque la altura con los LM1875 ya soldados.
   **Aísle las pestañas: están a −12 V.**
7. Ponga los tres selectores en las palancas de SW1–SW3 y baje la PCB, con su disipador, en vertical.
   Atorníllela y conecte J4, J5 y J6.
8. Meta los botones en la tapa desde adentro y sujételos por fuera con cinta. Enganche el frente de la
   tapa inclinada unos 15°, bájela y ponga los dos tornillos traseros.

![Interior de la consola](docs/interior_consola.png)

## Qué se comprobó en el modelo

- Las piezas impresas no chocan entre sí ni con la PCB, los jacks o el disipador. El único contacto es
  intencional: la rejilla aprieta 0,2 mm el marco del parlante.
- Los 23 tornillos entran en sus insertos sin chocar con el plástico, la PCB ni los componentes.
- La PCB baja en vertical, los selectores hacen su carrera y la tapa cierra sin trabarse.
- Los condensadores caben con su altura real de la lista de compra, mayor que la del modelo de KiCad.
  El margen menor con la tapa es de 1,4 mm, en C30.
- Las ocho mallas STL son cerradas.

Los jacks, el disipador, los LED y los parlantes del modelo son referencias simplificadas (`REF`).

Resistencia térmica del disipador: [RS 0203599](https://uk.rs-online.com/web/p/heatsinks/0203599),
consultado el 22 de diciembre de 2026. Confirme en la hoja de datos que su cara de montaje sea plana.
