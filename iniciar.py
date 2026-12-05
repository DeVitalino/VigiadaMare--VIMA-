"""Start Flask when dependencies exist; otherwise use the local fallback."""
import sys
import threading
import webbrowser
import runpy
try:
    from app import app
except (ImportError, KeyError, OSError):
    print('Dependencias Flask indisponiveis. Iniciando servidor Python de reserva.',flush=True)
    runpy.run_module('servidor_reserva',run_name='__main__')
else:
    url='http://127.0.0.1:5000/'
    print('Vigia da Mare:',url,flush=True)
    if '--no-browser' not in sys.argv: threading.Timer(.8,lambda:webbrowser.open(url)).start()
    app.run(host='127.0.0.1',port=5000,debug=False)
