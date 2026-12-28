"""Public input contract for draft(values); incomplete requirements may be saved."""

EMPTY_DRAFT_MESSAGE = (
    'No configuration was supplied in values, so no draft was saved. Fill values only with fields established by the user request or evidence; unknown fields may be omitted. When revising, submit the complete current draft.'
)


def _section(description, properties):
    return dict(type='object', description=description, properties=properties, additionalProperties=False)


DATE = dict(type='string', description='Date in YYYY-MM-DD format.', pattern=r'^\d{4}-\d{2}-\d{2}$')
VALIDATION_DATE = dict(type=['string', 'null'], description='Provide both validation dates in YYYY-MM-DD format, or leave both empty.')
GRDC_ID = dict(type='string', pattern=r'^[0-9]{1,12}$', description='GRDC station ID as a string of digits.')
SPACE = _section('Outlet and basin. GRDC points use a registered station ID; custom points use longitude and latitude. Search reaches by COMID or coordinates.', {
    'extraction_mode': dict(type='string', enum=['merit'], description='Complete MERIT upstream basin.'),
    'outlet_mode': dict(type='string', enum=['reach', 'point'], description='Reach outlet (reach) or station outlet (point).'),
    'comid': dict(type='integer', minimum=1, maximum=99999999, description='Known MERIT reach identifier.'),
    'grdc_station_id': GRDC_ID,
    'name': dict(type='string', description='Point-station name; an empty string is allowed.'),
    'longitude': dict(type='number', description='Longitude in degrees. Resolved from the registered catalog for GRDC points.'),
    'latitude': dict(type='number', description='Latitude in degrees. Resolved from the registered catalog for GRDC points.'),
    'reference_area_km2': dict(type=['number', 'null'], description='Reference catchment area for a custom point (km²); use null to explicitly leave it empty. Omit for GRDC points.'),
    'snap_radius_m': dict(type='number', description='Point-station snapping radius (m). GRDC points may omit this to use the product default.'),
    'minimum_channel_area_km2': dict(type='number', description='Minimum channel area for point-station snapping (km²). GRDC points may omit this to use the product default.'),
})

# Parameter names come from the active calibration configuration; the draft only defines editable fields per parameter.
PARAMETER_OVERRIDE = _section('Calibration settings for this parameter.', {
    'lower': dict(type='number'), 'upper': dict(type='number'), 'enabled': dict(type='boolean'),
})
PARAMETER_OVERRIDE['minProperties'] = 1
CALIBRATION = _section('Calibration only. The observation source determines whether to use a registered station ID or a custom daily-discharge CSV.', {
    'observation_source': dict(type='string', enum=['grdc', 'custom']),
    'observation_path': dict(type=['string', 'null'], description='Absolute path to the custom daily-discharge CSV; omit or leave empty for GRDC observations.'),
    'grdc_station_id': dict(type=['string', 'null'], description='GRDC observation station ID as a string of digits; omit or leave empty for custom observations.'),
    'calibration_start': DATE,
    'calibration_end': DATE,
    'validation_start': VALIDATION_DATE,
    'validation_end': VALIDATION_DATE,
    'minimum_valid_fraction': dict(type='number', exclusiveMinimum=0, maximum=1),
    'algorithm': dict(type='string', description='Supports cmaes or sceua.'),
    'max_evaluations': dict(type='integer', description='Maximum number of evaluations; the valid range is checked against the selected algorithm and parameters.'),
    'parameter_overrides': dict(type='object', description='Overrides keyed by registered calibration parameter names.',
                                additionalProperties=PARAMETER_OVERRIDE),
    'candidate_workers': dict(type='integer', minimum=1, description='Number of candidates evaluated concurrently.'),
    'model_threads': dict(type=['integer', 'null'], minimum=1, description='Number of model threads per candidate.'),
    'max_total_cores': dict(type=['integer', 'null'], minimum=1, description='Total number of cores available for calibration.'),
})
PERIOD = _section('Simulation start and end dates.', {'start': DATE, 'end': DATE})
DRAFT_VALUES_SCHEMA = _section('Current modeling configuration. Supply only evidence-backed fields. Partial configurations may be saved; submit the complete current version when revising.', {
    'task_name': dict(type='string', description='Task name: 1 to 80 characters after trimming leading and trailing whitespace.'),
    'purpose': dict(type='string', enum=['engineering', 'calibration'], description='Engineering run or calibration.'),
    'period': PERIOD,
    'space': SPACE,
    'calibration': CALIBRATION,
})
DRAFT_VALUES_SCHEMA['minProperties'] = 1
