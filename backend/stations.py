"""MERIT unit modeling domains with independently accepted station outlets."""
from __future__ import annotations

import configparser
from decimal import Decimal
import hashlib
import json
import math
from pathlib import Path
import re
import time
import uuid

from backend.merit import QueryError
from backend.workbench_registration import load_routing_settings


DEFAULTS = dict(snap_radius_m=5000, minimum_channel_area_km2=1)
SNAP_AREA_RELATIVE_ERROR = .1
REFERENCE_AREA_WARNING_THRESHOLD = .1
AREA_REVIEW_MESSAGE = 'The station drainage area difference exceeds the review threshold. Check the reference area or select another MERIT reach and delineate again.'


def check_snap_distance(distance_m, radius_m, message):
    if distance_m > radius_m + .01:
        raise QueryError(f'{message} Actual displacement {distance_m:.2f} m; configured limit {radius_m:g} m.')


class NativeOutletReviewRequired(QueryError):
    def __init__(self, reason, message, *, parent, manifest=None, checked=None, report=None):
        super().__init__(message)
        self.reason, self.parent, self.manifest = reason, parent, manifest
        self.checked, self.report = checked or {}, report


def extraction_modes(point, extraction_mode='merit', outlet_mode=None):
    """Keep geometry choice independent from the flow sampling location."""
    outlet_mode = ('point' if point is not None else 'reach') if outlet_mode is None else outlet_mode
    if extraction_mode not in ('merit', 'd8') or outlet_mode not in ('point', 'reach'):
        raise QueryError('The delineation method or routing outlet is invalid.')
    if (point is not None) != (outlet_mode == 'point'):
        raise QueryError('Enter station coordinates for a selected point. Omit station parameters for a reach outlet.')
    return extraction_mode, outlet_mode


def selection(value):
    """Accept coordinates and scalar settings, never client-provided paths/outlets."""
    required = {'longitude', 'latitude', 'name', *DEFAULTS}
    if not isinstance(value, dict) or not required <= set(value) or set(value)-required-{'grdc_station_id', 'reference_area_km2'}:
        raise QueryError('Some custom station parameters are missing.')
    result = {}
    for key, low, high in (('longitude', -180, 180), ('latitude', -85, 85),
                           ('snap_radius_m', 1, 5000), ('minimum_channel_area_km2', .001, 1e8)):
        number = value[key]
        if isinstance(number, bool) or not isinstance(number, (int, float)) or not math.isfinite(number) or not low <= number <= high:
            raise QueryError('Invalid custom station parameters: ' + key)
        result[key] = float(number)
    name = value['name']
    if not isinstance(name, str) or len(name.strip()) > 80 or any(c in name for c in '\r\n\0'):
        raise QueryError('Enter a station name on one line, up to 80 characters.')
    result['name'] = name.strip()
    if 'grdc_station_id' in value:
        station_id = value['grdc_station_id']
        if not isinstance(station_id, str) or not re.fullmatch(r'[0-9]{1,12}', station_id):
            raise QueryError('Enter a valid GRDC station ID.')
        result['grdc_station_id'] = station_id
    if 'reference_area_km2' in value and 'grdc_station_id' not in result:
        number = value['reference_area_km2']
        if isinstance(number, bool) or not isinstance(number, (int, float)):
            raise QueryError('Enter a finite reference upstream area greater than zero in km², or leave it blank.')
        try:
            area = float(number)
        except (ValueError, OverflowError):
            raise QueryError('Enter a finite reference upstream area greater than zero in km².') from None
        if not math.isfinite(area) or area <= 0:
            raise QueryError('Enter a finite reference upstream area greater than zero in km².')
        result['reference_area_km2'] = area
    return result


def reference_area_comparison(reference, delineated):
    """Compare the finished native footprint separately from the snap area gate."""
    # Decimal text avoids flagging 1.1 versus 1 as greater than exactly 10%.
    difference = abs(Decimal(str(delineated)) - Decimal(str(reference))) / Decimal(str(reference))
    fraction = float(difference)
    result = dict(reference_area_km2=reference, delineated_area_km2=delineated,
                  relative_difference=fraction if math.isfinite(fraction) else None,
                  warning_threshold=REFERENCE_AREA_WARNING_THRESHOLD,
                  status='warning' if difference > Decimal(str(REFERENCE_AREA_WARNING_THRESHOLD)) else 'consistent')
    if not math.isfinite(fraction):
        result['relative_difference_overflow'] = True
    return result


def grdc_area_report(report, registered_area):
    """Enrich a response copy while preserving saved station identity and artifacts."""
    result = dict(report, grdc_registered_area_km2=registered_area)
    result.pop('reference_area_comparison', None)
    # Historic point records used the station footprint as their primary polygon.
    # New records keep the complete MERIT parent and the station area separately.
    delineated = report.get('station_area_km2', report.get('polygon_area_km2'))
    if (registered_area is not None and isinstance(delineated, (int, float))
            and not isinstance(delineated, bool) and math.isfinite(delineated) and delineated > 0):
        result['reference_area_comparison'] = dict(reference_area_comparison(registered_area, delineated), source='grdc')
    return result


def write_ini(path, sections):
    cp = configparser.ConfigParser(interpolation=None)
    cp.read_dict({s: {k: str(v) for k, v in fields.items()} for s, fields in sections.items()})
    with Path(path).open('x', encoding='utf-8') as stream:
        cp.write(stream)


def manifest_identity(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def model_domain_identity(parent, comid, attempt):
    """Seal the exact selected MERIT parent independently of the point footprint."""
    from shapely.geometry import shape

    report = parent['report']
    if report.get('comid') != comid or comid not in report.get('upstream_comids', []):
        raise QueryError('Delineation stopped because the MERIT modelling basin does not match the selected reach.')
    domain = dict(kind='merit_unit_upstream', comid=comid)
    evidence = dict(domain, upstream_comids=list(report['upstream_comids']))
    if report.get('source_fingerprint'):
        evidence['source_fingerprint'] = report['source_fingerprint']
    for name, value in (('geometry', parent['exact']), ('reach', parent['reach'])):
        features = value.get('features', [])
        if len(features) != 1 or features[0].get('properties', {}).get('COMID') != comid:
            raise QueryError('The MERIT modelling basin lacks a complete geometry identifier for the selected reach.')
        geometry = shape(features[0]['geometry'])
        permitted = ('Polygon', 'MultiPolygon') if name == 'geometry' else ('LineString',)
        if geometry.geom_type not in permitted or geometry.is_empty or not geometry.is_valid:
            raise QueryError('The geometry of the MERIT modelling basin or selected reach is invalid.')
        if name == 'geometry':
            value = dict(value, model_domain=evidence)
        path = attempt / ('model-domain.geojson' if name == 'geometry' else 'model-reach.geojson')
        path.write_text(json.dumps(value, ensure_ascii=False, allow_nan=False), encoding='utf-8')
        domain[name] = str(path)
        domain[name + '_sha256'] = manifest_identity(path)
    return domain


def validate_model_domain(station, manifest):
    """Verify only the new contract; legacy D8 records retain their original scope."""
    from shapely.geometry import Point, shape

    domain = station.get('model_domain')
    if domain is None:
        return
    comid = domain.get('comid')
    if domain.get('kind') != 'merit_unit_upstream' or type(comid) is not int:
        raise QueryError('The MERIT modelling basin ID is invalid. Delineate it again.')
    attempt = Path(manifest).resolve().parent.parent
    for name, filename in (('geometry', 'model-domain.geojson'), ('reach', 'model-reach.geojson')):
        path = Path(domain.get(name, '')).resolve()
        if path.parent != attempt or path.name != filename:
            raise QueryError('The MERIT modelling basin belongs to a different station extraction.')
        if manifest_identity(path) != domain.get(name + '_sha256'):
            raise QueryError('The MERIT modelling basin outputs have changed. Delineate the basin again.')
        value = json.loads(path.read_text())
        features = value.get('features', [])
        if len(features) != 1 or features[0].get('properties', {}).get('COMID') != comid:
            raise QueryError('The MERIT modelling basin does not match the selected reach. Delineate it again.')
        if name == 'geometry':
            evidence = value.get('model_domain', {})
            if (evidence.get('kind') != domain['kind'] or evidence.get('comid') != comid
                    or comid not in evidence.get('upstream_comids', [])):
                raise QueryError('The upstream catchment records do not match the selected reach. Delineate the basin again.')
            outlet = station['outlet']
            if not shape(features[0]['geometry']).covers(Point(outlet['longitude'], outlet['latitude'])):
                raise QueryError('The final native-grid outlet lies outside the selected MERIT modelling basin. Review the candidate reaches.')


def snap_failure_message(checked):
    spatial = checked.get('snapping', {})
    if spatial.get('detail'):
        return f"{spatial['detail']} Review the selected reach or native data."
    reasons = spatial.get('review_reasons') or [spatial.get('reason')]
    labels = {
        'no_channel_pixel_on_selected_reach': 'The selected MERIT reach has no acceptable native outlet within the original station radius',
        'no_channel_pixel_within_radius': 'No native channel cell within the snap radius meets the minimum channel area',
        'no_area_compatible_channel_pixel': 'No native channel cell within the snap radius meets the area criterion',
        'ambiguous_nearby_channels': 'Several native channels are at similar distances, so the outlet is ambiguous',
        'incomplete_snap_search_data': 'The snap search area contains invalid or missing data',
        'incomplete_candidate_neighbourhood': 'Native data around the candidate channel are incomplete',
        'candidate_d8_cycle': 'The candidate channel contains a D8 flow cycle',
        'upstream_area_decreases_downstream': 'The upstream area of the candidate channel decreases downstream',
    }
    detail = '; '.join(labels[reason] for reason in reasons if reason in labels) or 'Native channel snapping failed. Check the selected point and data'
    review = spatial.get('selected_reach_review', {})
    if review.get('downstream_endpoint_rejection') == 'reach_endpoint_has_other_channel_inflow':
        detail += '. Another channel enters the shared downstream endpoint of the selected reach; that cell was excluded'
    if review.get('downstream_endpoint_rejection') == 'reach_endpoint_neighbourhood_incomplete':
        detail += '. The native neighbourhood of the shared downstream endpoint is incomplete; that cell was excluded'
    if review.get('reason') in ('reach_window_or_endpoints_unverified', 'reach_chain_unverified'):
        detail += f". A continuous native D8 channel between both endpoints of selected COMID {review['comid']} could not be verified within the valid native window"
    area_check = spatial.get('area_comparison', {})
    if area_check.get('reported_area_km2') is not None:
        detail += (f". Target upstream area {area_check['reported_area_km2']:.6g} km²; allowed area difference {area_check['maximum_relative_error']:.0%}")
    if 'no_area_compatible_channel_pixel' in reasons and spatial.get('closest_area_candidate'):
        target = area_check['reported_area_km2']
        tolerance = area_check['maximum_relative_error']
        closest = spatial['closest_area_candidate']
        return (detail + f"; allowed range {target * (1 - tolerance):,.6g}–{target * (1 + tolerance):,.6g} km². The cell with the closest area within the radius has {closest['upstream_area_km2']:,.2f} km² upstream area; difference {closest['area_signed_relative_error']:+.2%}; distance from the snap reference point {closest['distance_m']:.1f} m. Delineation stopped. Review the station coordinates, upstream area and selected reach.")
    candidates = spatial.get('candidates') or ([spatial['nearest_channel']] if spatial.get('nearest_channel') else [])
    if candidates:
        summary = '; '.join(f"Distance from the snap reference point {item['distance_m']:.1f} m; upstream area {item['upstream_area_km2']:.2f} km²"
                           for item in candidates[:3])
        detail += '. Candidates: ' + summary
    return detail + '. Delineation stopped.'


def selected_reach_check(checked, candidate):
    """Accept only a native outlet on the user's selected reach's verified D8 chain."""
    from shapely.geometry import shape
    from rvic_route_prep.custom_merit import _native_index, chain_between_endpoints
    from rvic_route_prep.custom_snap_raster import load_study_window
    from rvic_route_prep.custom_snapping import reach_endpoint_rejection
    from rvic_route_prep.utils import BuildError

    comid = candidate['comid']
    reach = candidate.get('reach', {})
    if reach.get('properties', {}).get('COMID') != comid or not reach.get('geometry'):
        raise QueryError('Delineation stopped because the selected reach lacks its full source geometry or COMID.')
    line = shape(reach['geometry'])
    if line.geom_type != 'LineString' or line.is_empty or not line.is_valid or line.length <= 0:
        raise QueryError('The selected reach must be a single valid line to verify its native channel.')
    try:
        window = load_study_window(checked['request'])
        anchors = [_native_index(window, coordinate) for coordinate in (line.coords[0], line.coords[-1])]
        if anchors[0] == anchors[1]:
            raise QueryError('Both ends of the selected reach lie in the same native cell. A unique D8 channel cannot be verified.')
        chain = chain_between_endpoints(window, anchors)
        if chain is None:
            raise QueryError('Delineation stopped because the reach endpoints do not identify a single continuous native D8 channel.')
        outlet = checked['handoff']['snapped_outlet']
        chosen = _native_index(window, (outlet['longitude'], outlet['latitude']))
        row, col = divmod(chosen, window['direction'].shape[1])
        lon, lat = window['transform'] * (col+.5, row+.5)
        if abs(lon-outlet['longitude']) > 1e-10 or abs(lat-outlet['latitude']) > 1e-10:
            raise QueryError('The snapped outlet must be at a native cell centre to verify the selected reach.')
        if chosen not in chain:
            raise QueryError(f'Delineation stopped because the final native outlet is not on the D8 channel chain for the selected COMID {comid}. Review the candidate reaches.')
        if chosen == chain[-1]:
            minimum = checked['request']['delineation']['minimum_channel_area_km2']
            chain_pixels = {divmod(index, window['direction'].shape[1]) for index in chain}
            rejection = reach_endpoint_rejection(window, (row, col), chain_pixels, minimum)
            if rejection == 'reach_endpoint_neighbourhood_incomplete':
                raise QueryError('The native cells around the downstream endpoint are incomplete. Another channel may join the reach there.')
            if rejection:
                raise QueryError('Delineation stopped because another channel joins the downstream endpoint. This endpoint cannot serve as an independent station outlet.')
    except BuildError as error:
        raise QueryError('Delineation stopped because the D8 chain of the selected reach could not be verified within this native window: ' + str(error)) from error
    width = window['direction'].shape[1]
    return dict(status='passed', comid=comid, method='native_d8_chain_between_reach_endpoints',
                snap_reference=list(candidate['snapped']), chain_pixels=len(chain),
                upstream_pixel=list(divmod(chain[0], width)), downstream_pixel=list(divmod(chain[-1], width)),
                outlet_pixel=[row, col],
                downstream_endpoint_check='no_other_channel_inflow' if chosen == chain[-1] else 'outlet_before_endpoint',
                reach_geometry_sha256=hashlib.sha256(json.dumps(reach['geometry'], sort_keys=True).encode()).hexdigest())


def reach_outlet(settings, model_domain, attempt):
    """Use the existing vector/D8 outlet acceptance, never line coordinate order."""
    from prepare_inputs import profiles
    from rasterio.features import geometry_mask
    from shapely.geometry import mapping
    from rvic_route_prep.basin_inputs import inventory_basin, project, read_native
    from rvic_route_prep.fixed_config import load_fixed_config
    from rvic_route_prep.native_graph import boundary_nodata_report
    from rvic_route_prep.vector_outlet import select_vector_outlet
    from rvic_route_prep.utils import BuildError

    route = profiles(settings)['routing']
    comid = model_domain['comid']
    route['case'].update(id='merit'+str(comid), run_id='outlet', output_root=str(attempt/'reach-check'))
    route['basin'].update(path=model_domain['geometry'], id_field='COMID', id=str(comid))
    route['source'].update(direction=str(attempt/'native/direction.tif'),
        upstream_area=str(attempt/'native/upstream_area.tif'), area_units='km2',
        version=settings['data_versions']['routing'])
    route['outlet'].update(mode='vector_reach', reach=model_domain['reach'], id_field='COMID', id=str(comid))
    route['build'].update(buffer_m=str(settings['preparation']['buffer_m']),
        max_native_pixels=str(settings['preparation']['max_native_pixels']),
        max_memory_gb=str(settings['preparation'].get('max_memory_gb', 16)), plots='false')
    path = attempt/'reach-outlet.ini'
    with path.open('x', encoding='utf-8') as stream:
        route.write(stream)
    config = load_fixed_config(path)
    try:
        inputs = inventory_basin(config)
        direction, area, valid, area_valid, transform = read_native(inputs, config)
        polygon = project(inputs.polygon, inputs.polygon_crs, inputs.crs)
        inside = geometry_mask([mapping(polygon)], direction.shape, transform, invert=True)
        boundary_nodata_report(inside, valid, area_valid, polygon, transform, config)
        _, _, _, _, checked = select_vector_outlet(inputs, config, direction, area,
                                                   valid, area_valid, transform, inside)
    except BuildError as error:
        (attempt/'reach-outlet-check.json').write_text(json.dumps(
            getattr(error, 'outlet_candidate_report', {'status': 'failed', 'reason': str(error)})), encoding='utf-8')
        raise QueryError('The selected reach outlet failed native D8 verification: ' + str(error)) from error
    (attempt/'reach-outlet-check.json').write_text(json.dumps(checked), encoding='utf-8')
    chosen = checked['selected']
    return dict(longitude=chosen['lon'], latitude=chosen['lat'], name=f'Reach outlet {comid}',
                snap_radius_m=1, minimum_channel_area_km2=.001), checked


class PointBasins:
    def __init__(self, store, workflow_config):
        self.store = store
        self.root = getattr(store, 'data_cache', store.cache) / 'stations'
        self.config_path = Path(workflow_config)

    def extract(self, job_id, comid, point, progress, extraction_mode='merit', outlet_mode=None,
                *, include_parent=False, candidate=None,
                reference_area_km2=None, routing_settings=None):
        from shapely.geometry import Point, shape, mapping
        from pyproj import Geod
        from rvic_route_prep.merit_input_prep import NativeWindowBudgetError, plan_native, write_native
        from rvic_route_prep.custom_station import check_custom_station
        from rvic_route_prep.custom_basin import delineate_custom_basin
        from rvic_route_prep.utils import BuildError

        started = checkpoint = time.monotonic()
        timings = {}
        extraction_mode, outlet_mode = extraction_modes(point, extraction_mode, outlet_mode)
        point = selection(point) if point is not None else None
        selected_point = extraction_mode == 'merit' and point is not None
        if point and reference_area_km2 is not None and not point.get('grdc_station_id'):
            point = selection(dict(point, reference_area_km2=reference_area_km2))
        snap_area = point.get('reference_area_km2') if point else None
        if point and point.get('grdc_station_id'):
            from backend.grdc import GrdcLayer
            grdc = GrdcLayer(self.store.config.get('grdc_stations'))
            grdc.binding(point['grdc_station_id'], point['longitude'], point['latitude'])
            registered_area = grdc.registered_area(point['grdc_station_id'])
            if reference_area_km2 is not None and registered_area != reference_area_km2:
                raise QueryError('The GRDC reference drainage area changed. Search for spatial candidates again.')
            snap_area = registered_area
        settings = load_routing_settings(self.config_path) if routing_settings is None else routing_settings
        if point:
            progress('Locating the custom station')
            if candidate is None:
                located = self.store.locate(point['longitude'], point['latitude'], preferred_comid=comid)
                candidate = next((row for row in located['candidates'] if row['comid'] == comid), None)
            if candidate is None or candidate['comid'] != comid:
                raise QueryError('The selected reach does not match the coordinates. Select a new point.')
            requested = [point['longitude'], point['latitude']]
            snap_reference = candidate['snapped'] if selected_point or point.get('grdc_station_id') else requested
        else:
            requested = snap_reference = None
            candidate = None
        geod = Geod(ellps='WGS84')
        if point:
            check_snap_distance(geod.inv(*requested, *snap_reference)[2], point['snap_radius_m'],
                                'The vector snap point on the reach is outside the station snap radius. Check the candidate reach or radius.')
        parent = self.store.upstream(comid, progress)
        if selected_point:
            # Candidates and modeling domains must use the same original reach version, never simplified display lines.
            reach = candidate.get('reach')
            if reach is None or json.dumps([reach], sort_keys=True) != json.dumps(
                    parent['reach']['features'], sort_keys=True):
                raise QueryError('The selected reach or modelling boundary changed. Search for spatial candidates again.')
        timings['reference_vectors'] = round(time.monotonic() - checkpoint, 3)
        checkpoint = time.monotonic()
        polygon = shape(parent['exact']['features'][0]['geometry'])
        # A complete MERIT upstream envelope supplies the explicit study window.
        # A failed D8 completeness check never silently enlarges this window.
        try:
            native = plan_native(polygon, settings['sources']['hydro'], settings['preparation'])
        except NativeWindowBudgetError as error:
            exceeded = []
            if error.pixels > error.max_pixels:
                exceeded.append('pixel')
            if error.estimated_gib > error.max_gib:
                exceeded.append('memory')
            detail = (f"The complete upstream native window exceeds the {' and '.join(exceeded)} budget. It requires {error.pixels:,} pixels and an estimated {error.estimated_gib:.3g} GiB; the current limit is {error.max_pixels:,} pixels and {error.max_gib:g} GiB.")
            if outlet_mode == 'point':
                detail += 'To retain the selected point as the routing outlet, provide enough resources for the complete basin. '
            detail += 'To view MERIT catchment boundaries only, select "Reach outlet" before delineation.'
            if selected_point:
                raise NativeOutletReviewRequired('native_budget_exceeded', detail, parent=parent) from error
            raise QueryError(detail) from error
        except BuildError as error:
            if selected_point:
                raise NativeOutletReviewRequired('native_outlet_not_verified', str(error), parent=parent) from error
            raise
        attempt = self.root / job_id / uuid.uuid4().hex
        attempt.mkdir(parents=True)
        model_domain = model_domain_identity(parent, comid, attempt)
        hydro = dict(settings['sources']['hydro'], version=settings['data_versions']['routing'])
        progress('Preparing the native station window')
        native_path = attempt / 'native'
        try:
            native_inputs = write_native(native, hydro, native_path)
        except BuildError as error:
            if selected_point:
                raise NativeOutletReviewRequired('native_outlet_not_verified', str(error), parent=parent) from error
            raise
        (attempt / 'native_inputs.json').write_text(json.dumps(native_inputs, ensure_ascii=False), encoding='utf-8')
        (attempt / 'source_window.json').write_text(json.dumps(native, ensure_ascii=False), encoding='utf-8')
        timings['native_window'] = round(time.monotonic() - checkpoint, 3)
        checkpoint = time.monotonic()
        reach_check = None
        if outlet_mode == 'reach':
            progress('Verifying the MERIT reach outlet')
            point, reach_check = reach_outlet(settings, model_domain, attempt)
            requested = snap_reference = [point['longitude'], point['latitude']]
            candidate = {'snapped': requested}
        station_id = 'point_' + job_id
        config = attempt / 'station.ini'
        station_config = dict(id=station_id, name=point['name'] or f'Station {comid}',
                              longitude=snap_reference[0], latitude=snap_reference[1], crs='EPSG:4326')
        if snap_area is not None:
            station_config['drainage_area_km2'] = snap_area
        delineation = dict(method='merit_hydro_d8', study_bounds=','.join(map(str, native['bounds'])),
                          snap_radius_m=point['snap_radius_m'], snap_policy='review_candidates',
                          maximum_snap_area_relative_error=SNAP_AREA_RELATIVE_ERROR,
                          minimum_channel_area_km2=point['minimum_channel_area_km2'],
                          max_native_pixels=settings['preparation']['max_native_pixels'],
                          max_memory_gb=settings['preparation'].get('max_memory_gb', 16))
        if selected_point or point.get('grdc_station_id'):
            delineation['selected_reach'] = model_domain['reach']
        if selected_point:
            # Freeze confluence topology separately, preserving the official MERIT modeling reach content and hash.
            outlet_reach = attempt/'station-reach.geojson'
            try:
                confluence = self.store.reach_confluence(candidate)
            except QueryError as error:
                confluence = dict(error=str(error))
            outlet_reach.write_text(json.dumps(dict(parent['reach'], station_outlet_topology=confluence),
                                               ensure_ascii=False), encoding='utf-8')
            delineation['selected_reach'] = str(outlet_reach)
            delineation['selected_reach_origin'] = ','.join(map(str, requested))
        write_ini(config, dict(
            station=station_config,
            source=dict(dataset='merit_hydro', version=settings['data_versions']['routing'],
                        direction=str(native_path / 'direction.tif'), direction_pattern='*.tif',
                        upstream_area=str(native_path / 'upstream_area.tif'), upstream_area_pattern='*.tif',
                        encoding='arcgis', area_units='km2', upstream_area_provenance=hydro['area_provenance']),
            delineation=delineation))
        progress('Snapping to the MERIT Hydro channel')
        check_manifest = attempt/'check/manifest.json'
        try:
            checked = check_custom_station(config, check_manifest.parent, snap=True)
        except BuildError as error:
            if selected_point:
                raise NativeOutletReviewRequired('native_outlet_not_verified', str(error),
                    parent=parent, manifest=check_manifest if check_manifest.is_file() else None) from error
            raise
        if checked['status'] != 'snapped':
            if selected_point:
                raise NativeOutletReviewRequired('native_outlet_not_verified', snap_failure_message(checked),
                    checked=checked, manifest=check_manifest, parent=parent)
            raise QueryError(snap_failure_message(checked))
        snapped = checked['handoff']['snapped_outlet']
        check_snap_distance(geod.inv(*requested, snapped['longitude'], snapped['latitude'])[2], point['snap_radius_m'],
                            'The final native-grid outlet is outside the station snap radius. Check the candidate reach or radius.')
        if extraction_mode == 'merit' and not polygon.covers(Point(snapped['longitude'], snapped['latitude'])):
            message = 'Delineation stopped because the final native outlet lies outside the selected MERIT modelling basin. Review the candidate reaches.'
            if selected_point:
                raise NativeOutletReviewRequired('native_outlet_not_verified', message,
                    checked=checked, manifest=check_manifest, parent=parent)
            raise QueryError(message)
        if selected_point:
            reach_check = checked['snapping']['selected_reach_check']
        elif point.get('grdc_station_id'):
            reach_check = selected_reach_check(checked, candidate)
        if outlet_mode == 'reach' and any(abs(snapped[key]-point[key]) > 1e-10 for key in ('longitude', 'latitude')):
            raise QueryError('Delineation stopped because the D8 basin changed the verified reach outlet.')
        timings['snapping'] = round(time.monotonic() - checkpoint, 3)
        checkpoint = time.monotonic()
        progress('Verifying the drainage area of the selected outlet')
        manifest = attempt / 'basin' / 'manifest.json'
        try:
            delineated = delineate_custom_basin(check_manifest, manifest.parent)
        except BuildError as error:
            if selected_point:
                raise NativeOutletReviewRequired('native_outlet_not_verified', str(error), checked=checked,
                    manifest=manifest if manifest.is_file() else check_manifest, parent=parent) from error
            raise
        timings['delineation'] = round(time.monotonic() - checkpoint, 3)
        accepted = delineated['handoff']['snapped_outlet']
        boundary = json.loads(Path(delineated['handoff']['basin_geometry']).read_text())
        area = delineated['delineation']['area_comparison']['native_basin_area_km2']
        station = dict(id=station_id, name=point['name'] or f'Station {comid}',
                       requested=requested, vector_snapped=candidate['snapped'],
                       outlet={k: accepted[k] for k in ('longitude', 'latitude', 'upstream_area_km2')},
                       settings={k: point[k] for k in DEFAULTS},
                       manifest=str(manifest), manifest_sha256=manifest_identity(manifest),
                       extraction_mode=extraction_mode, outlet_mode=outlet_mode)
        if extraction_mode == 'merit':
            station['model_domain'] = model_domain
        if point.get('grdc_station_id'):
            station['grdc_station_id'] = point['grdc_station_id']
        if 'reference_area_km2' in point:
            station['reference_area_km2'] = point['reference_area_km2']
        station['snap_distance_m'] = geod.inv(*station['requested'], accepted['longitude'], accepted['latitude'])[2]
        check_snap_distance(station['snap_distance_m'], point['snap_radius_m'], 'The final outlet exceeds the snap radius. Select another point.')
        validate_model_domain(station, manifest)
        # The model/display/export boundary includes the full selected MERIT unit.
        # Its independent station footprint is retained for outlet routing and QA.
        report = dict(parent['report'], scope='merit_unit_upstream', station=station,
                      extraction_mode=extraction_mode, outlet_mode=outlet_mode,
                      station_area_km2=area, native_cell_count=delineated['delineation']['retained_pixels'],
                      station_geographic_bounds=list(shape(boundary['features'][0]['geometry']).bounds),
                      station_method='Native MERIT Hydro D8 upstream tracing to accepted selected pixel',
                      station_geometry_acceptance='D8 completeness and area consistency passed',
                      station_area_provenance=hydro['area_provenance'], validation='delineated',
                      elapsed_seconds=round(time.monotonic() - started, 3), timings_seconds=timings,
                      cache_hit=False, reference_vector_cache_hit=parent['report'].get('cache_hit', False))
        if selected_point or point.get('grdc_station_id'):
            report['selected_reach_check'] = reach_check
            report['native_upstream_area_km2'] = accepted['upstream_area_km2']
        if point.get('grdc_station_id'):
            report = grdc_area_report(report, registered_area)
        elif 'reference_area_km2' in point:
            report['reference_area_comparison'] = reference_area_comparison(point['reference_area_km2'], area)
        if selected_point and report.get('reference_area_comparison', {}).get('status') == 'warning':
            raise NativeOutletReviewRequired('final_area_mismatch', AREA_REVIEW_MESSAGE, checked=checked,
                                             manifest=manifest, parent=parent, report=report)
        if outlet_mode == 'reach':
            report['reach_outlet_check'] = reach_check
        if extraction_mode == 'd8':
            footprint = shape(boundary['features'][0]['geometry'])
            network = []
            for feature in parent['network']['features']:
                clipped = shape(feature['geometry']).intersection(footprint)
                if not clipped.is_empty:
                    network.append(dict(feature, geometry=mapping(clipped)))
            report.update(scope='custom_station_d8', polygon_area_km2=area,
                          geographic_bounds=list(footprint.bounds), merged_unit_catchments=None,
                          method=report['station_method'], geometry_acceptance=report['station_geometry_acceptance'],
                          area_provenance=report['station_area_provenance'], display_reaches=len(network))
            report['reference_upstream_comids'] = report.pop('upstream_comids')
            display = dict(type='FeatureCollection', features=[dict(boundary['features'][0],
                geometry=mapping(footprint.simplify(.0002, preserve_topology=True)))])
            result = dict(boundary=display, exact=boundary, network=dict(type='FeatureCollection', features=network),
                          reach=parent['reach'], report=report)
            if include_parent:
                result['parent_boundary'] = parent['boundary']
                result['parent_area_km2'] = parent['report']['polygon_area_km2']
            return result
        return dict(boundary=parent['boundary'], exact=parent['exact'], network=parent['network'],
                    reach=parent['reach'], report=report, station_boundary=boundary)

    def accepted(self, station):
        """Only saved extraction artifacts can enter a model plan."""
        if station.get('grdc_station_id'):
            from backend.grdc import GrdcLayer
            GrdcLayer(self.store.config.get('grdc_stations')).binding(station['grdc_station_id'], *station['requested'])
        station_id = station.get('id', '')
        if not station_id.startswith('point_') or len(station_id) != 38:
            raise QueryError('The station identifier is invalid.')
        job_id = station_id[6:]
        if any(c not in '0123456789abcdef' for c in job_id):
            raise QueryError('The station identifier is invalid.')
        path = Path(station['manifest']).resolve()
        roots = (self.root, self.store.cache / 'stations')
        if path.name != 'manifest.json' or not any((root / job_id).resolve() in path.parents for root in roots):
            raise QueryError('This station extraction belongs to another workbench.')
        if manifest_identity(path) != station['manifest_sha256']:
            raise QueryError('The station extraction outputs have changed. Delineate the basin again.')
        saved = json.loads(path.read_text())
        if saved.get('request', {}).get('source', {}).get('upstream_area_provenance') != 'official':
            raise QueryError('Extract the station again using the official MERIT Hydro upstream drainage area (upa).')
        outlet = saved.get('handoff', {}).get('snapped_outlet', {})
        if (saved.get('status') != 'delineated' or saved['handoff']['station_id'] != station_id
                or any(outlet.get(k) != v for k, v in station['outlet'].items())):
            raise QueryError('The station outlet does not match the accepted extraction result.')
        validate_model_domain(station, path)
        return path
