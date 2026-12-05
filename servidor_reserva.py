"""Local HTTP fallback when Flask is unavailable. Uses the real Python model.
Only for the hackathon prototype, binds to localhost. Not a production server.
"""
import argparse
import json
import mimetypes
import threading
import webbrowser
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit, parse_qs, unquote
from simulator import simulate

ROOT = Path(__file__).resolve().parent
try:
    from weather import forecast, ForecastUnavailable
except (ImportError, OSError, KeyError):
    # Offline demo also works with a bare Python installation on Windows.
    class ForecastUnavailable(Exception):
        pass
    def forecast(mode):
        if mode != 'demo':
            raise ForecastUnavailable('Instale as dependências para acessar as APIs externas.')
        tz = timezone(timedelta(hours=-3))
        now = datetime.now(tz)
        start = now.replace(minute=0, second=0, microsecond=0) + timedelta(hours=1)
        data = json.loads((ROOT/'data'/'demo.json').read_text(encoding='utf-8'))
        return dict(source='demo', region='Itapagipe', timezone='America/Bahia',
                    updated_at=now.isoformat(timespec='seconds'), sea_level_reference='MSL',
                    forecast=[dict(time=(start+timedelta(hours=i)).isoformat(), precipitation_mm=r, sea_level_m=s)
                              for i,(r,s) in enumerate(zip(data['precipitation_mm'], data['sea_level_m']))])

class Handler(BaseHTTPRequestHandler):
    def send_bytes(self, data, mime, status=200):
        self.send_response(status)
        self.send_header('Content-Type', mime)
        self.send_header('Content-Length', str(len(data)))
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Content-Type-Options','nosniff')
        self.end_headers()
        self.wfile.write(data)
    def json(self, data, status=200):
        self.send_bytes(json.dumps(data, ensure_ascii=False, allow_nan=False).encode('utf-8'), 'application/json; charset=utf-8', status)
    def error(self, code, message, status):
        self.json({'error':{'code':code,'message':message}},status)
    def do_GET(self):
        url=urlsplit(self.path)
        if url.path=='/api/forecast':
            mode=parse_qs(url.query,keep_blank_values=True).get('mode',['live'])[0]
            if mode not in ('live','demo'):
                return self.error('INVALID_PARAMETERS','mode deve ser live ou demo.',400)
            try: return self.json(forecast(mode))
            except ForecastUnavailable: return self.error('FORECAST_UNAVAILABLE','Não foi possível obter as previsões.',503)
            except Exception: return self.error('INTERNAL_ERROR','Erro interno.',500)
        if url.path=='/': file=ROOT/'templates'/'index.html'
        elif url.path.startswith('/static/'):
            file=(ROOT/unquote(url.path).lstrip('/')).resolve()
            if not file.is_relative_to(ROOT/'static'): return self.error('NOT_FOUND','Arquivo não encontrado.',404)
        else: return self.error('NOT_FOUND','Rota não encontrada.',404)
        if not file.is_file(): return self.error('NOT_FOUND','Arquivo não encontrado.',404)
        mime=mimetypes.guess_type(str(file))[0] or 'application/octet-stream'
        self.send_bytes(file.read_bytes(),mime+('; charset=utf-8' if mime.startswith('text/') or mime in ('application/javascript','application/json') else ''))
    def do_POST(self):
        if urlsplit(self.path).path!='/api/simulate': return self.error('NOT_FOUND','Rota não encontrada.',404)
        try:
            size=int(self.headers.get('Content-Length','0'))
            if size<=0 or size>256*1024: raise ValueError('Corpo da solicitação inválido ou muito grande.')
            result=simulate(json.loads(self.rfile.read(size)))
            return self.json(result)
        except (ValueError,UnicodeError) as exc: return self.error('INVALID_PARAMETERS',str(exc),400)
        except Exception: return self.error('INTERNAL_ERROR','Erro interno.',500)

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--port',type=int,default=5000);parser.add_argument('--no-browser',action='store_true');args=parser.parse_args()
    server=ThreadingHTTPServer(('127.0.0.1',args.port),Handler)
    url=f'http://127.0.0.1:{server.server_port}/'
    print('Vigia da Mare — servidor Python de reserva:',url,flush=True)
    if not args.no_browser: threading.Timer(.5,lambda:webbrowser.open(url)).start()
    try: server.serve_forever()
    except KeyboardInterrupt: pass
    finally: server.server_close()
