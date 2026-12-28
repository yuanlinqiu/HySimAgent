"""Bind an independent observed station to a verified MERIT unit and its upstream domain."""
from __future__ import annotations

import math
import json
from pathlib import Path

import numpy as np
import pyogrio
from pyogrio.raw import read
from pyproj import CRS
import shapely
from shapely.geometry import Point, box, mapping

from .custom_snap_raster import load_study_window
from .custom_snapping import _source_pixels
from .custom_station import check_custom_station, load_custom_station_config
from .grdc_spatial import OFFSETS
from .merit_input_prep import assemble_vectors, integers, vector_records
from .station_csv import read_station_csv
from .utils import BuildError, _sha256, write_json


SELECTION_IMPLEMENTATION_FILES = (
    'custom_merit.py', 'merit_input_prep.py', 'basin_inputs.py',
    'custom_station.py', 'custom_observations.py', 'station_csv.py',
    'custom_snapping.py', 'custom_snap_raster.py',
    'grdc_spatial.py', 'config.py', 'utils.py',
)


def _implementation_fingerprints():
    """Include the code that actually resolves paths, parses data and selects pixels."""
    return {name: _sha256(Path(__file__).with_name(name)) for name in SELECTION_IMPLEMENTATION_FILES}


def _require(condition, message):
    if not condition:
        raise BuildError(message)


def validate_station_entry(config_path):
    """The MERIT station entry requires its own daily CSV and positive reported area."""
    request = load_custom_station_config(Path(config_path))
    _require(len(request['station']['station_id']) <= 173,
             'Custom MERIT station.id must contain at most 173 characters for its routing case identity')
    area = request['station']['drainage_area_km2']
    _require(area is not None and math.isfinite(area) and area > 0,
             'Custom MERIT station requires positive station.drainage_area_km2')
    observations = request['observations']
    _require(observations is not None and observations['format'] == 'csv_ymd',
             'Custom MERIT station requires its own observations with format=csv_ymd '
             'and columns year,month,day,discharge_m3_s')
    records, _ = read_station_csv(observations['path'])
    _require(any(record['value'] is not None for record in records.values()),
             'Custom MERIT station CSV requires at least one valid daily discharge')
    return request


def _vector_fingerprints(sources):
    paths = set()
    for pair in sources['partitions']:
        for key in ('rivers', 'catchments'):
            path = Path(pair[key]).expanduser().resolve()
            _require(path.is_file(), f'Missing registered MERIT vector: {path}')
            paths.add(path)
            if path.suffix.lower() == '.shp':
                paths.update(path.with_suffix(suffix) for suffix in ('.dbf', '.shx', '.prj', '.cpg')
                             if path.with_suffix(suffix).is_file())
    result = []
    for path in sorted(paths):
        stat = path.stat()
        item = dict(path=str(path), size_bytes=stat.st_size, mtime_ns=stat.st_mtime_ns)
        if stat.st_size <= 64 * 1024**2:
            item['sha256'] = _sha256(path)
        result.append(item)
    return result


def _river_index(sources, candidates):
    fields = ['COMID', 'NextDownID', 'up1', 'up2', 'up3', 'up4']
    tables = []
    for pair in sources['partitions']:
        fids, _, data, _ = vector_records(pair['rivers'], fields,
                                          missing_crs=sources.get('crs_if_missing'))
        arrays = {key: integers(data[key], key) for key in fields}
        tables.append((pair, fids, arrays))
    ids = np.concatenate([table[2]['COMID'] for table in tables])
    _require(np.all(ids > 0) and np.unique(ids).size == ids.size,
             'Duplicate or invalid registered MERIT COMID')
    # Keep topology in compact arrays, materializing only candidate and adjacent
    # reach records instead of millions of per-feature Python dictionaries.
    wanted, result = set(candidates), {}
    for _ in range(3):
        pending = sorted(wanted - result.keys())
        if not pending:
            break
        for pair, fids, arrays in tables:
            rows = np.flatnonzero(np.isin(arrays['COMID'], pending))
            for row in rows:
                cid = int(arrays['COMID'][row])
                record = dict(path=pair['rivers'], fid=int(fids[row]),
                              **{key: int(value[row]) for key, value in arrays.items()})
                result[cid] = record
        downstream_ids = {result[cid]['NextDownID'] for cid in candidates
                          if cid in result and result[cid]['NextDownID'] > 0}
        wanted.update(downstream_ids)
        for cid in downstream_ids & result.keys():
            wanted.update(result[cid][f'up{i}'] for i in range(1, 5) if result[cid][f'up{i}'] > 0)
    for cid, record in result.items():
        record['_actual_incoming'] = sorted(int(value) for _, _, arrays in tables
            for value in arrays['COMID'][arrays['NextDownID'] == cid])
    return result


def _candidate_units(point, sources, half_pixel):
    """Spatial containment proposes candidates; D8/reach checks decide acceptance."""
    candidates = []
    bounds = point.buffer(half_pixel).bounds
    for pair in sources['partitions']:
        path = pair['catchments']
        _require(len(pyogrio.list_layers(path)) == 1, f'Expected one catchment layer: {path}')
        meta, _, geometries, arrays = read(path, columns=['COMID'], bbox=bounds,
            read_geometry=True, return_fids=True, force_2d=True)
        crs = meta.get('crs') or sources.get('crs_if_missing')
        _require(crs and CRS.from_user_input(crs) == CRS.from_epsg(4326),
                 f'Expected WGS84 catchments: {path}')
        ids = integers(dict(zip(meta['fields'], arrays))['COMID'], 'catchment COMID')
        for cid, raw in zip(ids, geometries):
            polygon = shapely.from_wkb(raw)
            _require(polygon is not None and not polygon.is_empty and
                     polygon.geom_type in ('Polygon', 'MultiPolygon'),
                     f'Invalid candidate catchment geometry for {int(cid)}')
            if polygon.covers(point):
                candidates.append(int(cid))
    _require(len(candidates) == len(set(candidates)), 'Duplicate candidate catchment COMIDs')
    _require(candidates, 'No MERIT catchment contains the accepted native station centre')
    return sorted(candidates)


def _native_index(window, coordinate):
    col, row = ~window['transform'] * coordinate
    row, col = math.floor(row), math.floor(col)
    shape = window['direction'].shape
    _require(0 <= row < shape[0] and 0 <= col < shape[1] and window['valid'][row, col],
             'Reach endpoint or station is outside valid explicit native study bounds')
    return row * shape[1] + col


def _downstream_path(window, start, stop=None):
    direction, valid = window['direction'], window['valid']
    height, width = direction.shape
    result, seen = [], set()
    while True:
        if start in seen:
            return result
        seen.add(start)
        result.append(start)
        if start == stop:
            return result
        row, col = divmod(start, width)
        delta = OFFSETS.get(int(direction[row, col]))
        if delta is None:
            return result
        row, col = row + delta[0], col + delta[1]
        if not (0 <= row < height and 0 <= col < width and valid[row, col]):
            return result
        start = row * width + col


def chain_between_endpoints(window, anchors):
    """Return the continuous native path if precisely one orientation connects."""
    if anchors[0] == anchors[1]:
        return None
    paths = [_downstream_path(window, anchors[side], anchors[1 - side]) for side in (0, 1)]
    if anchors[1] in paths[0] and anchors[0] not in paths[1]:
        return paths[0]
    if anchors[0] in paths[1] and anchors[1] not in paths[0]:
        return paths[1]
    return None


def _reach_chain(cid, index, sources, window, cache):
    if cid in cache:
        return cache[cid]
    _require(cid in index, f'Missing adjacent MERIT COMID {cid}; register its local partition')
    record = index[cid]
    _, geometries, data, _ = vector_records(record['path'], ['COMID'], fids=[record['fid']],
        geometry=True, missing_crs=sources.get('crs_if_missing'))
    _require(len(geometries) == 1 and int(data['COMID'][0]) == cid,
             'MERIT reach identity changed during selection')
    line = shapely.from_wkb(geometries[0])
    _require(line.geom_type == 'LineString' and line.is_valid and not line.is_empty and line.length > 0,
             f'Expected one valid MERIT reach LineString: {cid}')
    anchors = [_native_index(window, coordinate) for coordinate in (line.coords[0], line.coords[-1])]
    _require(anchors[0] != anchors[1], f'MERIT reach {cid} has indistinguishable native endpoints')
    chain = chain_between_endpoints(window, anchors)
    if chain is None:
        raise BuildError(f'MERIT reach {cid} endpoints do not establish an unambiguous native D8 chain')
    cache[cid] = (chain, line)
    return cache[cid]


def _pixel_record(window, index):
    row, col = divmod(int(index), window['direction'].shape[1])
    _require(window['area_valid'][row, col], 'Selected native outlet lacks valid paired upstream area')
    lon, lat = window['transform'] * (col + .5, row + .5)
    return dict(window_pixel=[row, col], longitude=float(lon), latitude=float(lat),
        original_d8_code=int(window['direction'][row, col]),
        upstream_area_km2=float(window['area'][row, col]),
        source_pixels=_source_pixels(window, lon, lat))


def select_station_unit(window, accepted_station, sources):
    """Verify a candidate's reach and its downstream confluence on original D8."""
    point = Point(accepted_station['longitude'], accepted_station['latitude'])
    station_index = _native_index(window, point.coords[0])
    station_actual = _pixel_record(window, station_index)
    _require(abs(station_actual['longitude'] - point.x) <= 1e-10
             and abs(station_actual['latitude'] - point.y) <= 1e-10,
             'Accepted station must identify an exact native pixel centre')
    for key in ('source_pixels', 'original_d8_code', 'upstream_area_km2'):
        _require(station_actual[key] == accepted_station[key], f'Accepted station {key} changed')
    tolerance = math.hypot(window['transform'].a, window['transform'].e) / 2
    candidates = _candidate_units(point, sources, tolerance)
    index, cache = _river_index(sources, candidates), {}
    results, accepted = [], []
    for cid in candidates:
        entry = dict(comid=cid, status='checking')
        try:
            _require(cid in index, f'Candidate COMID {cid} is missing its river record')
            chain, line = _reach_chain(cid, index, sources, window, cache)
            next_id = index[cid]['NextDownID']
            if next_id:
                _require(next_id in index, f'Missing downstream MERIT COMID {next_id}')
                incoming = [index[next_id][f'up{i}'] for i in range(1, 5) if index[next_id][f'up{i}'] > 0]
                actual = index[next_id]['_actual_incoming']
                _require(len(incoming) == len(set(incoming)) and sorted(incoming) == actual and cid in incoming,
                         f'Inconsistent downstream confluence backlinks for COMID {cid}')
                _require(len(incoming) >= 2,
                         f'COMID {cid} ends at a single-branch continuation, not a verified tributary confluence')
                # Only the downstream reach's endpoint is needed. Its distant
                # downstream end may lie outside the explicit basin study window.
                downstream_record = index[next_id]
                _, geom, _, _ = vector_records(downstream_record['path'], ['COMID'],
                    fids=[downstream_record['fid']], geometry=True,
                    missing_crs=sources.get('crs_if_missing'))
                downstream_line = shapely.from_wkb(geom[0])
                _require(downstream_line.geom_type == 'LineString' and downstream_line.is_valid
                         and not downstream_line.is_empty and downstream_line.length > 0,
                         'Invalid downstream MERIT reach')
                junction = chain[-1]
                endpoint_matches = []
                for coordinate in (downstream_line.coords[0], downstream_line.coords[-1]):
                    try:
                        endpoint_matches.append(_native_index(window, coordinate))
                    except BuildError:
                        continue
                _require(junction in endpoint_matches, 'Downstream reach does not share the native confluence pixel')
                tributaries = []
                for other in incoming:
                    if other == cid:
                        continue
                    other_chain, _ = _reach_chain(other, index, sources, window, cache)
                    _require(other_chain[-1] == junction and other_chain[-2] != chain[-2],
                             'MERIT tributaries do not establish distinct incoming native D8 confluence edges')
                    tributaries.append(other)
                outlet = chain[-2]
                rule = 'immediate_original_D8_predecessor_of_verified_next_MERIT_confluence'
                entry.update(next_comid=next_id, confluence=_pixel_record(window, junction),
                             tributary_comids=tributaries)
            else:
                outlet = chain[-1]
                _require(int(window['direction'].ravel()[outlet]) in (0, 255),
                         'Terminal MERIT reach does not end at a native D8 mouth/depression')
                rule = 'terminal_MERIT_reach_native_D8_mouth_or_depression'
            path = _downstream_path(window, station_index, outlet)
            _require(outlet in path, 'Accepted station does not drain to this unit before its downstream confluence')
            before_outlet = path[:path.index(outlet) + 1]
            chain_set = set(chain)
            joins = [pixel for pixel in before_outlet if pixel in chain_set]
            _require(joins, 'Accepted station D8 path never joins the corresponding MERIT reach')
            join = _pixel_record(window, joins[0])
            distance = Point(join['longitude'], join['latitude']).distance(line)
            _require(distance <= tolerance * (1 + 1e-8),
                     'Station D8 join is inconsistent with the MERIT vector reach')
            domain_outlet = _pixel_record(window, outlet)
            domain_outlet['selection_rule'] = rule
            entry.update(status='passed', station_to_outlet_native_steps=path.index(outlet),
                         join=join, reach_native_pixels=len(chain), domain_outlet=domain_outlet)
            accepted.append(entry)
        except BuildError as exc:
            entry.update(status='rejected', reason=str(exc))
        results.append(entry)
    report = dict(method='native_station_containment_then_original_D8_reach_and_confluence_verification',
                  candidates=results, accepted_candidates=len(accepted))
    if len(accepted) != 1:
        error = BuildError('Custom station needs review: expected one D8-verified MERIT unit, '
                           f'found {len(accepted)}; inspect comid_selection candidates')
        error.comid_selection = report
        raise error
    selected = accepted[0]
    report.update(status='selected', comid=selected['comid'])
    return selected['comid'], selected['domain_outlet'], report


def prepare_station_selection(station_config: Path, sources: dict, output_dir: Path) -> dict:
    """Save a new immutable station selection; never modify sources or prior attempts."""
    output_dir = Path(output_dir).expanduser().resolve()
    output_dir.mkdir(parents=True, exist_ok=False)
    path = output_dir / 'manifest.json'
    report = dict(schema_version=1, status='checking', station_source='custom',
                  station_config=str(Path(station_config).expanduser().resolve()))
    write_json(path, report)
    try:
        implementation = _implementation_fingerprints()
        validate_station_entry(station_config)
        before = _vector_fingerprints(sources)
        check = check_custom_station(Path(station_config), output_dir / 'station_check', snap=True)
        report['station_check_manifest'] = str(output_dir / 'station_check' / 'manifest.json')
        _require(check['status'] == 'snapped' and check['snapping']['snapping_ready'],
                 'Custom station snap requires review; inspect station_check/manifest.json')
        _require(check['observations']['coverage']['valid_days'] > 0,
                 'Custom station CSV must provide at least one valid daily discharge')
        request = check['request']
        window = load_study_window(request)
        selected = check['handoff']['snapped_outlet']
        cid, outlet, selection = select_station_unit(window, selected, sources)
        polygon, line, assembly = assemble_vectors(cid, sources)
        _require(box(*request['delineation']['study_bounds']).covers(polygon),
                 'Complete MERIT upstream domain extends outside explicit study_bounds; expand it')
        _require(before == _vector_fingerprints(sources), 'MERIT sources changed during station selection')
        artifacts = {'station_check/manifest.json': _sha256(Path(report['station_check_manifest']))}
        outputs = {'station_check': report['station_check_manifest']}
        for key, name, geometry in (('boundary', 'boundary.geojson', polygon),
                                    ('outlet_reach', 'outlet_reach.geojson', line)):
            destination = output_dir / name
            write_json(destination, dict(type='FeatureCollection', features=[dict(type='Feature',
                properties=dict(COMID=cid), geometry=mapping(geometry))]))
            artifacts[name] = _sha256(destination)
            outputs[key] = str(destination)
        observations = dict(path=request['observations']['path'],
            sha256=check['inputs']['observations']['sha256'], format='csv_ymd',
            day_timezone=request['observations']['day_timezone'])
        _require(_sha256(Path(report['station_config'])) == check['inputs']['configuration']['sha256']
                 and _sha256(Path(observations['path'])) == observations['sha256'],
                 'Custom station configuration or observations changed during spatial selection')
        _require(implementation == _implementation_fingerprints(),
                 'Station selection implementation changed during preparation; create a new attempt')
        report.update(status='selected', station_id=request['station']['station_id'], comid=cid,
            station=request['station'], accepted_station=selected, domain_outlet=outlet,
            resolved_request=request, comid_selection=selection, assembly=assembly,
            observations=observations, artifacts=artifacts, outputs=outputs,
            inputs=dict(station=check['inputs'], merit_basins=before, native_window=window['metadata']),
            implementation=implementation,
            not_evaluated=['full-domain routing build and validation', 'model execution',
                           'observation quality and hydrological accuracy'])
        report['source_files'] = before + [check['inputs']['configuration'], observations]
        for tiles in window['metadata']['layers'].values():
            report['source_files'].extend(dict(path=tile['path'], size_bytes=tile['size_bytes'],
                                              mtime_ns=tile['mtime_ns']) for tile in tiles)
        write_json(path, report)
        return report
    except Exception as exc:
        report.update(status='failed', error=str(exc))
        if hasattr(exc, 'comid_selection'):
            report['status'] = 'needs_review'
            report['comid_selection'] = exc.comid_selection
        write_json(path, report)
        raise


def verify_station_selection(manifest_path: Path) -> dict:
    """Validate a saved selection and its fingerprints without repeating snapping."""
    manifest_path = Path(manifest_path).expanduser().resolve()
    report = json.loads(manifest_path.read_text(encoding='utf-8'))
    _require(report.get('status') == 'selected' and report.get('station_source') == 'custom',
             'Expected an accepted independent custom MERIT selection')
    _require(report.get('station_id') == report.get('station', {}).get('station_id')
             and type(report.get('comid')) is int and report['comid'] > 0,
             'Invalid custom MERIT station/COMID identity')
    _require(isinstance(report.get('implementation'), dict)
             and set(report['implementation']) == set(SELECTION_IMPLEMENTATION_FILES),
             'Station selection implementation fingerprint coverage is incomplete; create a new attempt')
    for name, expected in report['implementation'].items():
        _require(name == Path(name).name and _sha256(Path(__file__).with_name(name)) == expected,
                 f'Station selection implementation changed: {name}; create a new attempt')
    fingerprints = []
    for relative, digest in report['artifacts'].items():
        artifact = (manifest_path.parent / relative).resolve()
        _require(artifact.is_relative_to(manifest_path.parent), 'Station artifact escapes selection directory')
        fingerprints.append(dict(path=str(artifact), sha256=digest))
    fingerprints += report['source_files']
    for fingerprint in fingerprints:
        source = Path(fingerprint['path'])
        _require(source.is_file(), f'Missing station-selection input/artifact: {source}')
        stat = source.stat()
        if 'size_bytes' in fingerprint:
            _require(stat.st_size == fingerprint['size_bytes'] and stat.st_mtime_ns == fingerprint['mtime_ns'],
                     f'Station-selection source fingerprint changed: {source}')
        if 'sha256' in fingerprint:
            _require(_sha256(source) == fingerprint['sha256'],
                     f'Station-selection content changed: {source}')
    return report
