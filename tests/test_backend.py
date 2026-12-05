import unittest
from datetime import datetime, timedelta
from unittest.mock import patch
from simulator import DEFAULTS, simulate, _run, normalize_parameters
from weather import forecast, ForecastUnavailable, TZ
try:
    from app import app
except ModuleNotFoundError as exc:
    if exc.name != 'flask':
        raise
    app = None


def payload():
    f = forecast('demo')
    return dict(source=f['source'], sea_level_reference=f['sea_level_reference'],
                forecast=f['forecast'], parameters=DEFAULTS.copy())


class SimulationTests(unittest.TestCase):
    def test_demo_contract_and_reduction(self):
        r = simulate(payload())
        self.assertEqual(set(r), {'source','validated','summary','reactive','predictive','reduction_percent','timeline'})
        self.assertFalse(r['validated'])
        self.assertEqual(len(r['timeline']), 24)
        self.assertGreater(r['reactive']['overflow_m3'], 0)
        self.assertGreater(r['reduction_percent'], 0)
        self.assertLessEqual(r['predictive']['overflow_m3'], r['reactive']['overflow_m3'])
        for mode in ('reactive','predictive'):
            self.assertAlmostEqual(sum(t[mode+'_overflow_m3'] for t in r['timeline']), r[mode]['overflow_m3'], delta=.03)

    def test_mass_conservation(self):
        p = payload(); params = normalize_parameters(p['parameters'])
        for start in (None, 0, 5, 23):
            r = _run(p['forecast'], params, start)
            v = params['initial_volume_m3']
            for row in r['timeline']:
                self.assertAlmostEqual(v + row['incoming'], row['volume']+row['drained']+row['pumped']+row['overflow'], places=7)
                self.assertGreaterEqual(row['volume'], 0)
                self.assertLessEqual(row['volume'], params['storage_capacity_m3'])
                v = row['volume']

    def test_no_water_no_pumping(self):
        p = payload(); p['parameters']['initial_volume_m3'] = 0
        for row in p['forecast']:
            row['precipitation_mm'] = 0
        r = simulate(p)
        self.assertEqual(r['reactive']['pumped_m3'],0)
        self.assertEqual(r['predictive']['pumped_m3'],0)
        self.assertEqual(r['summary']['risk_level'],'low')
        self.assertIsNone(r['summary']['critical_start'])
        self.assertEqual(r['reduction_percent'],0)

    def test_zero_pump(self):
        p = payload(); p['parameters']['pump_capacity_m3h']=0
        r=simulate(p)
        self.assertEqual(r['reactive'], r['predictive'])
        self.assertEqual(r['reduction_percent'],0)

    def test_high_tide_does_not_increase_gravity_drainage(self):
        p = payload(); params=normalize_parameters(p['parameters'])
        low = [dict(row, sea_level_m=-.8) for row in p['forecast']]
        high = [dict(row, sea_level_m=1.0) for row in p['forecast']]
        self.assertGreater(_run(high,params)['overflow_m3'], _run(low,params)['overflow_m3'])

    def test_invalid(self):
        for key,value in [('runoff_coefficient',1.2),('area_m2',-1),('pump_capacity_m3h',float('nan')),('storage_capacity_m3',0)]:
            p=payload(); p['parameters'][key]=value
            with self.assertRaises(ValueError): simulate(p)
        p=payload(); p['forecast'][1]['time']=p['forecast'][0]['time']
        with self.assertRaises(ValueError): simulate(p)
        p=payload(); p['sea_level_reference']='chart_datum'
        with self.assertRaises(ValueError): simulate(p)


class WeatherTests(unittest.TestCase):
    def test_demo_24_hours(self):
        f=forecast('demo', datetime(2026,12,5,23,45,tzinfo=TZ))
        self.assertEqual(f['source'],'demo')
        self.assertEqual(f['forecast'][0]['time'],'2026-12-06T00:00:00-03:00')
        self.assertEqual(f['forecast'][-1]['time'],'2026-12-06T23:00:00-03:00')

    @patch('weather._get')
    def test_live_alignment(self, get):
        now=datetime(2026,12,5,23,45,tzinfo=TZ)
        times=[now.replace(hour=0,minute=0)+timedelta(hours=i) for i in range(48)]
        get.side_effect=lambda url, lat, lon, var: {t: (5 if var=='precipitation' else -.2) for t in times}
        f=forecast('live',now)
        self.assertEqual(f['source'],'live')
        self.assertEqual(len(f['forecast']),24)
        self.assertEqual(f['forecast'][0]['sea_level_m'],-.2)
        self.assertEqual(f['forecast'][0]['precipitation_mm'],5)

    @patch('weather._get', return_value={})
    def test_no_silent_fallback(self, _):
        with self.assertRaises(ForecastUnavailable): forecast('live')


@unittest.skipIf(app is None, 'Flask não instalado neste ambiente')
class HTTPTests(unittest.TestCase):
    def setUp(self): self.client=app.test_client()
    def test_root(self): self.assertEqual(self.client.get('/').status_code,200)
    def test_forecast_and_simulate(self):
        response=self.client.get('/api/forecast?mode=demo')
        self.assertEqual(response.status_code,200)
        f=response.get_json()
        p=dict(source=f['source'],sea_level_reference=f['sea_level_reference'],forecast=f['forecast'],parameters=DEFAULTS)
        response=self.client.post('/api/simulate',json=p)
        self.assertEqual(response.status_code,200)
        self.assertEqual(response.get_json()['source'],'demo')
    def test_bad_request(self):
        self.assertEqual(self.client.post('/api/simulate',json={}).status_code,400)
        self.assertEqual(self.client.get('/api/forecast?mode=invalid').status_code,400)
    @patch('app.forecast',side_effect=ForecastUnavailable())
    def test_unavailable(self,_):
        response=self.client.get('/api/forecast?mode=live')
        self.assertEqual(response.status_code,503)
        self.assertEqual(response.get_json()['error']['code'],'FORECAST_UNAVAILABLE')


if __name__=='__main__': unittest.main()
