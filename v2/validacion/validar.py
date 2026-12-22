#!/usr/bin/env python3
"""Valida la v2 del mezclador en ngspice y compara el circuito simulado con el esquemático de KiCad.

Uso:  python3 validar.py            todos los ensayos (termina con error si algo no cumple)
      python3 validar.py volumen    solo los ensayos indicados
"""
import csv, fcntl, json, math, os, random, re, subprocess, sys, tempfile, time
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor

AQUI = os.path.dirname(os.path.abspath(__file__)); RES = os.path.join(AQUI, 'resultados')
SCH = os.path.join(AQUI, '..', 'PCB', 'mixer_audio.kicad_sch')
CLI = os.environ.get('KICAD_CLI', '/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli')
HILOS = max(2, min(6, (os.cpu_count() or 4) - 2))
RL, G, F = 8.0, 31.0, (1e3, 5e3, 10e3)
CANALES = [(1,0,0), (0,1,0), (0,0,1), (1,1,0), (1,0,1), (0,1,1), (1,1,1)]
db = lambda x: 20 * math.log10(max(abs(x), 1e-30))
R, FALLOS, N = {}, [], [0]


def cumple(cond, texto):
    N[0] += 1
    if not cond: FALLOS.append(texto); print('   NO CUMPLE:', texto)
    return bool(cond)

def guarda(nombre, cab, filas):
    with open(f'{RES}/{nombre}.csv', 'w', newline='') as f:
        w = csv.writer(f, lineterminator='\n'); w.writerow(cab)
        w.writerows([[f'{v:.6g}' if isinstance(v, float) else v for v in x] for x in filas])

def ng(cuerpo, control, params=None, bloques=('audio', 'control', 'alimentacion'), ajustes=None, opciones='', t=300):
    """Simula los bloques de la placa. ajustes = {referencia: valor nuevo}; devuelve las filas de s.txt."""
    with tempfile.TemporaryDirectory() as d:
        c = '* mixer v2\n' + open(f'{AQUI}/modelos.lib').read()
        if params: c += '.param ' + ' '.join(f'{k}={v}' for k, v in params.items()) + '\n'
        for b in bloques:
            s = open(f'{AQUI}/{b}.inc').read()
            for ref, val in (ajustes or {}).items():
                s = re.sub(rf'(?m)^({ref} \S+ \S+) \S+$', rf'\g<1> {val}', s)
            c += s
        c += f'{cuerpo}\n.options {opciones}\n.control\nset wr_singlescale\n{control}\nquit\n.endc\n.end\n'
        # los .param repetidos: vale el último, así que se quitan los nominales que se redefinen
        for k in (params or {}): c = re.sub(rf'(?m)^(\.param (?=.*\b{k}=).*?)\b{k}=\S+', rf'\1', c, count=1)
        open(f'{d}/c.cir', 'w').write(c)
        p = subprocess.run(['ngspice', '-b', 'c.cir'], cwd=d, capture_output=True, text=True, timeout=t)
        if not os.path.exists(f'{d}/s.txt'): raise RuntimeError((p.stdout + p.stderr)[-2500:])
        return [[float(v) for v in l.split()] for l in open(f'{d}/s.txt') if l.strip()]

def par(f, casos):
    with ThreadPoolExecutor(HILOS) as ex: return list(ex.map(f, casos))

FUENTE = 'Vp p12_in 0 {vs}\nVn n12_in 0 -{vs}\nRLl out_l 0 8\nRLr out_r 0 8\n'
def entradas(act, amp=0.15, ac=0, lados='lr', frec=F):
    """Fuentes con 100 ohm de salida en los tres jacks; los canales apagados también reciben señal."""
    c = ''
    for i, f in enumerate(frec):
        for l in 'lr':
            a = amp if l in lados else 0
            c += f'Vs{i}{l} s{i}{l} 0 dc 0 ac {ac if act[i] and l in lados else 0} sin(0 {a} {f:g})\nRs{i}{l} s{i}{l} in{i+1}_{l} 100\n'
    return c
def sw(act): return {f'sw{i+1}': act[i] for i in range(3)}
def cod(k): return {f'ini{i}': k >> i & 1 for i in range(3)}
TRAN = 'tran 0.5u {T} 0 0.5u\nlinearize\nwrdata s.txt {v}'
def tonos(y, arm=50):
    """Amplitud de los armónicos de 1 kHz en un periodo de 1 ms con 2000 muestras."""
    n = len(y); r = {0: sum(y) / n}
    for k in range(1, arm + 1):
        a = sum(v * math.cos(2 * math.pi * k * i / n) for i, v in enumerate(y)); b = sum(v * math.sin(2 * math.pi * k * i / n) for i, v in enumerate(y))
        r[k] = 2 * math.hypot(a, b) / n
    return r


# ---------------------------------------------------------------- ensayos
KV = 2438 / 4838 * 30e3 / (30e3 + 2400 * 2438 / 4838 + 180)      # paso 7 del atenuador con la carga de R27
def mezcla():
    """Siete combinaciones de canales a volumen máximo; en estéreo, con 150 mV de pico por entrada."""
    def uno(act):
        d = ng(FUENTE.format(vs=12) + entradas(act), TRAN.format(T='4m', v='v(out_l) v(out_r)'), {**sw(act), **cod(7)}, opciones='reltol=1e-4')
        return act, tonos([v[1] for v in d[-2001:-1]]), tonos([v[2] for v in d[-2001:-1]])
    filas, teo = [], 0.15 * 10e3 / 10100 * KV * G
    for act, l, r in par(uno, CANALES):
        x = [(l[k], r[k]) for k in (1, 5, 10)]
        filas.append(['+'.join(str(i + 1) for i in range(3) if act[i]), teo] + [v for p in x for v in p])
        for i in range(3):
            for v in x[i]:
                if act[i]: cumple(abs(v / teo - 1) < 0.01, f'mezcla {act}: canal {i+1} = {v:.3f} V, se esperaban {teo:.3f} V')
                else: cumple(db(v / teo) < -60, f'mezcla {act}: el canal {i+1} apagado se filtra a {db(v/teo):.0f} dB')
    guarda('mezcla', ['canales', 'teoria_V', '1kHz_L', '1kHz_R', '5kHz_L', '5kHz_R', '10kHz_L', '10kHz_R'], filas)
    act = [v for f in filas for i, v in enumerate(f[2:]) if str(i // 2 + 1) in f[0]]
    apag = [v for f in filas for i, v in enumerate(f[2:]) if str(i // 2 + 1) not in f[0]]
    R['mezcla'] = dict(teoria=teo, min=min(act), max=max(act), apagado_dB=db(max(apag) / teo))

def frecuencia():
    """Respuesta de una entrada al parlante, con carga resistiva y con un modelo de parlante."""
    def uno(z):
        carga = FUENTE.format(vs=12) if z == 'R' else ('Vp p12_in 0 12\nVn n12_in 0 -12\n' + ''.join(
            f'Re{l} out_{l} w{l} 6.5\nLe{l} w{l} m{l} 0.4m\nRm{l} m{l} 0 30\nLm{l} m{l} 0 20m\nCm{l} m{l} 0 250u\nCc{l} out_{l} 0 2n\n' for l in 'lr'))
        return ng(carga + entradas((1,0,0), ac=1), 'ac dec 40 1 10meg\nwrdata s.txt vdb(out_l) vdb(out_r)', {**sw((1,0,0)), **cod(7)})
    x, y = par(uno, 'RZ'); g = min(x, key=lambda v: abs(v[0] - 1e3))[1]
    def cruce(f):
        for p, q in zip(f, f[1:]):
            if (p[1] - g + 3.0103) * (q[1] - g + 3.0103) <= 0: return p[0] * (q[0] / p[0]) ** ((g - 3.0103 - p[1]) / (q[1] - p[1]))
    en = lambda f0, f: min(f, key=lambda v: abs(v[0] - f0))[1] - g
    banda = [v[1] - g for v in x if 19.9 <= v[0] <= 20.1e3]
    R['frecuencia'] = dict(g1k=g, fl=cruce(x), fh=cruce(x[::-1]), g20=en(20, x), g20k=en(20e3, x), pico=max(v[1] for v in x) - g, pico_parlante=max(v[1] for v in y) - g)
    r = R['frecuencia']
    cumple(r['fl'] < 10 and r['fh'] > 50e3, f"banda {r['fl']:.1f} Hz a {r['fh']/1e3:.0f} kHz")
    cumple(min(banda) > -0.5, f'variación de {min(banda):.2f} dB entre 20 Hz y 20 kHz')
    cumple(max(r['pico'], r['pico_parlante']) < 1, 'pico de resonancia mayor que 1 dB')
    guarda('frecuencia', ['Hz', 'dB_8ohm', 'dB_parlante'], [[a[0], a[1], b[1]] for a, b in zip(x, y)])

LADDER = {**{f'R{9+i}': v for i, v in enumerate((2400, 1200, 634, 300, 150, 75, 39, 20, 20))}, **{f'R{18+i}': v for i, v in enumerate((2400, 1200, 634, 300, 150, 75, 39, 20, 20))}}
def volumen():
    """Ganancia por canal en los 8 niveles, con 1 y 3 canales, y con tolerancias del 1 % y rON de 80 a 400 ohm."""
    ac = 'ac lin 1 1k 1k\nwrdata s.txt vdb(out_l) vdb(out_r)'
    def nominal(c):
        k, act = c; m = sum(act)
        d = ng(FUENTE.format(vs=12) + entradas(act, ac=1), ac, {**sw(act), **cod(k)})[0]; return d[1] - db(m), d[2] - db(m)
    casos = [(k, a) for a in ((1,0,0), (1,1,1)) for k in range(8)]; y = par(nominal, casos)
    g1, g3 = [v[0] for v in y[:8]], [v[0] for v in y[8:]]
    def mc(s):
        rng = random.Random(s); aj = {r: v * rng.uniform(.99, 1.01) for r, v in LADDER.items()}; ron = rng.uniform(80, 400)
        return [ng(FUENTE.format(vs=12) + entradas((1,0,0), ac=1), ac, {**sw((1,0,0)), **cod(k), 'ron_mux': ron}, ajustes=aj)[0][1:3] for k in range(8)]
    M = par(mc, range(40)); pasos = [q[k+1][c] - q[k][c] for q in M for k in range(7) for c in (0, 1)]; lr = [q[k][0] - q[k][1] for q in M for k in range(8)]
    for k in range(8): cumple(abs(g1[k] - g3[k]) < 0.05, f'volumen {k}: {g1[k]:.2f} dB con 1 canal y {g3[k]:.2f} dB con 3')
    cumple(5.4 < min(pasos) and max(pasos) < 6.6, f'pasos de {min(pasos):.2f} a {max(pasos):.2f} dB')
    cumple(max(map(abs, lr)) < 0.5, f'diferencia entre L y R de {max(map(abs, lr)):.2f} dB')
    R['volumen'] = dict(g1=g1, g3=g3, rango=g1[7] - g1[0], paso_nominal=[g1[k+1] - g1[k] for k in range(7)], paso_min=min(pasos), paso_max=max(pasos), dif_LR=max(map(abs, lr)))
    guarda('volumen', ['codigo', 'dB_1_canal', 'dB_3_canales'], [[k, g1[k], g3[k]] for k in range(8)])

def potencia():
    """Barrido de la entrada con las dos salidas cargadas: recorte, potencia y calor en cada LM1875."""
    def uno(c):
        vs, a, zl = c
        d = ng(FUENTE.format(vs=vs).replace(' 8\n', f' {zl}\n') + entradas((1,0,0), a), TRAN.format(T='6m', v='v(out_l) i(v.xu4.vs) v(p12) v(n12) i(vp) i(vn)'), {**sw((1,0,0)), **cod(7)}, opciones='reltol=1e-4')[-2001:-1]
        h = tonos([v[1] for v in d]); n = len(d)
        pot = sum(v[1] ** 2 for v in d) / n / zl
        pd = sum(max(v[2], 0) * (v[3] - v[1]) + max(-v[2], 0) * (v[1] - v[4]) + 0.053 * (v[3] - v[4]) for v in d) / n
        return [vs, zl, a, h[1], pot, 100 * math.sqrt(sum(h[k] ** 2 for k in h if k > 1)) / h[1], pd, max(v[1] for v in d), min(v[1] for v in d), -sum(v[5] for v in d) / n]
    casos = [(12, a / 100, 8) for a in range(10, 86, 5)] + [(15, a / 100, 8) for a in range(20, 101, 8)] + [(12, a / 100, 4) for a in (20, 30, 40, 50, 60)]
    F_ = par(uno, casos); guarda('potencia', ['Vs', 'carga_ohm', 'entrada_Vp', 'salida_Vp', 'P_W', 'recorte_%', 'disipacion_W', 'max_V', 'min_V', 'I_fuente_A'], F_)
    r = {}
    for vs in (12, 15):
        f = [x for x in F_ if x[0] == vs and x[1] == 8]; lim = max((x for x in f if x[5] < 0.1), key=lambda x: x[4])
        r[vs] = dict(P=lim[4], Vp=lim[3], entrada=lim[2], PD=max(x[6] for x in f), I=max(x[9] for x in f))
    cumple(r[12]['P'] > 4, f"potencia sin recorte de {r[12]['P']:.1f} W")
    TA, TJ, JC, CS = 50, 150, 3, 1.6  # CS: aislador de mica con pasta, hoja de datos del LM1875
    r['theta_un_CI'] = (TJ - TA) / r[12]['PD'] - JC - CS; r['theta_comun'] = (TJ - TA) / (2 * r[12]['PD']) - (JC + CS) / 2
    # reposo máximo de la hoja de datos: 100 mA
    pm = r[12]['PD'] + 0.047 * 24; r['theta_comun_max'] = (TJ - TA) / (2 * pm) - (JC + CS) / 2; r['PD_max'] = pm
    R['potencia'] = r

def margenes():
    """Tres fuentes fuertes (2 Vrms) a la vez: el 4051 no debe ver más que sus rieles ni pasar 10 mA."""
    d = ng(FUENTE.format(vs=12) + entradas((1,1,1), 2.828), TRAN.format(T='4m', v='v(at_l7) v(p5) v(n5) v(mix_l)'), {**sw((1,1,1)), **cod(0)}, opciones='reltol=1e-3')
    m = max(abs(v[1]) for v in d); R['margenes'] = dict(at7=m, mix=max(abs(v[4]) for v in d))
    cumple(all(v[3] - 0.5 < v[1] < v[2] + 0.5 for v in d), f'la señal en X7 llega a {m:.2f} V')

def ruido():
    def uno(k):
        d = ng(FUENTE.format(vs=12) + entradas((1,1,1), ac=1), 'noise v(out_l) Vs0l dec 40 20 20k\nsetplot noise1\nlet s = onoise_spectrum\nwrdata s.txt s', {**sw((1,1,1)), **cod(k)})
        return math.sqrt(sum((p[1] ** 2 + q[1] ** 2) / 2 * (q[0] - p[0]) for p, q in zip(d, d[1:])))
    n = par(uno, range(8)); vmax = 8.86 / math.sqrt(2)  # tensión eficaz sin recorte a +-12 V
    R['ruido'] = dict(uV=[v * 1e6 for v in n], SNR=[db(vmax / v) for v in n]); cumple(db(vmax / n[7]) > 85, f'SNR de {db(vmax/n[7]):.0f} dB')

def leds():
    """Barra en los 8 códigos, con tolerancias del 1 %, regulador de 4,8 a 5,2 V y 10 mV de offset."""
    nodos = ' '.join(f'i(vl{i})' for i in range(1, 9))
    def uno(c):
        k, s = c; rng = random.Random(1000 * s + k); aj = {}; p = {**cod(k)}
        if s:
            aj = {r: v * rng.uniform(.99, 1.01) for r, v in dict(R41=10e3, R42=20e3, R43=40.2e3, R44=26.7e3, R45=26.7e3, R46=2200).items()}
            p.update(v7805=rng.uniform(4.8, 5.2), vos_led=rng.uniform(-.01, .01))
        # se mide la corriente de cada LED con su caída sobre el modelo: I = 10*I(REFOUT) si conduce
        d = ng('Vp p12_in 0 12\nVn n12_in 0 -12\n', 'op\nlet z=0\nwrdata s.txt ' + ' '.join(f'@d{6+i}[id]' for i in range(1, 9)) + ' v(dac) v(p5)', p, ('control', 'alimentacion'), aj)[0]
        return k, s, [v * 1e3 for v in d[1:9]], d[9], d[10]
    filas = par(uno, [(k, s) for s in range(0, 41) for k in range(8)])
    for k, s, i, dac, v5 in filas: cumple(sum(x > 1 for x in i) == k + 1 and all(x > 1 for x in i[:k+1]), f'LED: código {k}, caso {s}: {[round(x,1) for x in i]}')
    nom = [f for f in filas if f[1] == 0]; on = [x for f in filas for x in f[2] if x > 1]
    marg = min(min(d - (k + 1) * v / 10, (k + 2) * v / 10 - d) for k, s, i, d, v in filas)
    R['leds'] = dict(mA_min=min(on), mA_max=max(on), nominal=[f[2] for f in nom], margen_mV=marg * 1e3, casos=len(filas))
    guarda('leds', ['codigo'] + [f'D{6+i}_mA' for i in range(1, 9)] + ['DAC_V'], [[f[0]] + f[2] + [f[3]] for f in nom])

def pulsos(rng, eventos):
    """PWL del contacto de un pulsador con rebotes de hasta 5 ms al cerrar y al abrir. eventos = [(cierra, abre)]."""
    p = [(0, 0)]
    def pon(t, v): p.append((t, p[-1][1])); p.append((t + 1e-6, v))
    for a, b in eventos:
        for t0, v in ((a, 1), (b, 0)):
            pon(t0, v); t = t0
            for _ in range(rng.randint(0, 4)):
                t += rng.uniform(.05e-3, .6e-3); pon(t, 1 - v); t += rng.uniform(.05e-3, .6e-3); pon(t, v)
    return 'pwl(' + ' '.join(f'{t:.7g} {v}' for t, v in p) + ')'
BOT = '.model cont sw(vt=0.5 vh=0.1 ron=0.1 roff=1e9)\nSu btn_up 0 cu 0 cont\nSd btn_dn 0 cd 0 cont\nVu cu 0 {u}\nVd cd 0 {d}\n'
def azar(rng):
    vtm = rng.uniform(1.0, 2.4); vtp = rng.uniform(max(1.9, vtm + .45), 3.5)
    p = dict(vtp=vtp, vtm=vtm)
    for i in range(1, 5): p[f'td_inv{i}'] = f'{rng.uniform(4, 30):.2f}n'
    for i in range(1, 4): p[f'td_nand{i}'] = f'{rng.uniform(3, 25):.2f}n'
    for i in range(3): p[f'td_q{i}'] = f'{rng.uniform(8, 45):.2f}n'
    aj = {r: f'{100 * rng.uniform(.8, 1.2):.1f}n' for r in ('C23', 'C24')} | {r: f'{100 * rng.uniform(.99, 1.01):.2f}k' for r in ('R37', 'R38')}
    return p, aj
Q = 'v(q0) v(q1) v(q2) v(q3x)'
def lee(d, t, c=1):
    f = min(d, key=lambda v: abs(v[0] - t)); return sum((f[c + i] > 2.5) << i for i in range(3))
def contador():
    """Pulsaciones con rebote, retardos, umbrales y tolerancias aleatorios, más los casos con ambos pulsadores."""
    PASO, n = 0.07, 16
    def uno(s):
        rng = random.Random(s); q0 = s % 8; p, aj = azar(rng); sec = [rng.choice('ud') for _ in range(n)]
        # la mitad de las corridas insiste en un tope
        if s % 4 == 0: sec = ['u'] * 9 + ['d'] * 7
        if s % 4 == 1: sec = ['d'] * 9 + ['u'] * 7
        ev = {b: [(PASO * i + .01, PASO * i + .04) for i, x in enumerate(sec) if x == b] for b in 'ud'}
        d = ng('Vv p5 0 5\nVq p12 0 12\n' + BOT.format(u=pulsos(rng, ev['u']), d=pulsos(rng, ev['d'])), f'tran 0.2m {PASO*n:g} 0 0.5m\nlinearize v(q0) v(q1) v(q2)\nwrdata s.txt v(q0) v(q1) v(q2)', {**p, **cod(q0)}, ('control',), aj)
        r, q = [], q0
        for i, x in enumerate(sec):
            e = min(q + 1, 7) if x == 'u' else max(q - 1, 0); m = lee(d, PASO * i + .066); r.append((q, x, e, m)); q = m
        return r
    res = [x for r in par(uno, range(120)) for x in r]; malos = [x for x in res if x[2] != x[3]]
    cubre = {(q, x) for q, x, _, _ in res}
    cumple(not malos, f'contador: {len(malos)} pulsaciones incorrectas de {len(res)}, p. ej. {malos[:3]}'); cumple(len(cubre) == 16, 'contador: faltan transiciones por probar')
    def ambos(c):
        q0, orden, s = c; rng = random.Random(7 * s + q0); p, aj = azar(rng); a, b = (.01, .09), (.03, .06) if orden[2] == 'dentro' else (.03, .12)
        ev = {orden[0]: a, orden[1]: b}
        d = ng('Vv p5 0 5\nVq p12 0 12\n' + BOT.format(u=pulsos(rng, [ev['u']]), d=pulsos(rng, [ev['d']])), 'tran 0.2m 0.16 0 0.5m\nlinearize v(q0) v(q1) v(q2)\nwrdata s.txt v(q0) v(q1) v(q2)', {**p, **cod(q0)}, ('control',), aj)
        return q0, orden, lee(d, .158)
    am = par(ambos, [(q, o, s) for q in range(8) for o in (('u','d','dentro'), ('d','u','dentro'), ('u','d','cruzado'), ('d','u','cruzado')) for s in range(3)])
    salto = max(abs(q - f) for q, _, f in am); cumple(salto <= 2, f'con ambos pulsadores la cuenta salta {salto}')
    R['contador'] = dict(pulsaciones=len(res), errores=len(malos), ambos=len(am), salto_max_ambos=salto)
    guarda('contador', ['cuenta_inicial', 'pulsador', 'esperado', 'casos', 'errores'], [[q, {'u': 'VOL+', 'd': 'VOL-'}[x], min(q + 1, 7) if x == 'u' else max(q - 1, 0), sum(y[:2] == (q, x) for y in res), sum(y[:2] == (q, x) for y in malos)] for q in range(8) for x in 'ud'])

def alto(x, dt, f=20):
    a = 1 / (1 + 2 * math.pi * f * dt); y = [0.0]
    for p, q in zip(x, x[1:]): y.append(a * (y[-1] + q - p))
    return y
def encendido():
    """Rampa de alimentación: silencio y cuenta en cero desde cualquier estado inicial; golpe en el parlante.
    El golpe se mide desde +-8 V, el mínimo del LM1875: por debajo su modelo no es válido."""
    def uno(c):
        k, ib = c
        d = ng('Vp p12_in 0 pwl(0 0 20m 12)\nVn n12_in 0 pwl(0 0 20m -12)\nRLl out_l 0 8\nRLr out_r 0 8\n' + entradas((0,0,0), 0) + BOT.format(u='0', d='0'), 'tran 0.1m 2.5 0 0.5m\nlinearize v(q0) v(q1) v(q2) v(reset) v(out_l) v(p5) v(n5)\nwrdata s.txt v(q0) v(q1) v(q2) v(reset) v(out_l) v(p5) v(n5)', {**cod(k), 'ib_pa': ib})
        mudo = max((v[0] for v in d if v[4] > 2.5), default=0); s = [v[5] for v in d if v[0] > .0145]
        return lee(d, 2.4), mudo, max(map(abs, s)), d, max(map(abs, alto(s, d[1][0] - d[0][0])))
    y = par(uno, [(k, ib) for ib in ('0.2u', '2u') for k in range(8)]); cumple(all(v[0] == 0 for v in y), f'al encender la cuenta queda en {[v[0] for v in y]}')
    cumple(all(v[1] > .2 for v in y), 'el silencio al encender dura menos de 0,2 s'); cumple(max(v[4] for v in y) < .02 and max(v[2] for v in y) < .2, f'golpe de encendido de {max(v[2] for v in y)*1e3:.0f} mV, {max(v[4] for v in y)*1e3:.1f} mV sobre 20 Hz')
    R['encendido'] = dict(silencio_s=y[0][1], golpe_mV=max(v[2] for v in y[:8]) * 1e3, golpe_max_mV=max(v[2] for v in y) * 1e3, golpe_audible_mV=max(v[4] for v in y) * 1e3, v5=y[0][3][-1][6], n5=y[0][3][-1][7])

def alimentacion():
    """Tensiones internas con +-10,8 a +-15 V y polaridad invertida."""
    def uno(vs):
        a = abs(vs); s = 1 if vs > 0 else -1
        d = ng(f'Vp p12_in 0 {vs}\nVn n12_in 0 {-vs}\nRLl out_l 0 8\nRLr out_r 0 8\n' + entradas((1,0,0), 0), 'op\nwrdata s.txt v(p12) v(n12) v(p5) v(n5) i(vp) i(vn) i(v.xu10.vs) @d3[id]', cod(7))[0]
        return [vs] + d[1:]
    F_ = par(uno, (10.8, 12, 13.2, 15, -12, -15)); guarda('alimentacion', ['Vs', 'V+', 'V-', '+5V', '-5V', 'I+', 'I-', 'I_7805', 'I_D3'], F_)
    for f in F_:
        if f[0] > 0:
            cumple(4.75 < f[3] < 5.25 and -5.5 < f[4] < -4.5, f'a +-{f[0]} V: +5V = {f[3]:.2f}, -5V = {f[4]:.2f}'); cumple(f[3] - f[4] < 18, 'el 4051 supera 18 V')
        else: cumple(abs(f[1]) < .5 and abs(f[2]) < .5 and abs(f[5]) < 5e-3, f'polaridad invertida: {f[1]:.2f} V, {f[2]:.2f} V, {f[5]*1e3:.1f} mA')
    r = {f[0]: f for f in F_}; R['alimentacion'] = dict(PD_7805_12=(r[12][1] - r[12][3]) * r[12][7], PD_7805_15=(r[15][1] - r[15][3]) * r[15][7], n5=r[12][4], v5=r[12][3], reposo_mA=-r[12][5] * 1e3, invertida_mA=max(abs(r[-12][5]), abs(r[-15][5])) * 1e3)

def sistema():
    """Placa completa: tres canales con señal y VOL+ de 0 a 7 (con una pulsación de más), y VOL- de 7 a 0."""
    nodos = 'v(out_l) v(q0) v(q1) v(q2) v(out_r)'
    def uno(c):
        lado, amp, ib = c; rng = random.Random(5); ev = dict(u=[], d=[]); ev[lado] = [(.02 + .06 * i, .05 + .06 * i) for i in range(8)]
        cu = FUENTE.format(vs=12) + BOT.format(u=pulsos(rng, ev['u']), d=pulsos(rng, ev['d'])) + entradas((1,1,1), amp, frec=(440, 660, 880))
        return ng(cu, f'tran 20u 0.52 0 20u\nlinearize {nodos}\nwrdata s.txt {nodos}', {**sw((1,1,1)), **cod(0 if lado == 'u' else 7), 'ib_pa': ib}, opciones='reltol=1e-3')
    casos = [(l, a, ib) for a, ib in ((.12, '0.2u'), (0, '0.2u'), (0, '2u')) for l in 'ud']; y = dict(zip(casos, par(uno, casos)))
    su, ba = y['u', .12, '0.2u'], y['d', .12, '0.2u']
    niv = [[lee(d, .015 + .06 * i, 2) for i in range(9)] for d in (su, ba)]
    cumple(niv == [[0, 1, 2, 3, 4, 5, 6, 7, 7], [7, 6, 5, 4, 3, 2, 1, 0, 0]], f'sistema: niveles {niv}')
    clic = {}
    for (l, a, ib), d in y.items():
        if a == 0: dc = sorted(v[1] for v in d)[len(d) // 2]; clic[ib] = max(clic.get(ib, 0), max(abs(v[1] - dc) for v in d))
    cumple(max(clic.values()) < 5e-3, f'clic al cambiar de nivel sin señal: {clic}')
    R['sistema'] = dict(niveles=niv, clic_mV=clic['0.2u'] * 1e3, clic_max_mV=clic['2u'] * 1e3, pico_V=max(abs(v[1]) for v in su))
    todo = [(v[0], v[1], v) for v in su] + [(v[0] + .52, v[1], v) for v in ba]
    guarda('sistema', ['t_s', 'salida_L_V', 'nivel'], [[t, s, sum((v[2 + i] > 2.5) << i for i in range(3))] for t, s, v in todo[::10]])


# ---------------------------------------------------------------- comparación con KiCad
RED = {'+12V': 'p12', '-12V': 'n12', '+5V': 'p5', '-5V': 'n5', 'GND': '0'}
def kicad():
    """El circuito simulado y el esquemático deben tener las mismas piezas, valores y conexiones."""
    if not os.path.exists(SCH): print('   (todavía no hay esquemático)'); return
    with tempfile.TemporaryDirectory() as d:
        subprocess.run([CLI, 'sch', 'export', 'netlist', '--format', 'kicadxml', '-o', f'{d}/n.xml', SCH], check=True, capture_output=True); x = ET.parse(f'{d}/n.xml').getroot()
    val = {c.get('ref'): c.findtext('value') for c in x.iter('comp')}; K = {}
    for n in x.iter('net'):
        nom = n.get('name').lstrip('/'); nom = RED.get(nom, nom.lower())
        for p in n.findall('node'): K.setdefault(p.get('ref'), {})[p.get('pin')] = 'nc' if nom.startswith('unconnected') else nom
    S = {}
    for b in ('audio', 'control', 'alimentacion'):
        for l in open(f'{AQUI}/{b}.inc'):
            f = l.split()
            if not f or l[0] in '*.': continue
            f = [y for y in f if '=' not in y]; ref = f[0][1:] if f[0][0] == 'X' else f[0]; S[ref] = (f[1:-1], f[-1])
    num = lambda s: (lambda m: float(m[1]) * {'': 1, 'p': 1e-12, 'n': 1e-9, 'u': 1e-6, 'k': 1e3}[m[2]] if m else None)(re.match(r'([\d.]+)\s*([pnuk]?)', s))
    for ref, (nod, v) in S.items():
        if ref not in K: cumple(False, f'{ref} no está en el esquemático'); continue
        # en KiCad el pin 1 de un diodo es el cátodo
        ped = {'1': nod[1], '2': nod[0]} if ref[0] == 'D' else {str(i + 1): n for i, n in enumerate(nod)}
        if ref in ('SW4', 'SW5'): continue
        igual = all(K[ref].get(p, 'nc') == ('nc' if n.startswith('nc_') else n) for p, n in ped.items())
        cumple(igual, f'{ref}: SPICE {ped} y KiCad {K[ref]}')
        if ref[0] in 'RC': cumple(abs(num(val[ref]) / num(v) - 1) < 1e-6, f'{ref}: {v} en SPICE y {val[ref]} en KiCad')
    extra = sorted(r for r in K if r not in S); R['kicad'] = dict(comparados=len(S), solo_kicad=extra)
    cumple(set(extra) <= {'J4', 'J5', 'J6', 'SW4', 'SW5'}, f'piezas sin simular: {extra}')
    esp = {'J4': {'1': 'p12_in', '2': '0', '3': 'n12_in'}, 'J5': {'1': 'out_l', '2': '0'}, 'J6': {'1': 'out_r', '2': '0'}, 'SW4': {'1': 'btn_up', '2': '0'}, 'SW5': {'1': 'btn_dn', '2': '0'}}
    for r, e in esp.items(): cumple(K.get(r) == e, f'{r}: {K.get(r)}')


ENSAYOS = [mezcla, frecuencia, volumen, potencia, margenes, ruido, leds, contador, encendido, alimentacion, sistema, kicad]
if __name__ == '__main__':
    os.makedirs(RES, exist_ok=True); pedidos = sys.argv[1:]
    j = f'{RES}/resumen.json'
    for e in ENSAYOS:
        if pedidos and e.__name__ not in pedidos: continue
        t0, n0, f0 = time.time(), N[0], len(FALLOS); print(f'{e.__name__}...', flush=True); e()
        print(f'   {N[0]-n0-(len(FALLOS)-f0)} de {N[0]-n0} comprobaciones, {time.time()-t0:.1f} s', flush=True)
    with open(j, 'a+') as f:
        fcntl.flock(f, fcntl.LOCK_EX); f.seek(0); t = f.read(); todo = json.loads(t) if t and pedidos else {}
        todo.update(json.loads(json.dumps(R, default=str))); f.seek(0); f.truncate(); json.dump(todo, f, indent=1, ensure_ascii=False)
    print(f'\nTotal: {N[0]-len(FALLOS)} de {N[0]} comprobaciones cumplen.')
    sys.exit(bool(FALLOS))
