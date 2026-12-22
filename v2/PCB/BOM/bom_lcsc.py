#!/usr/bin/env python3
"""Genera el BOM para la herramienta de BOM de LCSC (https://www.lcsc.com/bom).

Referencias y cantidades salen del esquemático (kicad-cli). Con --live se consultan
existencias y precios de LCSC. El modo predeterminado usa la copia local del catálogo
JLCPCB/LCSC del MCP de KiCad, configurada con JLCPCB_DB, y deja en blanco los datos
de los códigos que no estén en esa copia.

Solo incluye los componentes que se montan en la placa, con la cantidad de una placa
(columna Quantity). La columna "LCSC Min. Order" indica el pedido mínimo de LCSC;
la herramienta de BOM de LCSC lo ajusta sola al subir el archivo. Las piezas que van
fuera de la placa (fuente, parlantes, disipador y aisladores) no forman parte de este BOM.

Uso, desde PCB:  python3 BOM/bom_lcsc.py --live
"""
import argparse
import csv
from datetime import date
import io
import json
import os
import re
import sqlite3
import subprocess
import tempfile
import time
from urllib.error import URLError
from urllib.request import Request, urlopen
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
PCB = os.path.dirname(HERE)
SCH = os.path.join(PCB, "mixer_audio.kicad_sch")
CSV = os.path.join(HERE, "BOM_LCSC.csv")
DB = os.environ.get("JLCPCB_DB", os.path.expanduser("~/Library/Application Support/kicad-mcp/jlcpcb_parts.db"))
KICAD_CLI = os.environ.get("KICAD_CLI", "/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli")

# Valor en el esquemático -> (código LCSC, nota). Revisión 2.0: todo through-hole.
PARTES = {
    "10k": ("C172967", "YAGEO MFR-25 1 %, 1/4 W; mezcla, DAC y NZ"),
    "2.4k": ("C172998", "YAGEO MFR-25 1 %, 1/4 W; atenuador"),
    "1.2k": ("C138211", "YAGEO MFR-25 1 %, 1/4 W; atenuador"),
    "634": ("C1364292", "YAGEO MFR-25 1 %, 1/4 W; atenuador (el valor de 620 Ω al 1 % está agotado)"),
    "300": ("C3529532", "YAGEO MFR-25 1 %, 1/4 W; atenuador"),
    "150": ("C172973", "YAGEO MFR-25 1 %, 1/4 W; atenuador"),
    "75": ("C513654", "YAGEO MFR-25 1 %, 1/4 W; atenuador"),
    "39": ("C173012", "YAGEO MFR-25 1 %, 1/4 W; atenuador"),
    "20": ("C138209", "YAGEO MFR-25 1 %, 1/4 W; atenuador"),
    "30k": ("C173003", "YAGEO MFR-25 1 %, 1/4 W; realimentación y polarización de los LM1875"),
    "1k": ("C172978", "YAGEO MFR-25 1 %, 1/4 W"),
    "1": ("C173053", "YAGEO MFR-25 1 %, 1/4 W; red Zobel de la salida"),
    "100k": ("C1370651", "YAGEO MFR-25 1 %, 1/4 W; pulsadores y reinicio"),
    "20k": ("C172983", "YAGEO MFR-25 1 %, 1/4 W; DAC de la barra"),
    "40.2k": ("C1371549", "YAGEO MFR-25 1 %, 1/4 W; DAC de la barra"),
    "26.7k": ("C1367276", "YAGEO MFR-25 1 %, 1/4 W; DAC de la barra"),
    "2.2k": ("C172997", "YAGEO MFR-25 1 %, 1/4 W; corriente de los LED"),
    "100p": ("C342396", "TDK, disco cerámico SL 1 kV, patas a 5 mm"),
    "100n": ("C1620173", "Vishay K104K15X7RF53L2, X7R 50 V, patas a 2,5 mm"),
    "220n": ("C478435", "KYET, película 100 V, patas a 5 mm; red Zobel"),
    "10u 25V": ("C88807", "Rubycon 25TWL, D5 x 11 mm, patas a 2 mm"),
    "47u 25V": ("C88724", "Rubycon 25YXF, D5 x 11 mm, patas a 2 mm"),
    "1000u 25V": ("C88727", "Rubycon 25PX, D10 x 16 mm, patas a 5 mm"),
    "1N5822": ("C2476", "MDD, Schottky 3 A 40 V, DO-201AD; la banda es el cátodo"),
    "1N5231B": ("C895239", "onsemi, zener de 5,1 V, DO-35"),
    "1N4148": ("C258182", "onsemi, DO-35"),
    "Verde": ("C128785", "Everlight, LED verde de 3 mm"),
    "Amarillo": ("C85160", "Everlight, LED amarillo de 3 mm"),
    "Rojo": ("C99771", "Everlight, LED rojo de 3 mm"),
    "NE5532": ("C5326", "TI NE5532P, DIP-8"),
    "CD4051BE": ("C5200", "TI, DIP-16"),
    "LM1875": ("C9666", "TI LM1875T/NOPB, TO-220-5 con patas alternadas. Alternativa más barata: HGSEMI LM1875T (C383068)"),
    "74HC14": ("C18723505", "XBLW SN74HC14N, DIP-14"),
    "74HC10": ("C18723500", "XBLW SN74HC10N, DIP-14. Alternativa: C22436647"),
    "74HC193": ("C22374086", "SN74HC193N(LX), DIP-16"),
    "LM3914": ("C55109573", "XBLW LM3914N, DIP-18"),
    "L7805": ("C3795", "STMicroelectronics L7805CV-DG, TO-220"),
    "ENTRADA 1": ("C692438", "XKB PJ-325C5-G, jack estéreo de 3,5 mm con contactos de reposo"),
    "CANAL 1": ("C221662", "C&K JS202011AQN, DPDT deslizante acodado"),
    "VOL +": ("C110153", "Pulsador 6 x 6 mm"),
    "±12 V": ("C3816291", "Phoenix Contact PT 1,5/3-3,5-H (1984620), paso 3,5 mm"),
    "PARLANTE L": ("C3819527", "Phoenix Contact PT 1,5/2-3,5-H (1984617), paso 3,5 mm"),
    "ENTRADA 2": ("C692438", "XKB PJ-325C5-G, jack estéreo de 3,5 mm con contactos de reposo"),
    "ENTRADA 3": ("C692438", "XKB PJ-325C5-G, jack estéreo de 3,5 mm con contactos de reposo"),
    "CANAL 2": ("C221662", "C&K JS202011AQN, DPDT deslizante acodado"),
    "CANAL 3": ("C221662", "C&K JS202011AQN, DPDT deslizante acodado"),
    "VOL −": ("C110153", "Pulsador 6 x 6 mm"),
    "PARLANTE R": ("C3819527", "Phoenix Contact PT 1,5/2-3,5-H (1984617), paso 3,5 mm"),
}

POR_HUELLA = {}
IDENTIDAD = {}


def precio(escalones, cantidad):
    """Precio unitario del escalón que corresponde; si el siguiente sale más barato en total, lo usa."""
    escalones = sorted((e["qty"], e["price"]) for e in escalones)
    pedido = max(cantidad, escalones[0][0])
    unitario = [u for q, u in escalones if q <= pedido][-1]
    for q, u in escalones:
        if q > pedido and q * u < pedido * unitario:
            pedido, unitario = q, u
    return pedido, unitario


def componentes():
    """{(valor, huella): [referencias]} de las piezas que van en el BOM del esquemático."""
    with tempfile.TemporaryDirectory() as tmp:
        ruta = os.path.join(tmp, "bom.csv")
        subprocess.run([KICAD_CLI, "sch", "export", "bom", "--fields", "Reference,Value,Footprint",
                        "--group-by", "", "--exclude-dnp", "-o", ruta, SCH], capture_output=True, check=True)
        with open(ruta, encoding="utf-8") as fh:
            salida = fh.read()
    grupos = defaultdict(list)
    for fila in csv.DictReader(io.StringIO(salida)):
        for ref in re.split(r"\s*,\s*", fila["Reference"]):
            grupos[(fila["Value"], fila["Footprint"])].append(ref)
    return grupos


def detalle_lcsc(codigo):
    url = f"https://wmsc.lcsc.com/ftps/wm/product/detail?productCode={codigo}"
    solicitud = Request(url, headers={"Accept": "application/json", "User-Agent": "Mozilla/5.0"})
    with urlopen(solicitud, timeout=12) as respuesta:
        datos = json.load(respuesta)
    producto = datos.get("result") or {}
    if datos.get("code") != 200 or producto.get("productCode") != codigo:
        raise ValueError(f"respuesta sin ficha verificable de {codigo}")
    return producto


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", action="store_true", help="Consulta LCSC directamente")
    args = parser.parse_args()
    con = sqlite3.connect(DB) if os.path.exists(DB) else None
    if con is None and not args.live:
        raise SystemExit(f"No está la base de piezas en {DB}. Indica JLCPCB_DB o usa --live.")
    fecha_local = (
        con.execute("select date(max(last_updated), 'unixepoch') from components").fetchone()[0]
        if con else None
    )
    hoy = date.today().isoformat()
    grupos = componentes()

    def fila_lcsc(codigo, cantidad, refs, valor, huella, nota):
        datos = None
        if args.live:
            try:
                datos = detalle_lcsc(codigo)
            except (URLError, TimeoutError, ValueError) as error:
                print(f"{codigo}: {error}; se consulta la copia local si existe.")
            time.sleep(0.5)
        if datos is not None:
            parte, fabricante = datos["productModel"], datos.get("brandNameEn") or ""
            existencias = datos.get("stockNumber")
            compra_minima = datos.get("minBuyNumber") or 1
            escalones = [
                {"qty": punto["ladder"], "price": punto["usdPrice"]}
                for punto in datos.get("productPriceList") or [] if punto.get("usdPrice") is not None
            ]
            fuente = f"LCSC {hoy}"
        else:
            fila = con.execute(
                "select mfr_part, manufacturer, stock, price_json, datasheet from components where lcsc=?",
                (codigo,),
            ).fetchone() if con else None
            if fila:
                parte, fabricante, existencias, datos_precio, hoja = fila
                if not fabricante and "ti.com" in (hoja or ""):
                    fabricante = "Texas Instruments"
                escalones = json.loads(datos_precio or "[]")
            else:
                parte, fabricante = IDENTIDAD.get(codigo, ("", ""))
                existencias, escalones = None, []
            compra_minima = 1
            fuente = f"Copia JLCPCB {fecha_local}" if fila else "Cotización pendiente"
        # Quantity es lo que lleva una placa; el pedido real respeta el mínimo de LCSC.
        minimo = max(compra_minima, min((p["qty"] for p in escalones), default=1))
        pedido = max(cantidad, minimo)
        unitario = subtotal = compra = ""
        disponibles = [p for p in escalones if existencias is not None and p["qty"] <= existencias]
        if disponibles and existencias >= pedido:
            pedido, importe = precio(disponibles, pedido)
            unitario, subtotal, compra = f"{importe:.4f}", f"{cantidad * importe:.2f}", f"{pedido * importe:.2f}"
        estado = " Agotado." if existencias == 0 else ""
        enlace = f"https://www.lcsc.com/product-detail/{codigo}.html"
        observacion = " ".join(p for p in (nota, f"[{fuente}]{estado}", enlace) if p)
        return [cantidad, codigo, parte, fabricante, refs, valor, huella,
                "" if existencias is None else existencias, unitario, subtotal, pedido, compra, observacion]

    orden = lambda r: (re.sub(r"\d", "", r), int(re.sub(r"\D", "", r) or 0))
    # Una fila por código LCSC: valores distintos con la misma parte (p. ej. J4 y J5) se juntan
    por_codigo = {}
    for (valor, huella), refs in grupos.items():
        entrada = POR_HUELLA.get((valor, huella)) or PARTES.get(valor)
        if entrada is None:
            raise SystemExit(f"Sin código LCSC para {valor} ({huella})")
        codigo, nota = entrada
        g = por_codigo.setdefault(codigo, dict(refs=[], valores=[], huella=huella, nota=nota))
        g["refs"] += refs
        g["valores"].append(valor)
    filas = []
    for codigo, g in sorted(por_codigo.items(), key=lambda kv: orden(sorted(kv[1]["refs"], key=orden)[0])):
        refs = sorted(g["refs"], key=orden)
        valores = ", ".join(sorted(set(g["valores"])))
        filas.append(fila_lcsc(codigo, len(refs), ", ".join(refs), valores, g["huella"], g["nota"]))
    faltan = [f"{f[1]} ({f[7]} < {f[10]})" for f in filas if f[7] == "" or f[7] < f[10]]
    por_placa = sum(float(f[9]) for f in filas if f[9])
    con_minimos = sum(float(f[11]) for f in filas if f[11])
    os.makedirs(os.path.dirname(CSV), exist_ok=True)
    # Encabezados en inglés: son los que la herramienta de BOM de LCSC reconoce sola al subir el archivo
    with open(CSV, "w", newline="", encoding="utf-8-sig") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["Quantity", "LCSC Part Number", "Manufacture Part Number", "Manufacturer", "Designator", "Value",
                    "Footprint", "Stock", "Unit Price (USD)", "Subtotal (USD)", "LCSC Min. Order", "Order Cost (USD)", "Nota"])
        w.writerows(filas)
    for f in filas:
        print(f"{f[1]:10} {f[2][:24]:24} x{f[0]:<3} mín.{f[10]:<4} {f[8] or '—':>7} {f[9] or '—':>6} USD  existencias {f[7]}")
    print(f"{len(filas)} líneas, {sum(f[0] for f in filas)} componentes por placa.")
    print(f"Costo de una placa: {por_placa:.2f} USD. Pedido respetando los mínimos de LCSC: {con_minimos:.2f} USD, sin envío.")
    if faltan:
        print("SIN EXISTENCIAS SUFICIENTES:", ", ".join(faltan))
    print(f"Escrito {os.path.relpath(CSV)}")


if __name__ == "__main__":
    main()
