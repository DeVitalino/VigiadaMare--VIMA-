"""Optional cross-language regression (requires Node.js, not needed to run app)."""
import json, random, subprocess, sys
from pathlib import Path
from copy import deepcopy
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from simulator import simulate
base=json.loads((ROOT/'data/simulation_request.json').read_text(encoding='utf-8'))
rng=random.Random(20261205)
cases=[base]
for i in range(40):
    d=deepcopy(base)
    p=d['parameters'];p['pump_capacity_m3h']=rng.choice([0,300,600,1200,2500]);p['initial_volume_m3']=rng.randrange(4001)
    for row in d['forecast']:
        row['precipitation_mm']=rng.choice([0,0,2,15,40,80]);row['sea_level_m']=rng.uniform(-1,1.5)
    cases.append(d)
script="global.window=global;require('./static/js/demo.js');const fs=require('fs');const cases=JSON.parse(fs.readFileSync(0,'utf8'));console.log(JSON.stringify(cases.map(c=>MareDemo.simulate(c))));"
js=json.loads(subprocess.check_output(['node','-e',script],input=json.dumps(cases).encode(),cwd=ROOT))
def compare(a,b,path=''):
    if isinstance(a,dict):
        assert a.keys()==b.keys(),path
        for k in a: compare(a[k],b[k],path+'.'+k)
    elif isinstance(a,list):
        assert len(a)==len(b),path
        for i,(x,y) in enumerate(zip(a,b)): compare(x,y,f'{path}[{i}]')
    elif isinstance(a,(int,float)) and not isinstance(a,bool):
        assert abs(a-b)<=.00101,(path,a,b)
    else: assert a==b,(path,a,b)
for i,(case,r) in enumerate(zip(cases,js)): compare(simulate(case),r,str(i))
print(f'{len(cases)} cenários: Python e JavaScript equivalentes (tolerância numérica de 0,001 para arredondamento).')
