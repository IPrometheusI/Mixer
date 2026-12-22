#!/usr/bin/env python3
"""Genera los datos del artículo con ngspice y un modelo lógico. Uso: python3 generar.py"""
import os, re, math, random, itertools, subprocess, tempfile, json
from extraer import xml_multisim, netlist_multisim, modelo_lm3875, netlist_proteus
AQUI = os.path.dirname(os.path.abspath(__file__)); FIN = os.path.join(AQUI, '..', '..', '1-diseno-final')
R = {}

def num(s):
    m = re.fullmatch(r'([\d.]+)\s*([kuM]?)F?', s.strip()); return float(m[1]) * {'': 1, 'k': 1e3, 'u': 1e-6, 'M': 1e6}[m[2]]
def ng(cir, salida):
    """Ejecuta un circuito y devuelve las columnas que escribió con wrdata."""
    with tempfile.TemporaryDirectory() as t:
        open(f'{t}/.spiceinit', 'w').write('set ngbehavior=psa\nset wr_singlescale\n')
        open(f'{t}/c.cir', 'w').write(cir)
        p = subprocess.run(['ngspice', '-b', 'c.cir'], cwd=t, capture_output=True, text=True, timeout=900)
        f = f'{t}/{salida}'
        if not os.path.exists(f): raise SystemExit('ngspice falló:\n' + p.stdout[-3000:] + p.stderr[-3000:])
        return [[float(v) for v in l.split()] for l in open(f) if l.strip()]
def guarda(n, cab, filas):
    with open(f'{AQUI}/{n}.dat', 'w') as f:
        f.write(' '.join(cab) + '\n'); f.writelines(' '.join(f'{v:.6g}' for v in x) + '\n' for x in filas)
db = lambda x: 20 * math.log10(x)

# ---------------- diseños ----------------
xml = xml_multisim(f'{FIN}/Suma_de_canales.ms14'); N = netlist_multisim(xml); MOD = modelo_lm3875(xml)
val = lambda r: next(num(t) for t in N[r][1] if re.fullmatch(r'\d+(\.\d+)?[ku]?', t) and num(t) > 0 and t != '1')
pin = lambda r, p: N[r][0][p]
# comprobación de la topología de Suma_de_canales
s = N['S1'][0]
assert s['4'] == s['5'] == s['6'] == pin('R13', '3') and pin('R13', '1') == '0'
assert pin('R13', '2') == pin('R17', '2') and pin('R17', '1') == pin('U1', 'IN+')
assert pin('U1', 'IN-') == pin('R14', '2') == pin('R15', '1') and pin('R14', '1') == pin('U1', 'OUT') == pin('R16', '1')
assert pin('R15', '2') == pin('C1', '1') and pin('C1', '2') == '0'
RA = 10e3; assert all('10k' in N[r][1] for r in ('R10', 'R11', 'R12', 'R13'))
RF, RI, CI, RL, RB = 30e3, 1e3, 22e-6, 8.0, 1e3
for r, t in (('R14', '30k'), ('R15', '1k'), ('C1', '22u'), ('R16', '8'), ('R17', '1k')): assert t in N[r][1], r
G0 = 1 + RF / RI; F = (1e3, 5e3, 10e3); A = 0.15
S = netlist_proteus(f'{FIN}/Sistema_Audio.pdsprj'); M = netlist_proteus(f'{FIN}/MUX_Ganancia.pdsprj')
sis = {c[0]: c for c in S if c[0]}; mux = {c[0]: c for c in M if c[0]}
x2 = sis['U2'][3]; RN = [next(num(c[1]) for c in S if c[2] == 'MINRES150R' and c[3].get('1') == x2[f'X{k}']) for k in range(8)]
assert RN == [1250 * (k + 1) for k in range(8)]
assert mux['R8'][3]['2'] == 'GND' and mux['R8'][1] == '1k'                         # derivación a tierra
serie = sis['R16'][3]; R['R16_a_tierra_en_Sistema'] = 'GND' in serie.values()
nodo = serie['2']; R['conexiones_VIN+'] = [(c[0], p) for c in S for p, n in c[3].items() if n == nodo]
R['salidas_Q_conectadas'] = [p for p in sis['U4'][3] if p[0] == 'Q']
RS = 1e3

amp = f"""{MOD}
Vp vdd 0 12
Vm vcc 0 -12
XU inm inp vdd vcc out LM3875_TI
Rf out inm {RF}
Ri inm ci {RI}
Ci ci 0 {CI}
RL out 0 {RL}
"""
def fuentes(act, a=A):
    c = ''
    for i, f in enumerate(F):
        c += f'V{i} s{i} 0 dc 0 ac {1 if act[i] else 0} sin(0 {a} {f:g})\nRa{i} s{i} t{i} {RA}\nRsw{i} t{i} sum {1e-3 if act[i] else 1e12}\n'
    return c
def tonos(d, f0=1e3):
    """Amplitud de los armónicos de 1 kHz (periodo completo, muestreo uniforme)."""
    n = len(d); med = sum(d) / n; res = {}
    for k in range(1, 51):
        a = sum(v * math.cos(2 * math.pi * k * i / n) for i, v in enumerate(d)); b = sum(v * math.sin(2 * math.pi * k * i / n) for i, v in enumerate(d))
        res[k] = 2 * math.hypot(a, b) / n
    return med, res
def tran(cir, nodos='v(out)', T=6e-3):
    # el condensador Ci arranca cargado en su punto de operación; se analiza el último periodo de 1 kHz
    x = ng(f'* t\n{cir}\n.options reltol=1e-5\n.control\ntran 0.25u {T} 0 0.5u\nlinearize\nwrdata s.txt {nodos}\nquit\n.endc\n.end\n', 's.txt')
    n = 4000; return x[-n - 1:-1]

# ---------------- 1. selección y mezcla (Suma_de_canales) ----------------
pot = f'Rp sum 0 {RA}\nRb sum inp {RB}\n'; tabla = []
for act in sorted(itertools.product((0, 1), repeat=3), key=lambda a: (sum(a), [-v for v in a])):
    if not any(act): continue
    d = tran(fuentes(act) + pot + amp); med, h = tonos([v[1] for v in d]); m = sum(act)
    pot_l = sum(v[1] ** 2 for v in d) / len(d) / RL
    esp = {1, 5, 10}; dist = math.sqrt(sum(h[k] ** 2 for k in h if k not in esp)) / math.sqrt(sum(h[k] ** 2 for k in esp))
    tabla.append(dict(canales=[i + 1 for i in range(3) if act[i]], teo=A * G0 / (m + 1), sim=[h[1], h[5], h[10]],
                      pico=max(abs(v[1]) for v in d), P=pot_l, resid=dist))
    if m == 3:
        t0 = d[0][0]; guarda('mezcla', ['t', 'v'], [((v[0] - t0) * 1e3, v[1]) for v in d[::10]])
R['mezcla'] = tabla

# ---------------- 2. respuesta en frecuencia ----------------
x = ng(f'* ac\n{fuentes((1, 0, 0))}{pot}{amp}\n.control\nac dec 40 1 1meg\nwrdata s.txt vdb(out)\nquit\n.endc\n.end\n', 's.txt')
guarda('frecuencia', ['f', 'g'], [(v[0], v[1]) for v in x]); g1k = min(x, key=lambda v: abs(v[0] - 1e3))[1]
def cruce(filas):
    for p, q in zip(filas, filas[1:]):
        if (p[1] - g1k + 3.0103) * (q[1] - g1k + 3.0103) <= 0:
            u = (g1k - 3.0103 - p[1]) / (q[1] - p[1]); return p[0] * (q[0] / p[0]) ** u
R['banda'] = dict(g1k=g1k, teo=db(G0 / 2), fl=cruce(x), fh=cruce(x[::-1]), fl_teo=1 / (2 * math.pi * RI * CI),
                  g20=min(x, key=lambda v: abs(v[0] - 20))[1] - g1k, g20k=min(x, key=lambda v: abs(v[0] - 20e3))[1] - g1k)

# ---------------- 3. recorte y potencia máxima ----------------
rec = []
for a in [0.50 + 0.01 * i for i in range(15)]:
    d = tran(fuentes((1, 0, 0), a) + pot + amp, T=5e-3); med, h = tonos([v[1] for v in d])
    rec.append((a, h[1], math.sqrt(sum(h[k] ** 2 for k in h if k > 1)) / h[1], sum(v[1] ** 2 for v in d) / len(d) / RL, max(v[1] for v in d), min(v[1] for v in d)))
R['recorte'] = rec

# ---------------- límites según la hoja de datos SNAS083D ----------------
VT, TJ, TA_, THJC, THCS, THJA, IQ = 24.0, 150.0, 50.0, 1.0, 0.2, 43.0, 30e-3
PD = VT ** 2 / (2 * math.pi ** 2 * RL); PT = PD + VT * IQ; fmin = 2e6 / G0
R['lm3875'] = dict(P_dropout_max=(12 - 5) ** 2 / (2 * RL), v_in_dropout_max=(12 - 5) / G0, fh_min=fmin,
                   caida_20k_min=-10 * math.log10(1 + (20e3 / fmin) ** 2), PD_max=PD, P_total=PT, Tj_sin_disipador_25C=25 + PT * THJA,
                   theta_SA=(TJ - TA_) / PT - THJC - THCS)

# ---------------- 4. control de volumen ----------------
RON = 180.0   # CD4051B, valor típico con VDD - VEE = 10 V y 25 °C
def ganancia(k, act, modo):
    c = fuentes(act)
    if modo == 'seguidor': c += 'Eb b 0 sum 0 1\nRg sum 0 1e9\n'; ent = 'b'
    else: ent = 'sum'
    c += f'Ron {ent} x {RON if modo != "ideal" else 1e-3}\nRn x y {RN[k]}\n'
    c += (f'Rs y 0 {RS}\nRb y inp {RB}\n' if modo != 'entregado' else f'Rs y inp {RS}\n')
    y = ng(f'* v\n{c}{amp}\n.control\nac lin 1 1k 1k\nprint vdb(out)\nwrdata s.txt vdb(out)\nquit\n.endc\n.end\n', 's.txt')
    return y[0][1]
vol = []
for k in range(8):
    fila = dict(k=k, Rn=RN[k], red=db(G0 * RS / (RN[k] + RS)))
    for m, act in ((1, (1, 0, 0)), (2, (1, 1, 0)), (3, (1, 1, 1))):
        fila[f'dir{m}'] = ganancia(k, act, 'directo'); fila[f'dir{m}_teo'] = db(G0 * RS / (RA + m * (RON + RN[k] + RS)))
        if m in (1, 3):
            fila[f'seg{m}'] = ganancia(k, act, 'seguidor'); fila[f'seg{m}_teo'] = db(G0 / m * RS / (RN[k] + RS + RON))
    fila['entregado'] = ganancia(k, (1, 0, 0), 'entregado'); vol.append(fila)
R['volumen'] = vol
# en AC las fuentes activas son 1 V en fase: el resultado de m canales se divide entre m para expresarlo por canal
for f in vol:
    for m in (2, 3):
        f[f'dir{m}'] -= db(m)
        if f'seg{m}' in f: f[f'seg{m}'] -= db(m)
guarda('volumen', ['k', 'red', 'dir1', 'dir3', 'seg1', 'entregado'], [(f['k'], f['red'], f['dir1'], f['dir3'], f['seg1'], f['entregado']) for f in vol])

# ---------------- 5. barra de LED ----------------
leds = []; Q = [c for c in S if c[2] == 'BC547']; Z = [c for c in S if c[2] == '1N4748A']
Rl = [c for c in S if c[2] == 'MINRES150K']; L = [c for c in S if c[2].startswith('LED')]
pinza = next(c for c in S if c[2] == '$IAC AMMETER')
RX = 180.0    # CD4051B, valor típico a 10 V
for n in range(8):
    c = '.model qn npn(is=1.8e-14 bf=290 vaf=100 rb=10 re=0.5 rc=0.5)\n.model dz d(is=1e-14 n=1 rs=1 bv=22 ibv=11.5m)\n.model dl d(is=1e-19 n=2.18 rs=3)\nVcc c12 0 12\n'
    red = lambda t: '0' if t == 'GND' else 'c12' if t == '12V' else t.lower()
    for i, q in enumerate(Q): c += f"Q{i} {red(q[3]['C'])} {red(q[3]['B'])} {red(q[3]['E'])} qn\n"
    for i, q in enumerate(Z): c += f"DZ{i} {red(q[3]['A'])} {red(q[3]['K'])} dz\n"
    for i, q in enumerate(Rl): c += f"R{i} {red(q[3]['1'])} {red(q[3]['2'])} {num(q[1])}\n"
    c += f"Vam {red(pinza[3]['0'])} {red(pinza[3]['1'])} 0\n"
    orden = []
    for i, q in enumerate(L):
        c += f"Vl{i} {red(q[3]['A'])} l{i} 0\nDL{i} l{i} {red(q[3]['K'])} dl\n"
        a = q[3]['A']; a = pinza[3]['0'] if a == pinza[3]['1'] else a
        e = next(r[3]['2'] for r in Rl if r[3]['1'] == a); orden.append(int(next(t[3]['B'] for t in Q if t[3]['E'] == e)[1]))
    c += f'Ron c12 x{n} {RX}\n' + ''.join(f'Roff{i} x{i} 0 1e9\n' for i in range(8))
    y = ng(f'* led\n{c}.control\nop\nwrdata s.txt ' + ' '.join(f'i(vl{i})' for i in range(8)) + ' i(vcc)\nquit\n.endc\n.end\n', 's.txt')[0]
    cor = [0] * 8
    for i, o in enumerate(orden): cor[o] = y[1 + i] * 1e3
    leds.append(dict(n=n, mA=cor, total=-y[9] * 1e3))
R['leds'] = leds; R['colores'] = {o: L[i][2] for i, o in enumerate(orden)}
guarda('leds', ['led'] + [f'n{n}' for n in range(8)], [[i] + [leds[n]['mA'][i] for n in range(8)] for i in range(8)])

# ---------------- 6. contador con topes (Deadlock) ----------------
D = netlist_proteus(f'{FIN}/Deadlock.pdsprj')
class Logica:
    """Simulación por eventos de la netlist; retardos aleatorios de min a max en ns."""
    def __init__(s, rng, q0=0, mejora=False):
        s.t = 0.0; s.cola = []; s.v = {'GND': 0, '5V': 1}; s.q = q0; s.id = 0; s.g = []; s.ver = {}
        cont = next(c for c in D if c[2] == '74LS192')[3]; s.c = cont; s.up, s.dn, s.pl = cont['UP'], cont['DN'], cont['PL']
        for c in D:
            p = c[3]
            if c[2] in ('NOT', 'AND', 'AND_4', 'OR'):
                ent = [v for k, v in p.items() if k != 'Q']
                f = {'NOT': lambda e: 1 - e[0], 'AND': lambda e: int(all(e)), 'AND_4': lambda e: int(all(e)), 'OR': lambda e: int(any(e))}[c[2]]
                s.g.append((ent, p['Q'], f, rng.uniform(3, 22)))
            elif c[2] == '74LS257':
                for b in '1234': s.g.append(([p['$A$/B'], p[b + 'A'], p[b + 'B']], p[b + 'Y'], lambda e: e[2] if e[0] else e[1], rng.uniform(5, 21)))
        s.rq = rng.uniform(15, 47); s.rl = rng.uniform(15, 40)
        s.v[s.up] = s.v[s.dn] = 1
        for i in range(4): s.v[f'Q{i}'] = q0 >> i & 1
        for _ in range(30):
            for e, o, f, r in s.g: s.v[o] = f([s.v.get(a, 0) for a in e])
    def pon(s, n, v, r):
        s.id += 1; s.ver[n] = s.id; s.cola.append((s.t + r, s.id, n, v))
    def carga(s):
        s.q = sum(s.v[s.c[f'D{i}']] << i for i in range(4)); s.sal(s.rl)
    def sal(s, r):
        for i in range(4): s.pon(f'Q{i}', s.q >> i & 1, r)
    def corre(s, hasta):
        while s.cola and min(s.cola)[0] <= hasta:
            e = min(s.cola); s.cola.remove(e); s.t, i, n, v = e
            if s.ver[n] != i or s.v.get(n) == v: continue
            s.v[n] = v
            for ent, o, f, r in s.g:
                if n in ent: s.pon(o, f([s.v[a] for a in ent]), r)
            if s.v[s.pl] == 0: s.carga()                           # carga asíncrona, activa en bajo
            elif n == s.up and v == 1 and s.v[s.dn] == 1: s.q = 0 if s.q == 9 else s.q + 1; s.sal(s.rq)
            elif n == s.dn and v == 1 and s.v[s.up] == 1: s.q = 9 if s.q == 0 else s.q - 1; s.sal(s.rq)
        s.t = hasta
    def pulsa(s, *n):
        for a in n: s.pon(a, 0, 0)
        s.corre(s.t + 1e6)
        for a in n: s.pon(a, 1, 0.0 if len(n) == 1 else random.uniform(0, 1000))
        s.corre(s.t + 1e6); return s.q
rng = random.Random(1); random.seed(1); fallos = 0; total = 0; tab = {}
for it in range(500):
    for q in range(8):
        for b in ('UP', 'DN'):
            l = Logica(rng, q); r = l.pulsa(l.up if b == 'UP' else l.dn); esp = min(q + 1, 7) if b == 'UP' else max(q - 1, 0)
            total += 1; fallos += r != esp; tab.setdefault((q, b), set()).add(r)
R['contador'] = dict(casos=total, fallos=fallos, tabla={f'{q}{b}': sorted(v) for (q, b), v in tab.items()})
R['ambos'] = {q: sorted({(lambda l: l.pulsa(l.up, l.dn))(Logica(rng, q)) for _ in range(200)}) for q in range(8)}
R['fuera'] = {f'{q}{b}': sorted({(lambda l: l.pulsa(l.up if b == 'UP' else l.dn))(Logica(rng, q)) for _ in range(100)}) for q in (8, 9) for b in ('UP', 'DN')}
sec = Logica(rng, 0); tr = []
for i, b in enumerate(['UP'] * 9 + ['DN'] * 9): q = sec.pulsa(sec.up if b == 'UP' else sec.dn); tr.append((i + 1, q))
R['secuencia'] = tr; guarda('contador', ['i', 'q'], [(0, 0)] + tr)
json.dump(R, open(f'{AQUI}/resumen.json', 'w'), indent=1, ensure_ascii=False)
print(json.dumps(R, indent=None, ensure_ascii=False))
