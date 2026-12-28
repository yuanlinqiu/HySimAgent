"""Map the accepted calibration preflight snapshot to VIC parameter cards for shared result tools."""
from functools import lru_cache
import hashlib
import json
from pathlib import Path
import re

from scripts.calibration.settings import Parameter

PROJECT = Path(__file__).resolve().parents[2]
CARDS = Path('.agents/skills/hydrological-knowledge/references/parameters')
MAX_JSON = 8 * 1024 * 1024


@lru_cache(maxsize=1)
def _cards():
    cards = {}
    for line in (PROJECT / CARDS / 'README.md').read_text().splitlines():
        fields = [value.strip() for value in line.strip('|').split('|')]
        if len(fields) != 5 or fields[1] not in ('1', '2', '3'):
            continue
        variable, _, meaning, unit, link = fields
        target = re.fullmatch(r'\[[^]]+\]\(([a-z0-9_]+\.md)\)', link)
        if target and (PROJECT / CARDS / target[1]).is_file():
            cards[variable] = dict(variable_definition=meaning.partition(' [')[0],
                                   reference_variable_unit=unit, parameter_card=str(CARDS / target[1]))
    return cards


def calibration_schema(task, relocation=None):
    """Use only the preflight parameter inventory saved at execution and registered by this stage's SHA-256."""
    task = Path(task)
    state = task / 'state.json'
    manifest = task / 'stages/calibration/work/manifest.json'
    try:
        if any(p.resolve() != p or not p.is_file() or p.stat().st_size > MAX_JSON for p in (state, manifest)):
            return None
        stage = json.loads(state.read_bytes())['stages']['calibration']
        if stage.get('status') != 'complete':
            return None
        # Migration records preserve original paths and fingerprints; map only verified fixed relative locations back to original keys.
        recorded = Path(relocation[0]) / manifest.relative_to(relocation[1]) if relocation else manifest
        expected = stage['artifacts'][str(recorded)]
        data = manifest.read_bytes()
        digest = hashlib.sha256(data).hexdigest()
        if digest != expected['sha256'] or len(data) != expected['size']:
            return None
        frozen = json.loads(data)
        preflight = frozen['preflight']
        if preflight.get('status') != 'preflight_passed' or not preflight.get('parameters'):
            return None
        result = {}
        for raw in preflight['parameters']:
            field = Parameter(**raw)
            field.validate()
            item = dict(variable=field.variable, mode=field.mode, lower=field.lower, upper=field.upper)
            card = _cards().get(field.variable)
            if card:
                item.update(card)
            if field.mode == 'scale':
                item['value_unit'] = '1'
            elif card:
                item['value_unit'] = card['reference_variable_unit']
            if field.layer is not None:
                item.update(storage_layer_index=field.layer, physical_soil_layer=field.layer + 1)
            if field.root_zone is not None:
                item.update(storage_root_zone_index=field.root_zone, physical_root_zone=field.root_zone + 1)
            result[field.name] = item
        schema = dict(manifest=str(manifest), manifest_sha256=digest, source='preflight.parameters', parameters=result)
        progress = frozen.get('optimization') or {}
        if progress.get('algorithm') == 'cmaes' and type(progress.get('completed_generations')) is int:
            schema['search'] = dict(initial_population_size=preflight.get('initial_population_size'),
                                    model_evaluations=progress.get('model_evaluations'),
                                    completed_generations=progress['completed_generations'])
        return schema
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return None
