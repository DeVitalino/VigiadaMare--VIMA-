"""Fetch and align hourly forecast data. Never silently replace live data."""
import json
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo
import requests
from simulator import normalize_forecast

ROOT = Path(__file__).resolve().parent
TZ = ZoneInfo('America/Bahia')
REGION = 'Itapagipe'
WEATHER_URL = 'https://api.open-meteo.com/v1/forecast'
MARINE_URL = 'https://marine-api.open-meteo.com/v1/marine'

class ForecastUnavailable(Exception):
    pass


def _get(url, latitude, longitude, variable):
    response = requests.get(url, params=dict(latitude=latitude, longitude=longitude,
                            hourly=variable, timezone='America/Bahia', forecast_days=2), timeout=(4, 8))
    response.raise_for_status()
    data = response.json()
    if data.get('error'):
        raise ValueError(data.get('reason', 'API error'))
    hourly = data['hourly']
    times, values = hourly['time'], hourly[variable]
    if len(times) != len(values):
        raise ValueError('Série temporal inconsistente.')
    result = {}
    for t, value in zip(times, values):
        dt = datetime.fromisoformat(t)
        dt = dt.replace(tzinfo=TZ) if dt.tzinfo is None else dt.astimezone(TZ)
        result[dt] = value
    return result


def forecast(mode='live', now=None):
    now = (now or datetime.now(TZ)).astimezone(TZ)
    # Each timestamp marks the END of the preceding precipitation interval.
    start = now.replace(minute=0, second=0, microsecond=0) + timedelta(hours=1)
    times = [start + timedelta(hours=i) for i in range(24)]
    try:
        if mode == 'demo':
            data = json.loads((ROOT/'data'/'demo.json').read_text(encoding='utf-8'))
            rain, sea = data['precipitation_mm'], data['sea_level_m']
            rows = [dict(time=t.isoformat(), precipitation_mm=rain[i], sea_level_m=sea[i]) for i,t in enumerate(times)]
        elif mode == 'live':
            # Coordinates are approximate: inland rain point and marine point.
            with ThreadPoolExecutor(max_workers=2) as pool:
                r = pool.submit(_get, WEATHER_URL, -12.93, -38.50, 'precipitation')
                s = pool.submit(_get, MARINE_URL, -12.94, -38.53, 'sea_level_height_msl')
                rain, sea = r.result(), s.result()
            rows = [dict(time=t.isoformat(), precipitation_mm=rain[t], sea_level_m=sea[t]) for t in times]
        else:
            raise ValueError('mode deve ser live ou demo.')
        rows = normalize_forecast(rows)
    except (requests.RequestException, KeyError, IndexError, TypeError, ValueError, OSError) as exc:
        raise ForecastUnavailable('Não foi possível obter uma série completa de previsões.') from exc
    return dict(source=mode, region=REGION, timezone='America/Bahia',
                updated_at=datetime.now(TZ).isoformat(timespec='seconds'),
                sea_level_reference='MSL', forecast=rows)
