"""HTTP smoke tests for local fallback, independent of Flask."""
import json
import threading
import unittest
from http.server import ThreadingHTTPServer
from urllib.request import urlopen, Request
from urllib.error import HTTPError
from unittest.mock import patch
from simulator import DEFAULTS
from servidor_reserva import Handler, ForecastUnavailable

class ReserveHTTPTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server=ThreadingHTTPServer(('127.0.0.1',0),Handler)
        cls.thread=threading.Thread(target=cls.server.serve_forever,daemon=True)
        cls.thread.start()
        cls.base=f'http://127.0.0.1:{cls.server.server_port}'
    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown();cls.server.server_close();cls.thread.join()
    def call(self,path,body=None):
        req=Request(self.base+path,data=json.dumps(body).encode() if body is not None else None,headers={'Content-Type':'application/json'})
        try:
            with urlopen(req,timeout=10) as r: return r.status,r.read()
        except HTTPError as e: return e.code,e.read()
    def test_index_static_and_private_files(self):
        status,body=self.call('/');self.assertEqual(status,200);self.assertIn(b'Vigia da Mar',body)
        for path in ('/static/css/style.css','/static/js/dashboard.js','/static/js/demo.js'):
            self.assertEqual(self.call(path)[0],200)
        self.assertEqual(self.call('/static/../app.py')[0],404)
    def test_demo_simulation(self):
        status,body=self.call('/api/forecast?mode=demo');self.assertEqual(status,200);f=json.loads(body)
        self.assertEqual(len(f['forecast']),24)
        payload=dict(source=f['source'],sea_level_reference=f['sea_level_reference'],forecast=f['forecast'],parameters=DEFAULTS)
        status,body=self.call('/api/simulate',payload);self.assertEqual(status,200);r=json.loads(body)
        self.assertAlmostEqual(r['reduction_percent'],20.87)
        self.assertAlmostEqual(r['predictive']['pumped_m3'],4406.667)
        for mode in ('reactive','predictive'):
            self.assertAlmostEqual(sum(row[mode+'_pumped_m3'] for row in r['timeline']),r[mode]['pumped_m3'],delta=.03)
    def test_bad_parameters(self):
        self.assertEqual(self.call('/api/simulate',{})[0],400)
        self.assertEqual(self.call('/api/forecast?mode=bad')[0],400)
    @patch('servidor_reserva.forecast',side_effect=ForecastUnavailable())
    def test_live_failure(self,_):
        status,body=self.call('/api/forecast?mode=live');self.assertEqual(status,503)
        self.assertEqual(json.loads(body)['error']['code'],'FORECAST_UNAVAILABLE')

if __name__=='__main__': unittest.main()
