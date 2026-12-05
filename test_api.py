"""Manual smoke test; run while local Flask server is running."""
import requests
from simulator import DEFAULTS

def main():
    base = 'http://127.0.0.1:5000'
    response = requests.get(base+'/api/forecast',params={'mode':'demo'},timeout=10)
    response.raise_for_status()
    f=response.json()
    response=requests.post(base+'/api/simulate',json=dict(source=f['source'],sea_level_reference=f['sea_level_reference'],forecast=f['forecast'],parameters=DEFAULTS),timeout=10)
    response.raise_for_status()
    result=response.json()
    print('Modo:',result['source'],'| Validado:',result['validated'])
    print('Reativo:',result['reactive'])
    print('Preditivo:',result['predictive'])
    print('Redução:',result['reduction_percent'],'%')
    print('Registros horários:',len(result['timeline']))
if __name__=='__main__': main()
