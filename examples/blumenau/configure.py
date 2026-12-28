#!/usr/bin/env python3
"""Bind an unpacked BLUMENAU source package to the existing shared workflow."""
import argparse
import csv
import hashlib
import json
import os
from pathlib import Path

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--data-root', type=Path, required=True, help='Unpacked Case source directory')
parser.add_argument('--output-root', type=Path, required=True, help='New dedicated writable Case directory')
parser.add_argument('--vic-binary', type=Path, required=True, help='Locally built VIC image executable')
args = parser.parse_args()
repo = Path(__file__).resolve().parents[2]
data, output, binary = args.data_root.resolve(), args.output_root.resolve(), args.vic_binary.resolve()
if output == data or output.is_relative_to(data) or data.is_relative_to(output):
    parser.error('Keep source data and writable Case output directories separate.')
if output.exists():
    parser.error('Use a new output directory; existing configurations are never overwritten.')
manifest_bytes = (data/'source_subset_manifest.json').read_bytes()
manifest = json.loads(manifest_bytes)
if manifest.get('status') != 'source_subset_values_verified':
    parser.error('The source package has not passed source-value verification.')
expected = json.loads((Path(__file__).parent/'source-package-manifest.json').read_text())
actual_files = {item['path']: (item['bytes'], item['sha256']) for item in manifest['files']}
expected_files = {item['path']: (item['bytes'], item['sha256']) for item in expected['files']}
legacy_v5_sha256 = '35823aa06d00bc802826bca398cf4f6296a3cd065951a9078a04e1e9aa75fbfa'
if actual_files != expected_files and hashlib.sha256(manifest_bytes).hexdigest() != legacy_v5_sha256:
    parser.error('This Case requires the verified source package inventory shipped with the example.')
for entry in manifest['files']:
    path = (data/entry['path']).resolve()
    if not path.is_relative_to(data):
        parser.error('Case source path escapes --data-root.')
    if not path.is_file() or path.stat().st_size != entry['bytes']:
        parser.error('Missing or wrong-size Case source: '+entry['path'])
    with path.open('rb') as stream:
        digest = hashlib.file_digest(stream, 'sha256').hexdigest()
    if digest != entry['sha256']:
        parser.error('Case source checksum mismatch: '+entry['path'])
if not binary.is_file() or not os.access(binary, os.X_OK):
    parser.error('--vic-binary must point to an executable VIC image driver.')
runtime = {key: str(repo/'.venv'/name/'bin/python') for key, name in {
    'routing_python': 'route-prep', 'parameters_python': 'vic-parameter-prep',
    'meteorology_python': 'met-forcing-prep', 'python': 'rvic', 'metsim_python': 'metsim'}.items()}
runtime['vic_binary'] = str(binary)
for path in runtime.values():
    if not Path(path).is_file() or not os.access(path, os.X_OK):
        parser.error('Install the documented environment first: '+path)
folder = output/'config'
folder.mkdir(parents=True)
example = Path(__file__).resolve().parent
short_run = json.loads((example/'short-simulation.json').read_text())
point = short_run['space']
station = json.loads((example/'full-calibration.json').read_text())['space']
# The map needs only the published Case station identity and location.
station_index = folder/'case-station.csv'
with station_index.open('w', encoding='utf-8', newline='') as stream:
    writer = csv.DictWriter(stream, fieldnames=['grdc_no', 'station_name', 'longitude', 'latitude',
                                                 'catchment_area_km2', 'river_name', 'country'])
    writer.writeheader()
    writer.writerow(dict(grdc_no=station['grdc_station_id'], station_name=station['name'],
                         longitude=point['longitude'], latitude=point['latitude'],
                         catchment_area_km2=point['reference_area_km2'], river_name='Itajai-Acu', country='Brazil'))

def save(name, value):
    (folder/name).write_text(json.dumps(value, indent=2)+'\n', encoding='utf-8')
def source(path):
    return str(data/path)
catalog = {
    'schema_version': 1,
    'spatial': {'merit_root': source('MERIT/Basins/pfaf_level_02'), 'grdc_stations': str(station_index),
                'crs_if_missing': None, 'missing_crs_reason': None},
    'sources': {
        'hydro': {'direction': source('MERIT/Hydro/direction.tif'), 'direction_pattern': '*.tif',
                  'upstream_area': source('MERIT/Hydro/upstream_area.tif'), 'upstream_area_pattern': '*.tif',
                  'area_units': 'km2', 'area_provenance': 'official'},
        'merit_dem': {'root': source('MERIT/DEM'), 'pattern': '*_dem.vrt'}},
    'vicglobal_profile': 'vicglobal.local.json',
    'data_versions': {'merit_basins': 'MERIT_Basins_v01_bugfix1', 'routing': 'MERIT_Hydro_v1.0.1_official_UPA',
                      'merit_dem': 'MERIT_DEM_v1.0.3', 'vicglobal': 'VICGlobal_v1.6d'},
    'meteorology': {'mswep-mswx-yearly': {
        'sources': {'mswep_mswx': {
            'dataset': 'mswep_mswx', 'root': source('MSWEP/V280/Past/Daily_ByYear'),
            'mswx_root': source('MSWX/V100/Past'), 'mswep_version': 'V280', 'mswx_version': 'V100',
            'file_layout': 'yearly', 'file_pattern': 'MSWEP_Prec_{year:04d}.nc',
            'temporal_mode': 'daily', 'precipitation_mode': 'daily_total', 'spatial_method': 'nearest',
            'time_basis': 'utc', 'day_boundary_hour': 0, 'time_reference': 'UTC',
            'time_reference_source': 'MSWX V100: doi:10.1175/BAMS-D-21-0145.1, Data records; MSWEP V280: explicit project UTC-day assumption, provider daily interval not independently verified from raw metadata',
            'allow_metadata_override': False, 'gap_fill': 'error'}},
        'data_versions': {'mswep': 'V280', 'mswx': 'V100'}}}}
save('data-sources.local.json', catalog)
save('vicglobal.local.json', {'vicglobal_root': source('VICGlobal'), 'vicglobal_sources': {
    'samerica': {'parameters': 'samerica/samerica_params.nc', 'domain': 'samerica/samerica_domain.nc'}}})
spatial = {'data_sources_profile': 'data-sources.local.json',
    'data_cache_root': str(output/'cache'), 'use_registered_data_cache': False,
    'max_upstream_units': 100000, 'example_simulation_period': short_run['period'],
    'initial_view': {'lat': point['latitude'], 'lon': point['longitude'], 'zoom': 8}}
if actual_files == expected_files:
    grid_limits = json.loads((example/'model-grid-limits.json').read_text())
    spatial['example_single_axis_grids'] = grid_limits['single_axis_grids']
save('spatial.local.json', spatial)
workflow = json.loads((repo/'config/tasks/workbench-workflow.example.json').read_text())
workflow.pop('calibration_python', None)
workflow.update(enabled=True, output_root=str(output/'workbench'),
                data_sources_profile='data-sources.local.json', vicglobal_regions={'64': 'samerica'})
prep = workflow['input_preparation']
prep['runtime'] = runtime
prep['output_dir'] = str(output/'prepared-inputs')
prep['request'].update(task_id='blumenau_short_2010', output_root=str(output/'generated-tasks'),
                       period=short_run['period'])
# The shared workflow replaces this template basin from its reviewed spatial evidence.
prep['request'].pop('basin', None)
prep['request']['resources'].update(threads=2, min_free_gb=5, max_task_seconds=21600, max_memory_gb=16)
save('workflow.local.json', workflow)
registration = {'schema_version': 1, 'control_root': str(output/'control'),
                'spatial_config': 'spatial.local.json', 'workflow_config': 'workflow.local.json',
                'task_archive_root': str(output/'tasks')}
save('execution.local.json', registration)
print(json.dumps({'registration': str(folder/'execution.local.json'), 'data_root': str(data),
                  'output_root': str(output), 'model_started': False}, indent=2))
