"""Shared station reference-area binding and spatial acceptance checks."""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

from scripts.orchestration.engine_json import read_config_json

from .grdc import GrdcLayer


def _area(value):
    if type(value) in (int, float):
        try:
            if math.isfinite(value) and value > 0:
                return float(value)
        except OverflowError:
            pass
    return None


def _same_coordinate(left, right):
    return (type(left) in (int, float) and -180 <= left <= 180
            and math.isclose(left, right, rel_tol=0, abs_tol=1e-6))


def station_reference(point, spatial_config):
    """Recognize registered area or independently supplied user input while preserving an auditable source."""
    if point is None:
        return dict(kind='none', verified=False, area_km2=None, source=None)
    lon, lat = point['longitude'], point['latitude']
    identity = dict(longitude=lon, latitude=lat)
    if (station_id := point.get('grdc_station_id')):
        catalogue = GrdcLayer(spatial_config.get('grdc_stations'))
        row = catalogue.station(station_id)
        catalogue.binding(station_id, lon, lat)
        properties = row['properties']
        area = properties['area_km2']
        digest = hashlib.sha256(json.dumps(row, sort_keys=True, allow_nan=False).encode()).hexdigest()
        verified = area is not None and not properties.get('metadata_conflict')
        return dict(kind='grdc', verified=verified, area_km2=area, source='GRDC', source_digest=digest,
                    identity=station_id, **identity)

    name = point.get('name', '').strip()
    area = _area(point.get('reference_area_km2'))
    registration = spatial_config.get('station_reference_areas')
    if registration and name:
        path = Path(registration)
        if not path.is_absolute() or not path.is_file():
            raise ValueError('The custom station reference area registration must point to a readable local absolute path.')
        rows = read_config_json(path).get('stations')
        if not isinstance(rows, list):
            raise ValueError('The custom station reference area registration must provide a stations list.')
        matches = [row for row in rows if isinstance(row, dict) and row.get('name') == name
                   and _same_coordinate(row.get('longitude'), lon) and _same_coordinate(row.get('latitude'), lat)]
        if matches:
            if len(matches) != 1:
                raise ValueError('The custom station has multiple matching entries in the reference area catalogue. Check the registration.')
            record = {key: matches[0].get(key) for key in ('name', 'longitude', 'latitude', 'area_km2', 'source')}
            registered = _area(record['area_km2'])
            source = record['source']
            if registered is None or not isinstance(source, str) or not source.strip():
                raise ValueError('The custom station reference area must be positive (km²) and cite an independent source.')
            if area is not None and not math.isclose(area, registered, rel_tol=1e-9, abs_tol=0):
                raise ValueError('The entered reference area differs from the independent area registered for this station. Check it and search again.')
            digest = hashlib.sha256(json.dumps(record, sort_keys=True, allow_nan=False).encode()).hexdigest()
            return dict(kind='custom_registered', verified=True, area_km2=registered, source=source.strip(),
                        identity=name, source_digest=digest, **identity)
    kind = 'custom_unverified' if area is not None else 'none'
    return dict(kind=kind, verified=False, area_km2=area,
                source='user' if area is not None else None, identity=name, **identity)


def spatial_release_status(report):
    release = report.get('spatial_release') or {}
    comparison = report.get('reference_area_comparison') or {}
    status = release.get('status', 'needs_confirmation')
    if status not in ('auto_pass', 'needs_confirmation', 'needs_recheck'):
        raise ValueError('The spatial approval record is invalid. Prepare the spatial evidence again.')
    return 'needs_recheck' if comparison.get('status') == 'warning' else status


def require_spatial_release(report):
    """Both legacy and new reports with unacceptable final area require renewed verification."""
    if spatial_release_status(report) == 'needs_recheck':
        raise ValueError('The spatial evidence must be checked again. Review the reference area or select another reach before rechecking.')
    return report.get('spatial_release') or {}
