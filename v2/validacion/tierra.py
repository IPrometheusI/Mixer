#!/usr/bin/env python3
"""Caída en la tierra de la placa: 1 A por cada parlante y su efecto en las dos salidas.

Lee el cobre GND de mixer_audio.kicad_pcb, lo convierte en una malla de resistencias de
0,2 mm por caras (0,5 mohm por cuadro, cobre de 1 oz) y la resuelve. La referencia es C31.
Requiere numpy, scipy y Pillow, y el Python de KiCad para leer la placa.

Uso:  python3 tierra.py
"""
import json, os, subprocess, tempfile
import numpy as np
from PIL import Image, ImageDraw
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import spsolve
AQUI = os.path.dirname(os.path.abspath(__file__)); PLACA = os.path.join(AQUI, '..', 'PCB', 'mixer_audio.kicad_pcb')
KPY = os.environ.get('KICAD_PYTHON', '/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3')
LEER = r"""
import pcbnew,json,sys
b=pcbnew.LoadBoard(sys.argv[1]); mm=pcbnew.ToMM; o={'F':[],'B':[],'pads':{},'vias':[]}
def polis(s,l):
    for i in range(s.OutlineCount()):
        f=lambda c:[(mm(c.CPoint(k).x)-100,mm(c.CPoint(k).y)-50) for k in range(c.PointCount())]
        o[l].append([f(s.Outline(i))]+[f(s.Hole(i,h)) for h in range(s.HoleCount(i))])
for z in b.Zones():
    for l,n in ((pcbnew.F_Cu,'F'),(pcbnew.B_Cu,'B')):
        if z.IsOnLayer(l): polis(z.GetFilledPolysList(l),n)
for t in b.GetTracks():
    if t.GetNetname()!='GND': continue
    if t.GetClass()=='PCB_VIA': o['vias'].append((mm(t.GetPosition().x)-100,mm(t.GetPosition().y)-50)); continue
    s=pcbnew.SHAPE_POLY_SET(); t.TransformShapeToPolygon(s,t.GetLayer(),0,10000,pcbnew.ERROR_INSIDE); polis(s,'F' if t.GetLayer()==pcbnew.F_Cu else 'B')
for f in b.GetFootprints():
    for p in f.Pads():
        if p.GetNetname()=='GND':
            o['pads'][f.GetReference()+'.'+p.GetNumber()]=(mm(p.GetPosition().x)-100,mm(p.GetPosition().y)-50)
            for l,n in ((pcbnew.F_Cu,'F'),(pcbnew.B_Cu,'B')): s=pcbnew.SHAPE_POLY_SET(); p.TransformShapeToPolygon(s,l,0,10000,pcbnew.ERROR_INSIDE); polis(s,n)
json.dump(o,open(sys.argv[2],'w'))
"""
tmp = os.path.join(tempfile.mkdtemp(), 'gnd.json')
subprocess.run([KPY, '-c', LEER, PLACA, tmp], check=True, capture_output=True)

o=json.load(open(tmp)); h=.2; n=int(100/h); M={}
for l in 'FB':
    a=np.zeros((n,n),bool)
    for p in o[l]:
        i=Image.new('1',(n,n)); d=ImageDraw.Draw(i); d.polygon([(x/h,y/h) for x,y in p[0]],fill=1)
        for q in p[1:]: d.polygon([(x/h,y/h) for x,y in q],fill=0)
        a|=np.array(i)
    M[l]=a
idx=-np.ones((2,n,n),int); m=np.stack([M['F'],M['B']]); idx[m]=np.arange(m.sum()); N=m.sum(); R=[];C=[];G=[]
gs=1/0.0005 # 0,5 mohm por cuadro, cobre de 1 oz
def ad(a,b,g): R.extend([a,b,a,b]);C.extend([a,b,b,a]);G.extend([g,g,-g,-g])
for k in (0,1):
    for A,B in ((idx[k,:,:-1],idx[k,:,1:]),(idx[k,:-1,:],idx[k,1:,:])):
        s=(A>=0)&(B>=0); a,b=A[s],B[s]; g=np.full(a.size,gs); R+=[a,b,a,b];C+=[a,b,b,a];G+=[g,g,-g,-g]
nd={}
for q,(x,y) in list(o['pads'].items())+[(f'v{i}',v) for i,v in enumerate(o['vias'])]:
    ks=[]
    for k in (0,1):
        c=[(abs(dx)+abs(dy),idx[k,int(y/h)+dy,int(x/h)+dx]) for dx in range(-3,4) for dy in range(-3,4) if idx[k,int(y/h)+dy,int(x/h)+dx]>=0]; ks+=[v for _,v in c]
    ks=np.array(ks); nd[q]=ks[0]; g=np.full(ks.size-1,1e5); a=np.full(ks.size-1,ks[0]); b=ks[1:]; R+=[a,b,a,b];C+=[a,b,b,a];G+=[g,g,-g,-g]
Y=coo_matrix((np.concatenate(G),(np.concatenate(R),np.concatenate(C))),shape=(N,N)).tocsc(); ref=nd['C31.2']
Y=Y+coo_matrix(([1e6],([ref],[ref])),shape=(N,N)).tocsc()+coo_matrix((np.full(N,1e-9),(np.arange(N),np.arange(N))),shape=(N,N)).tocsc()

B = np.zeros((N, 2)); B[nd['J5.2'], 0] = 1; B[nd['J6.2'], 1] = 1; v = spsolve(Y, B); res = {}
for c, s in ((0, 'L'), (1, 'R')):
    f = lambda p: v[nd[p], c]
    r = res[s] = {'retorno_mohm': 1e3 * f({'L': 'J5.2', 'R': 'J6.2'}[s])}
    for S, ci, rl, u in (('L', 'C9.2', 'R17.2', 'U1.3'), ('R', 'C10.2', 'R26.2', 'U1.5')):
        # la entrada del LM1875 sigue la tierra de la escalera o, a volumen máximo, la de U1; C9 y C10 fijan la otra entrada
        r['error_' + S + '_mV_por_A'] = 31e3 * max((f(rl) - f(ci), f(u) - f(ci)), key=abs)
    print(f"1 A por el parlante {s}: retorno {r['retorno_mohm']:.1f} mohm, error en L {r['error_L_mV_por_A']:.2f} mV, en R {r['error_R_mV_por_A']:.2f} mV")
json.dump(res, open(os.path.join(AQUI, 'resultados', 'tierra.json'), 'w'), indent=1)
