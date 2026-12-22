#!/usr/bin/env python3
"""Prepara los datos del artículo a partir de ../../validacion y comprueba sus ecuaciones.

Lee los CSV de validacion/resultados, calcula las curvas teóricas y repite el ensayo del contador
con los límites completos de las hojas de datos. No modifica la carpeta de validación.
Uso: python3 generar.py   (requiere ngspice; tarda unos 15 s)
"""
import csv, json, math, os, sys, tempfile
AQUI = os.path.dirname(os.path.abspath(__file__)); VAL = os.path.join(AQUI, '..', '..', 'validacion')
sys.path.insert(0, VAL); sys.dont_write_bytecode = True
import validar
db = lambda x: 20 * math.log10(x); R = {}

def lee(n): return [{k: float(v) if k != 'canales' else v for k, v in f.items()} for f in csv.DictReader(open(f'{VAL}/resultados/{n}.csv'))]
def guarda(n, cab, filas):
    with open(f'{AQUI}/{n}.dat', 'w') as f:
        f.write(' '.join(cab) + '\n'); f.writelines(' '.join(f'{v:.6g}' for v in x) + '\n' for x in filas)
res = json.load(open(f'{VAL}/resultados/resumen.json'))

# ---------------- volumen: escalera, ecuación de la ganancia y simulación ----------------
ESC = [2400, 1200, 634, 300, 150, 75, 39, 20, 20]; RT = sum(ESC); RG, RON, RB, G = 100, 180, 30e3, 31
v1 = [l.split() for l in open(f'{AQUI}/../../../v1/4-paper/datos/volumen.dat')][1:]
filas = []; tabla = []
for k, f in enumerate(lee('volumen')):
    rk = sum(ESC[-1 - k:]); a = rk / RT
    teo = db(10e3 / (RG + 10e3) * a * RB / (RB + RON + a * (1 - a) * RT) * G)
    filas.append((k, f['dB_1_canal'], teo, float(v1[k][2])))
    tabla.append(dict(k=k, R_toma=rk, escalera_dB=db(a), ideal_dB=db(2 ** (k - 8)), ganancia_dB=f['dB_1_canal'], teoria_dB=teo))
guarda('volumen', ['k', 'v2', 'teo', 'v1'], filas)
R['volumen'] = dict(R_total=RT, tabla=tabla, dif_max_teoria_dB=max(abs(f[1] - f[2]) for f in filas),
                    error_escalera_dB=max(abs(t['escalera_dB'] - t['ideal_dB']) for t in tabla))

# ---------------- frecuencia, potencia y sistema ----------------
guarda('frecuencia', ['f', 'g'], [(f['Hz'], f['dB_8ohm']) for f in lee('frecuencia') if f['Hz'] <= 1.001e6])
guarda('potencia', ['vi', 'P', 'PD'], [(f['entrada_Vp'], f['P_W'], f['disipacion_W']) for f in lee('potencia') if f['Vs'] == 12 and f['carga_ohm'] == 8])
guarda('sistema', ['t', 'v', 'k'], [(f['t_s'], f['salida_L_V'], f['nivel']) for f in lee('sistema')])

# ---------------- calor: ecuación de la hoja de datos y disipador común ----------------
a12 = next(f for f in lee('alimentacion') if f['Vs'] == 12); vs = a12['V+'] - a12['V-']; pd = res['potencia']['12']['PD']; pmax = res['potencia']['PD_max']
sa = lambda p, cs, tj=150, ta=50, jc=3: (tj - ta) / (2 * p) - (jc + cs) / 2
R['calor'] = dict(V_total=vs, PD_teoria=vs ** 2 / (2 * math.pi ** 2 * 8) + vs * 0.053, PD_simulada=pd, PD_reposo_max=pmax,
                  disipador_aislador_1=sa(pmax, 1), disipador_mica=sa(pmax, 1.6), Tj_con_5_por_vatio=50 + 2 * pmax * 5 + pmax * 4.6)

# ---------------- otras ecuaciones ----------------
g = [1 / 10e3, 1 / 20e3, 1 / 40.2e3, 2 / 26.7e3]
dac = [5 * (g[3] / 2 + g[0] * (k >> 2 & 1) + g[1] * (k >> 1 & 1) + g[2] * (k & 1)) / sum(g) for k in range(8)]
R['otras'] = dict(DAC_V=dac, DAC_dif_max_V=max(abs(v - .75 - .5 * k) for k, v in enumerate(dac)), LED_mA=12.5 / 2.2, silencio_s=math.log(5 / 2.1), rebote_ms=10 * math.log(5 / 2.1),
                  diafonia_LaR_dB=db(1.5803568804759036e-3 / 8), diafonia_RaL_dB=db(0.7746460377721726e-3 / 8))

# ---------------- contador con los límites completos de las hojas de datos a 4,5 V ----------------
# 74HC14: 4 a 31 ns y umbrales interpolados a 5 V; 74HC10: 3 a 24 ns; 74HC193: 8 a 63 ns
def azar(rng):
    vtm = rng.uniform(1.0, 2.7); p = dict(vtm=vtm, vtp=rng.uniform(max(1.73, vtm + .43), 3.49))
    for n, r, a, b in (('td_inv', range(1, 5), 4, 31), ('td_nand', range(1, 4), 3, 24), ('td_q', range(3), 8, 63)):
        for i in r: p[f'{n}{i}'] = f'{rng.uniform(a, b):.2f}n'
    return p, {r: f'{100 * rng.uniform(.8, 1.2):.1f}n' for r in ('C23', 'C24')} | {r: f'{100 * rng.uniform(.99, 1.01):.2f}k' for r in ('R37', 'R38')}
with tempfile.TemporaryDirectory() as t: validar.RES = t; validar.azar = azar; validar.contador()
R['contador_limites_completos'] = validar.R['contador']
json.dump(R, open(f'{AQUI}/resumen.json', 'w'), indent=1, ensure_ascii=False); print(json.dumps(R, indent=1, ensure_ascii=False))
