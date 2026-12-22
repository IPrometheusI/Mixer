"""Lee las conexiones y los valores directamente de los diseños de Multisim (.ms14) y Proteus (.pdsprj)."""
import re, struct, html, zipfile, collections
import xml.etree.ElementTree as ET

# ---------- Multisim: XML comprimido con PKWARE DCL ----------
def _tabla(rep):
    L = []
    for b in rep: L += [b & 15] * ((b >> 4) + 1)
    cnt = [0] * 14
    for l in L: cnt[l] += 1
    ofs = [0] * 15
    for i in range(1, 14): ofs[i + 1] = ofs[i] + cnt[i]
    sym = [0] * len(L)
    for i, l in enumerate(L):
        if l: sym[ofs[l]] = i; ofs[l] += 1
    return cnt, sym
_LIT = _tabla([11,124,8,7,28,7,188,13,76,4,10,8,12,10,12,10,8,23,8,9,7,6,7,8,7,6,55,8,23,24,12,11,7,9,11,12,6,7,22,5,7,24,6,11,9,6,7,22,7,11,38,7,9,8,25,11,8,11,9,12,8,12,5,38,5,38,5,11,7,5,6,21,6,10,53,8,7,24,10,27,44,253,253,253,252,252,252,13,12,45,12,45,12,61,12,45,44,173])
_LEN = _tabla([2,35,36,53,38,23]); _DIS = _tabla([2,20,53,230,247,151,248])
_BASE = [3,2,4,5,6,7,8,9,10,12,16,24,40,72,136,264]; _EXT = [0]*8 + [1,2,3,4,5,6,7,8]

def _explode(d):
    p, buf, n, out = 2, 0, 0, bytearray()
    def bits(k):
        nonlocal p, buf, n
        while n < k: buf |= d[p] << n; p += 1; n += 8
        v = buf & ((1 << k) - 1); buf >>= k; n -= k
        return v
    def dec(h):
        cod = pri = idx = 0; cnt, sym = h
        for l in range(1, 14):
            cod |= bits(1) ^ 1
            if cod < pri + cnt[l]: return sym[idx + cod - pri]
            idx += cnt[l]; pri = (pri + cnt[l]) << 1; cod <<= 1
        raise ValueError('código no válido')
    while True:
        if bits(1):
            s = dec(_LEN); ln = _BASE[s] + bits(_EXT[s])
            if ln == 519: return bytes(out)
            k = 2 if ln == 2 else d[1]
            dist = (dec(_DIS) << k); dist += bits(k) + 1
            for _ in range(ln): out.append(out[-dist])
        else: out.append(dec(_LIT) if d[0] else bits(8))

def xml_multisim(ruta):
    d = open(ruta, 'rb').read(); p = len(b'MSMCompressedElectronicsWorkbenchXML')
    total = struct.unpack_from('<Q', d, p)[0]; p += 8; out = b''
    while len(out) < total:
        c = struct.unpack_from('<I', d, p + 4)[0]; p += 8
        out += _explode(d[p:p + c]); p += c
    return out.decode('latin1')

def netlist_multisim(x):
    """{ref: ({pin: nodo}, [textos])}"""
    x = re.sub(r'^<\?xml[^>]*\?>', '', x); x = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f]', '', x)
    r = ET.fromstring(x); cl = lambda s: re.sub(r'^&(ASC|UNI)', '', s or '')
    comp, port = {}, {}
    for it in r.iter('Item'):
        if it.get('CiID') and len(it):
            c = it[0]
            if c.tag == 'CiPort': port[it.get('CiID')] = (c.get('Component'), cl(c.get('LocalName')))
            elif c.get('SymCompID'): comp[it.get('CiID')] = c
    pin = collections.defaultdict(dict)
    for n in r.iter('CiNode'):
        for p in n.findall('Ports/Item'):
            q = port.get(p.get('CiID'))
            if q: pin[q[0]][q[1]] = cl(n.get('LocalName'))
    return {cl(c.get('LocalName')): (pin[i], [cl(e.get('Value')) for e in c.iter('Item') if e.get('Value')])
            for i, c in comp.items() if cl(c.get('LocalName')) != '0'}

def modelo_lm3875(x):
    """Modelo de TI incluido en el .ms14, adaptado a la sintaxis de ngspice."""
    i = x.find('.SUBCKT LM3875/TI'); a = x.rfind('"', 0, i); b = x.find('"', i)
    t = html.unescape(x[a + 1:b]); t = t[t.find('*'):].replace('LM3875/TI', 'LM3875_TI')
    # LIMIT de PSpice admite los límites en cualquier orden; se escribe de forma explícita
    def lim(m):
        s = m.group(1); prof = 0; args = ['']
        for ch in s:
            if ch == ',' and prof == 0: args.append(''); continue
            prof += (ch == '(') - (ch == ')'); args[-1] += ch
        e, u, v = args
        return f'{{min(max({e},min({u},{v})),max({u},{v}))}}'
    return re.sub(r'\{LIMIT\((.*)\)\}', lim, t)

# ---------- Proteus: registros binarios de ROOT.DSN ----------
def _pines(cdb):
    """{ref: [nombres de pin en orden]} a partir de ROOT.CDB"""
    res = {}
    for m in re.finditer(rb'[\x02-\x05](?=[A-Z])', cdb):
        L = m.group()[0]; p = m.end(); ref = cdb[p:p + L]; p += L
        if not re.fullmatch(rb'[A-Z]+\d+', ref): continue
        n = int.from_bytes(cdb[p:p + 4], 'little'); p += 4
        if not 1 <= n <= 20: continue
        pines = []
        for _ in range(n):
            par = []
            for _ in range(2):
                l = cdb[p]; par.append(cdb[p + 1:p + 1 + l]); p += 1 + l
            if any(len(q) > 6 or not all(32 <= c < 127 for c in q) for q in par): break
            pines.append(par[0].decode())
        if len(pines) == n: res.setdefault(ref.decode(), pines)
    return res

def _texto(b):
    """Último texto con prefijo de longitud (0xFF, longitud, caracteres)."""
    for m in reversed(list(re.finditer(rb'(?s)\xff(?=([\x01-\x1e]))', b))):
        t = b[m.end() + 1:m.end() + 1 + m.group(1)[0]]
        if len(t) == m.group(1)[0] and all(32 <= c < 127 for c in t): return t.decode()
    return ''

def netlist_proteus(ruta):
    """Lista de (ref, valor, símbolo, {pin: nodo}); los nodos con nombre usan su etiqueta."""
    z = zipfile.ZipFile(ruta); d = z.read('ROOT.DSN'); pin = _pines(z.read('ROOT.CDB'))
    malla = lambda x, y: x % 12700 == 0 and y % 12700 == 0 and abs(x) < 4e7 and abs(y) < 4e7
    u32 = lambda p: struct.unpack_from('<I', d, p)[0]; xy = lambda p: struct.unpack_from('<ii', d, p)
    cable, etiq = {}, {}
    for m in re.finditer(rb'WIRE\0(\0\0|\x01\0\xff[\x01-\x10])', d):
        j = m.start(); ini = d.rfind(b'\xc0\x9e\0\0\0\x40', j - 60, j)
        if ini < 0: continue
        if d[j + 5]:
            nom = d[j + 9:j + 9 + d[j + 8]].decode('latin1').upper(); k = d.find(b'WIRE LABEL', j, j + 90) + 15
        else: nom, k = None, j + 7
        n = struct.unpack_from('<H', d, k)[0]
        if not 2 <= n <= 60: continue
        pts = [xy(k + 2 + 8 * i) for i in range(n)]
        if all(malla(*p) for p in pts):
            cable[ini - 6] = pts
            if nom: etiq[ini - 6] = nom
    par = {}
    def f(a):
        par.setdefault(a, a)
        while par[a] != a: a = par[a]
        return a
    def une(a, b): par[f(a)] = f(b)
    for w, pts in cable.items(): une(pts[0], pts[-1]); une(('w', w), pts[0])
    for w, nom in etiq.items(): une(('w', w), ('e', nom))
    ini = min(cable) - 3000
    def destino(t):
        if t in cable: return ('w', t)
        for k in (0, 1, 2):
            if t + 9 + k <= len(d) and d[t + k] == 1 and malla(*xy(t + k + 1)): return xy(t + k + 1)
    for m in re.finditer(rb'\$TER(GROUND|INPUT|OUTPUT)|\$DCGEN', d[ini:]):
        p = ini + m.start(); k = re.compile(rb'(TERMINAL|GENERATOR) LABEL').search(d, p, p + 400)
        if not k: continue
        if m.group() == b'$TERGROUND': nom = 'GND'
        elif m.group() == b'$DCGEN':
            v = re.search(rb'\{VALUE=([^}]*)\}', d[k.end():k.end() + 260]); nom = v.group(1).decode() + 'V'
        else: nom = re.search(rb'Q\d', d[p:k.start()]).group().decode()
        for q in range(k.end(), k.end() + 330):
            t = u32(q); g = ('w', t) if t in cable else destino(t) if ini < t < len(d) - 20 else None
            if g: une(g, ('e', nom)); break
    ids = {}
    def nodo(t):
        r = f(t)
        for a in list(par):
            if a[0] == 'e' and f(a) == r: return a[1]
        return ids.setdefault(r, f'n{len(ids) + 1}')
    res = []
    for m in re.finditer(rb'(?s)(?=([\x01-\x28])\x00([\x02-\x14]))', d[ini:]):
        p = ini + m.start(); n, L = d[p], d[p + 2]; sim = d[p + 3:p + 3 + L]; q = p + 3 + L
        if not re.fullmatch(rb'[A-Z0-9$][A-Za-z0-9_\-$ ]+', sim) or not malla(*xy(q)): continue
        if d.rfind(b'PROPERTIES', p - 300, p) < 0: continue
        ctx = d[max(ini, p - 700):p]; c = ctx.rfind(b'COMPONENT ID'); a = ctx[:c]; a = a[:a.rfind(b'Default Font')]
        ref = _texto(a); v = ctx[c + 12:ctx.rfind(b'COMPONENT VALUE')]; val = _texto(v[:v.rfind(b'Default Font')])
        nom = pin.get(ref) if len(pin.get(ref, [])) == n else None
        con = {}
        for k in range(n):
            t = u32(q + 25 + 4 * k)
            if t: con[(nom[k] if nom and nom[k] else str(k))] = nodo(destino(t))
        res.append((ref, val, sim.decode(), con))
    return res

if __name__ == '__main__':
    import os, sys
    base = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '1-diseno-final')
    for r, (p, t) in netlist_multisim(xml_multisim(f'{base}/Suma_de_canales.ms14')).items(): print(r, p)
    for a in ('MUX_Ganancia', 'MUX_LED', 'Deadlock', 'Sistema_Audio'):
        print('\n==', a)
        for c in netlist_proteus(f'{base}/{a}.pdsprj'): print(*c)
