"""Record-scoped observation checks and a bounded local CSV path picker."""
from pathlib import Path

from backend.spatial import current_spatial_settings
from backend.workflow import contract
from backend.workbench_registration import load_observation_settings


def settings_for(app):
    settings = load_observation_settings(app.workflow.config_path)
    catalog = current_spatial_settings(getattr(app, 'store', app.workflow.store)).get('grdc_stations')
    if catalog:
        settings = dict(settings, grdc_stations=catalog)
    return settings


def check_configuration(app, job_id, configuration):
    job = app.chat.job(job_id)
    if not isinstance(configuration, dict):
        raise ValueError('The calibration configuration is invalid.')
    basin = configuration.get('basin', {})
    if not isinstance(basin, dict):
        raise ValueError('The basin information in the calibration configuration is invalid.')
    station = job['result']['report'].get('station')
    if (basin.get('selection_job_id') != job_id or basin.get('comid') != job['comid']
            or basin.get('station') != station):
        raise ValueError('The calibration settings do not match the extraction record or outlet.')
    target = contract({'basin': dict(comid=job['comid'], **({'station': station} if station else {})),
                       'draft': configuration})
    if target['purpose'] != 'calibration':
        raise ValueError('Select calibration as the run purpose first.')
    from backend.calibration_support import check_observations
    return check_observations(target['calibration'], target['period'],
                              settings=settings_for(app), station=station)


def observation_files(app, job_id, requested=''):
    app.chat.job(job_id)
    settings = settings_for(app)
    configured = settings.get('calibration', {}).get('observation_roots')
    roots = [Path(p).resolve() for p in (configured or ['/mnt', str(Path.home())])
             if Path(p).is_absolute() and Path(p).is_dir()]
    if not roots:
        raise ValueError('No browsable discharge-file directory has been registered.')
    path = Path(requested).expanduser() if requested else roots[0]
    if not path.is_absolute() or any(part.startswith('.') for part in path.parts):
        raise ValueError('Select an absolute path within the data directory.')
    path = path.resolve()
    if any(part.startswith('.') for part in path.parts):
        raise ValueError('Select an absolute path within the data directory.')
    if not any(path == root or root in path.parents for root in roots):
        raise ValueError('This path is outside the browsable data directories.')
    if not path.is_dir():
        raise ValueError('The selected path is not a readable directory.')
    entries, truncated = [], False
    try:
        for child in path.iterdir():
            if child.name.startswith('.') or child.is_symlink():
                continue
            is_dir = child.is_dir()
            if not is_dir and not (child.is_file() and child.suffix.lower() == '.csv'):
                continue
            if len(entries) >= 500:
                truncated = True
                break
            entries.append(dict(name=child.name, path=str(child), is_dir=is_dir))
    except OSError as error:
        raise ValueError('Cannot read this directory. Check its path and permissions.') from error
    parent = str(path.parent) if any(path.parent == root or root in path.parent.parents for root in roots) else None
    return dict(path=str(path), parent=parent, roots=[str(root) for root in roots],
                entries=sorted(entries, key=lambda row: (not row['is_dir'], row['name'].casefold())),
                truncated=truncated)
