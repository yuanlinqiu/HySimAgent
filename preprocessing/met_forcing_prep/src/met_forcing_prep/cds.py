"""CDS request planning and lossless extraction of configured ERA5-Land inputs."""
from __future__ import annotations

import json
import math
import os
import zipfile
from datetime import timedelta
from pathlib import Path

import pandas as pd
import xarray as xr

from .config import ConfigError, MetForcingConfig

HOURLY_DATASET = 'reanalysis-era5-land'
NAMES = {'tp': 'total_precipitation', 't2m': '2m_temperature',
         'u10': '10m_u_component_of_wind', 'v10': '10m_v_component_of_wind'}


def request_plan(config: MetForcingConfig) -> list[dict]:
    if (config.source.dataset != 'era5land' or config.source.temporal_mode != 'hourly'
            or config.source.precipitation_mode != 'forecast_accumulated'):
        raise ConfigError('Downloader requires hourly ERA5-Land forecast_accumulated configuration')
    if '{variable}' not in config.source.file_pattern:
        raise ConfigError('Downloader requires a separate {variable} file pattern')
    with xr.open_dataset(config.paths.domain) as domain:
        lat, lon = domain.lat.values, domain.lon.values
    if lat.ndim != 1 or lon.ndim != 1 or not lat.size or not lon.size:
        raise ConfigError('Downloader requires nonempty one-dimensional lat/lon')
    area = [math.ceil(float(lat.max()) * 10) / 10,
            math.floor(float(lon.min()) * 10) / 10,
            math.floor(float(lat.min()) * 10) / 10,
            math.ceil(float(lon.max()) * 10) / 10]
    start = config.period.start - timedelta(days=config.build.state_days)
    end = config.period.end + timedelta(days=1)
    jobs = []
    for month in pd.period_range(start, end, freq='M'):
        first = max(start, month.start_time.date())
        last = min(end, month.end_time.date())
        request = {'variable': list(NAMES.values()),
                   'year': f'{month.year:04d}', 'month': f'{month.month:02d}',
                   'day': [f'{day:02d}' for day in range(first.day, last.day + 1)],
                   'area': area, 'time': [f'{h:02d}:00' for h in range(24)],
                   'data_format': 'netcdf', 'download_format': 'unarchived'}
        targets = {name: str(config.source.root / config.source.file_pattern.format(
            variable=name, year=month.year, month=month.month)) for name in NAMES}
        jobs.append({'key': f'hourly_{month.year:04d}{month.month:02d}',
                     'dataset': HOURLY_DATASET, 'request': request,
                     'variable_map': {name: name for name in NAMES}, 'targets': targets})
    paths = [path for job in jobs for path in job['targets'].values()]
    if len(paths) != len(set(paths)):
        raise ConfigError('source.file_pattern collides across months or variables')
    return jobs


def extract_response(response: Path, job: dict) -> None:
    """Preserve raw responses and split variables without changing values or dates."""
    inputs = [response]
    if zipfile.is_zipfile(response):
        inputs = []
        with zipfile.ZipFile(response) as archive:
            for index, name in enumerate(archive.namelist()):
                if name.endswith('.nc'):
                    path = response.parent / f'{response.stem}_{index}.nc'
                    with path.open('xb') as stream:
                        stream.write(archive.read(name))
                    inputs.append(path)
    extracted = {}
    for path in inputs:
        with xr.open_dataset(path) as ds:
            for original, target_name in job['variable_map'].items():
                if original not in ds:
                    continue
                if target_name in extracted:
                    raise ValueError(f'Duplicate variable {target_name} in CDS response')
                data = ds[[original]].load()
                if original != target_name:
                    data = data.rename({original: target_name})
                data.attrs.update(cds_dataset=job['dataset'],
                                  cds_request=json.dumps(job['request'], sort_keys=True))
                extracted[target_name] = data
    if set(extracted) != set(job['targets']):
        raise ValueError(f'Missing CDS variables: {set(job["targets"]) - set(extracted)}')
    for name, data in extracted.items():
        target = Path(job['targets'][name])
        partial = target.with_suffix('.nc.tmp')
        if target.exists() or partial.exists():
            raise FileExistsError(f'Existing target: {target}')
        target.parent.mkdir(parents=True, exist_ok=True)
        data.to_netcdf(partial, engine='netcdf4')
        os.replace(partial, target)


def download(config: MetForcingConfig, jobs: list[dict], client) -> None:
    raw_dir = config.source.root / 'cds_responses'
    # Reject collisions across the complete plan before issuing a network request.
    for job in jobs:
        response = raw_dir / f'era5land_{job["key"]}.download'
        paths = [response, response.with_suffix('.request.json')]
        paths.extend(Path(p) for p in job['targets'].values())
        paths.extend(Path(p).with_suffix('.nc.tmp') for p in job['targets'].values())
        if any(p.exists() for p in paths):
            raise FileExistsError(f'Existing request or files for {job["key"]}; use a fresh source.root')
    raw_dir.mkdir(parents=True, exist_ok=True)
    for job in jobs:
        response = raw_dir / f'era5land_{job["key"]}.download'
        response.with_suffix('.request.json').write_text(json.dumps(job, indent=2) + '\n')
        print(f'Requesting {job["key"]}: {len(job["request"]["day"])} days', flush=True)
        client.retrieve(job['dataset'], job['request']).download(str(response))
        extract_response(response, job)
        print(f'Saved {job["key"]}: {len(job["targets"])} variables', flush=True)
