"""GRDC catalogue map and on-demand summaries of explicitly registered observations."""
import csv
from functools import lru_cache
import math
from pathlib import Path
import re
import threading


@lru_cache(maxsize=128)
def _observation_summary(path, size, mtime, station_id):
    from rvic_route_prep.grdc_temporal import read_daily
    records, _ = read_daily(path, station_id)
    valid_days = [day for day, row in records.items() if row['value'] is not None]
    if not records:
        return dict(status='unavailable', start=None, end=None, total=0, valid=0,
                    fraction=None, detail='The local daily discharge file contains no dated records.')
    start, end = min(records), max(records)
    total = (end-start).days + 1
    return dict(status='ready' if valid_days else 'unavailable', start=str(start), end=str(end),
        total=total, valid=len(valid_days), fraction=len(valid_days)/total,
        valid_start=str(min(valid_days)) if valid_days else None,
        valid_end=str(max(valid_days)) if valid_days else None,
        detail="Coverage uses the complete calendar between the file's start and end dates; missing observations are not filled with zeros.")


class GrdcLayer:
    def __init__(self, path=None):
        self.path = Path(path) if path else None
        self.stamp, self.rows = None, []
        self.lock = threading.Lock()

    def station(self, station_id):
        if not isinstance(station_id, str) or not re.fullmatch(r'[0-9]{1,12}', station_id):
            raise ValueError('Enter a valid GRDC station ID.')
        matches = [row for row in self.load() if row['properties']['grdc_no'] == station_id]
        if len(matches) != 1:
            raise ValueError('The GRDC station ID must match exactly one local catalogue entry.')
        return matches[0]

    def binding(self, station_id, longitude, latitude):
        lon, lat = self.station(station_id)['geometry']['coordinates']
        if not (math.isclose(longitude, lon, rel_tol=0, abs_tol=1e-6)
                and math.isclose(latitude, lat, rel_tol=0, abs_tol=1e-6)):
            raise ValueError('The selected coordinates differ from the GRDC catalogue. Select the station again.')
        return station_id

    def registered_area(self, station_id):
        """Return current catalogue area for display without blocking saved records."""
        if not isinstance(station_id, str) or not re.fullmatch(r'[0-9]{1,12}', station_id):
            return None
        try:
            matches = [row for row in self.load() if row['properties']['grdc_no'] == station_id]
        except (OSError, ValueError, KeyError, csv.Error):
            return None
        return matches[0]['properties']['area_km2'] if len(matches) == 1 else None

    def observations(self, station_id):
        if not isinstance(station_id, str) or not re.fullmatch(r'[0-9]{1,12}', station_id):
            raise ValueError('Enter a valid GRDC station ID.')
        from backend.calibration_support import grdc_source, _regular_source
        try:
            path, _, _, _ = grdc_source({'grdc_station_id': station_id}, {'grdc_stations': str(self.path)})
            path = _regular_source(path)
            before = path.stat()
            result = _observation_summary(str(path), before.st_size, before.st_mtime_ns, station_id)
            after = path.stat()
            if (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns):
                raise ValueError('The observation file has just changed. Open the station again.')
            return dict(result, station_id=station_id)
        except (OSError, ValueError, RuntimeError) as error:
            return dict(status='unavailable', station_id=station_id, start=None, end=None,
                        total=0, valid=0, fraction=None,
                        detail='The local discharge file cannot be read. Check the data registration and access permissions.' if isinstance(error, OSError) else str(error))

    def load(self):
        if not self.path or not self.path.is_file():
            raise ValueError('The local GRDC station catalogue has not been registered.')
        with self.lock:
            stat = self.path.stat()
            stamp = (stat.st_mtime_ns, stat.st_size)
            if self.stamp == stamp:
                return self.rows
            rows = []
            with self.path.open(encoding='utf-8-sig', newline='') as stream:
                for row in csv.DictReader(stream):
                    try:
                        lon, lat = float(row['longitude']), float(row['latitude'])
                    except (ValueError, KeyError, TypeError):
                        continue
                    try:
                        area = float(row['catchment_area_km2'])
                    except (ValueError, KeyError, TypeError):
                        area = None
                    if not (-180 <= lon <= 180 and -85 <= lat <= 85):
                        continue
                    properties = dict(grdc_no=row['grdc_no'], name=row['station_name'], river=row['river_name'],
                                      country=row['country'], area_km2=area if area is not None and math.isfinite(area) and area > 0 else None)
                    if (row.get('metadata_conflict') or '').strip().lower() not in ('', '0', 'false'):
                        properties['metadata_conflict'] = True
                    rows.append(dict(type='Feature', geometry=dict(type='Point', coordinates=[lon, lat]),
                                     properties=properties))
            self.rows, self.stamp = rows, stamp
            return rows

    def viewport(self, bounds, zoom):
        w, s, e, n = bounds
        rows = [f for f in self.load() if w <= f['geometry']['coordinates'][0] <= e
                and s <= f['geometry']['coordinates'][1] <= n]
        if zoom < 6:
            size = 360 / (2 ** zoom * 8)
            groups = {}
            for f in rows:
                lon, lat = f['geometry']['coordinates']
                groups.setdefault((int((lon + 180) / size), int((lat + 90) / size)), []).append(f)
            features = []
            for group in groups.values():
                if len(group) == 1:
                    features.append(group[0])
                    continue
                coords = [f['geometry']['coordinates'] for f in group]
                features.append(dict(type='Feature', geometry=dict(type='Point', coordinates=[
                    sum(p[0] for p in coords) / len(coords), sum(p[1] for p in coords) / len(coords)]),
                    properties=dict(count=len(group), cluster=True)))
        else:
            features = rows
        return dict(type='FeatureCollection', features=features)
