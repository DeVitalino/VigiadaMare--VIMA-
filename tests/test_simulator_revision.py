"""Regression checks for predictive-window refinement (stdlib only)."""
import copy
import json
import math
import random
import unittest
from pathlib import Path
from datetime import datetime, timedelta, timezone

from simulator import DEFAULTS, _run, normalize_forecast, normalize_parameters, simulate

ROOT = Path(__file__).resolve().parents[1]


def demo():
    return json.loads((ROOT / 'data' / 'simulation_request.json').read_text(encoding='utf-8'))


def score(result):
    return (round(result['overflow_m3'], 6), round(result['pumped_m3'], 6))


class SimulatorRevisionTests(unittest.TestCase):
    def test_demo_regression_and_less_pumping(self):
        result = simulate(demo())
        self.assertAlmostEqual(result['reactive']['overflow_m3'], 5063.333, places=3)
        self.assertAlmostEqual(result['predictive']['overflow_m3'], 4006.667, places=3)
        self.assertAlmostEqual(result['predictive']['pumped_m3'], 4406.667, places=3)
        self.assertAlmostEqual(result['reduction_percent'], 20.87, places=2)
        self.assertFalse(result['validated'])

    def test_schema_matches_original_contract(self):
        result = simulate(demo())
        self.assertEqual(set(result), {'source', 'validated', 'summary', 'reactive', 'predictive', 'reduction_percent', 'timeline'})
        self.assertEqual(set(result['summary']), {'risk_level','peak_precipitation_mm','peak_sea_level_m','critical_start','critical_end'})
        for mode in ('reactive', 'predictive'):
            self.assertEqual(set(result[mode]), {'overflow_m3','pumped_m3','peak_volume_m3'})
        self.assertEqual(len(result['timeline']), 24)
        for row in result['timeline']:
            self.assertEqual(set(row), {'time','precipitation_mm','sea_level_m','reactive_volume_m3','predictive_volume_m3','reactive_overflow_m3','predictive_overflow_m3','risk_level','reactive_pumped_m3','predictive_pumped_m3'})

    def test_mass_conservation_for_finite_windows(self):
        d = demo(); rows = normalize_forecast(d['forecast']); p = normalize_parameters(d['parameters'])
        for start, end in [(None,None),(0,1),(1,6),(4,9),(0,24),(23,24)]:
            with self.subTest(start=start,end=end):
                last = p['initial_volume_m3']
                for row in _run(rows,p,start,end)['timeline']:
                    self.assertAlmostEqual(last+row['incoming'], row['volume']+row['drained']+row['pumped']+row['overflow'], places=7)
                    self.assertGreaterEqual(row['volume'],0)
                    self.assertLessEqual(row['volume'],p['storage_capacity_m3'])
                    self.assertLessEqual(row['pumped'],p['pump_capacity_m3h']+1e-8)
                    self.assertLessEqual(row['drained'],p['drainage_capacity_m3h']+1e-8)
                    last = row['volume']

    def test_random_scenarios_no_worse_than_original(self):
        rng = random.Random(20261205)
        for i in range(30):
            with self.subTest(scenario=i):
                d=demo(); d['parameters']['pump_capacity_m3h']=rng.choice([0,300,600,1200,2500]); d['parameters']['initial_volume_m3']=rng.randrange(4001)
                for row in d['forecast']:
                    row['precipitation_mm']=rng.choice([0,0,2,15,40,80]); row['sea_level_m']=rng.uniform(-1,1.2)
                p=normalize_parameters(d['parameters']); rows=normalize_forecast(d['forecast'])
                base=_run(rows,p)
                old=base
                if base['overflow_m3']>1e-8:
                    old=min([base]+[_run(rows,p,start) for start in range(len(rows))],key=score)
                result=simulate(d); pred=result['predictive']; r=result['reactive']
                self.assertLessEqual(pred['overflow_m3'],r['overflow_m3']+.001)
                self.assertLessEqual(pred['overflow_m3'],old['overflow_m3']+.001)
                if abs(pred['overflow_m3']-old['overflow_m3'])<=.001:
                    self.assertLessEqual(pred['pumped_m3'],old['pumped_m3']+.001)
                self.assertTrue(math.isfinite(pred['pumped_m3']))
                self.assertGreaterEqual(result['reduction_percent'],0)
                self.assertLessEqual(result['reduction_percent'],100)

    def test_dry_and_zero_pump(self):
        d=demo(); d['parameters']['initial_volume_m3']=0
        for row in d['forecast']: row['precipitation_mm']=0
        r=simulate(d)
        self.assertEqual(r['reactive']['pumped_m3'],0)
        self.assertEqual(r['predictive']['pumped_m3'],0)
        self.assertEqual(r['summary']['risk_level'],'low')
        d=demo(); d['parameters']['pump_capacity_m3h']=0
        r=simulate(d); self.assertEqual(r['predictive'],r['reactive'])

    def test_one_hour_extreme_values(self):
        d=demo(); d['forecast']=d['forecast'][:1]
        d['forecast'][0].update(precipitation_mm=1000,sea_level_m=20)
        d['parameters'].update(area_m2=1e9,storage_capacity_m3=1e9,initial_volume_m3=0,runoff_coefficient=1)
        result=simulate(d)
        self.assertEqual(len(result['timeline']),1)
        self.assertTrue(math.isfinite(result['reactive']['overflow_m3']))
        self.assertLessEqual(result['reactive']['peak_volume_m3'],1e9)

    def test_bad_numeric_inputs_are_value_errors(self):
        for value in (10**400, -10**400, float('nan'), float('inf'), True, '600', None):
            with self.subTest(value=str(value)[:25]):
                d=demo(); d['parameters']['pump_capacity_m3h']=value
                with self.assertRaises(ValueError): simulate(d)

    def test_no_forecasted_overflow_keeps_reactive(self):
        d=demo(); d['forecast']=d['forecast'][:2]
        for row in d['forecast']: row['precipitation_mm']=0
        r=simulate(d)
        self.assertEqual(r['reactive'],r['predictive'])
        self.assertEqual(r['reduction_percent'],0)

if __name__ == '__main__': unittest.main()
