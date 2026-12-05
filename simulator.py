"""Experimental single-basin water balance; NOT a validated flood forecast."""
import math
from datetime import datetime, timedelta

DEFAULTS = dict(area_m2=100000, runoff_coefficient=0.8,
                storage_capacity_m3=4000, drainage_capacity_m3h=2400,
                pump_capacity_m3h=600, initial_volume_m3=1200)
# Hypothetical levels relative to the same MSL datum as the marine input.
BOTTOM_MSL_M = -0.4
STORAGE_DEPTH_M = 1.0
SUBSTEPS = 12
RISK = ('low', 'moderate', 'high', 'critical')


def number(value, name, low, high):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f'{name}: deve ser um número.')
    if not low <= value <= high or not math.isfinite(value):
        raise ValueError(f'{name}: valor fora do intervalo permitido ({low} a {high}).')
    return float(value)


def parse_time(value):
    if not isinstance(value, str):
        raise ValueError('time deve ser uma data ISO 8601 com fuso horário.')
    try:
        dt = datetime.fromisoformat(value.replace('Z', '+00:00'))
    except ValueError as exc:
        raise ValueError('time inválido.') from exc
    if dt.utcoffset() is None or dt.minute or dt.second or dt.microsecond:
        raise ValueError('time deve representar uma hora inteira, com fuso horário.')
    return dt


def normalize_forecast(rows):
    if not isinstance(rows, list) or not 1 <= len(rows) <= 24:
        raise ValueError('forecast deve conter de 1 a 24 registros horários.')
    clean = []
    previous = None
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError('Cada registro de forecast deve ser um objeto.')
        dt = parse_time(row.get('time'))
        if previous is not None and dt - previous != timedelta(hours=1):
            raise ValueError('forecast deve estar ordenado, com intervalos de uma hora.')
        previous = dt
        clean.append(dict(time=row['time'],
                          precipitation_mm=number(row.get('precipitation_mm'), 'precipitation_mm', 0, 1000),
                          sea_level_m=number(row.get('sea_level_m'), 'sea_level_m', -20, 20)))
    return clean


def normalize_parameters(p):
    if not isinstance(p, dict):
        raise ValueError('parameters deve ser um objeto.')
    limits = dict(area_m2=(1, 1e9), runoff_coefficient=(0, 1),
                  storage_capacity_m3=(1, 1e9), drainage_capacity_m3h=(0, 1e9),
                  pump_capacity_m3h=(0, 1e9), initial_volume_m3=(0, 1e9))
    result = {k: number(p.get(k), k, *limits[k]) for k in DEFAULTS}
    if result['initial_volume_m3'] > result['storage_capacity_m3']:
        raise ValueError('initial_volume_m3 não pode exceder a capacidade.')
    return result


def _run(rows, p, early_start=None, early_end=None):
    """Reactive baseline; optionally allow earlier pumping in [start, end).
    If end is None the authorization remains until the end of the forecast.
    5-min substeps. Rain is uniformly distributed inside each forecast hour.
    Natural drainage is a toy head-dependent approximation, no reverse flow.
    Pump discharge assumed independent of tide; retains 5% storage when pumping.
    """
    cap = p['storage_capacity_m3']; v = p['initial_volume_m3']
    total_spill = total_pumped = 0.0
    peak = v
    timeline = []
    for i, row in enumerate(rows):
        incoming = row['precipitation_mm'] * p['area_m2'] * p['runoff_coefficient'] / 1000
        sea_prev = rows[i-1]['sea_level_m'] if i else row['sea_level_m']
        spill = pumped = drained = 0.0
        hour_peak = v
        for j in range(SUBSTEPS):
            # Approximate sea level at midpoint of the substep.
            sea = sea_prev + (row['sea_level_m'] - sea_prev) * (j+0.5)/SUBSTEPS
            available = v + incoming/SUBSTEPS
            head = BOTTOM_MSL_M + STORAGE_DEPTH_M * min(1, available/cap) - sea
            natural_rate = p['drainage_capacity_m3h'] * min(1, math.sqrt(max(0, head)/1.0))
            natural = min(available, natural_rate/SUBSTEPS)
            available -= natural
            early_active = early_start is not None and i >= early_start and (early_end is None or i < early_end)
            active = available >= 0.55*cap or early_active
            pump = min(p['pump_capacity_m3h']/SUBSTEPS, max(0, available-0.05*cap)) if active else 0.0
            available -= pump
            extra = max(0, available-cap)
            v = min(cap, available)
            drained += natural; pumped += pump; spill += extra
            hour_peak = max(hour_peak, v)
        total_spill += spill; total_pumped += pumped; peak = max(peak, hour_peak)
        risk = 'critical' if spill > 1e-8 or hour_peak/cap >= 1 else ('high' if hour_peak/cap >= .85 else ('moderate' if hour_peak/cap >= .55 else 'low'))
        timeline.append(dict(volume=v, overflow=spill, pumped=pumped, drained=drained, incoming=incoming, risk=risk))
    return dict(overflow_m3=total_spill, pumped_m3=total_pumped, peak_volume_m3=peak, timeline=timeline)


def simulate(payload):
    if not isinstance(payload, dict):
        raise ValueError('O corpo da solicitação deve ser um objeto JSON.')
    source = payload.get('source')
    if source not in ('live', 'demo'):
        raise ValueError('source deve ser live ou demo.')
    if payload.get('sea_level_reference') != 'MSL':
        raise ValueError('sea_level_reference deve ser MSL.')
    p = normalize_parameters(payload.get('parameters'))
    rows = normalize_forecast(payload.get('forecast'))
    reactive = _run(rows, p)
    predictive = reactive
    # Search all contiguous hourly windows of early pumping, retaining the
    # reactive baseline as an option. The reactive threshold still applies
    # outside the window. Minimize overflow, then pumped volume (not energy).
    if reactive['overflow_m3'] > 1e-8 and p['pump_capacity_m3h'] > 0:
        def score(r):
            return (round(r['overflow_m3'], 6), round(r['pumped_m3'], 6))
        best_score = score(predictive)
        for start in range(len(rows)):
            for end in range(start+1, len(rows)+1):
                candidate = _run(rows, p, start, end)
                candidate_score = score(candidate)
                if candidate_score < best_score:
                    predictive, best_score = candidate, candidate_score
    timeline = []
    for row, a, b in zip(rows, reactive['timeline'], predictive['timeline']):
        timeline.append(dict(**row, reactive_volume_m3=round(a['volume'], 3),
                             predictive_volume_m3=round(b['volume'], 3),
                             reactive_overflow_m3=round(a['overflow'], 3),
                             predictive_overflow_m3=round(b['overflow'], 3),
                             reactive_pumped_m3=round(a['pumped'], 3),
                             predictive_pumped_m3=round(b['pumped'], 3), risk_level=a['risk']))
    windows = [x['time'] for x in timeline if x['risk_level'] in ('high', 'critical')]
    def totals(r):
        return {k: round(r[k], 3) for k in ('overflow_m3', 'pumped_m3', 'peak_volume_m3')}
    reduction = 100*(1-predictive['overflow_m3']/reactive['overflow_m3']) if reactive['overflow_m3'] > 1e-8 else 0.0
    return dict(source=source, validated=False,
                summary=dict(risk_level=max((r['risk_level'] for r in timeline), key=RISK.index),
                             peak_precipitation_mm=max(r['precipitation_mm'] for r in rows),
                             peak_sea_level_m=max(r['sea_level_m'] for r in rows),
                             critical_start=windows[0] if windows else None,
                             critical_end=windows[-1] if windows else None),
                reactive=totals(reactive), predictive=totals(predictive),
                reduction_percent=round(max(0, min(100, reduction)), 2), timeline=timeline)
