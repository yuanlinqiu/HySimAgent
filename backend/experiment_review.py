"""Read the named experiment archive only when requested by the user in this turn."""
import base64
import codecs
from pathlib import Path
import re

from .tool_contracts import tool
from .workbench_registration import load_archive_root

REVIEW_TOOL = tool('experiment_review',
    'Review a historical batch explicitly selected by the user. Available when the user starts the request with /review-batch <batch-id> (the existing Chinese command is also supported). Omit path to list readable delivery files, or provide a relative path to read a selected file; use offset for pagination.',
    {'path': {'type': 'string'}, 'offset': {'type': 'integer', 'minimum': 0}})

# Authorization comes from the user's explicit instruction in this turn; tool arguments, model replies and automatic terminal notices cannot select batches.
def requested_batch(text):
    match = re.match(r'^\s*(?:/?复核批次|/review-batch)[\s：:]+[\x60“"]?([A-Za-z0-9][A-Za-z0-9_.-]{0,127})(?=$|[\s，。,:;：？?！!\x60”"])', text)
    return match.group(1) if match else None


def _review_file(relative):
    name = relative.name
    if any(part.startswith('.') for part in relative.parts):
        return False
    if name in {'README.md', '终态速览.md', 'delivery_acceptance.json', 'release_manifest.json',
                'batch_summary.json', 'pilot_summary.json'} and len(relative.parts) == 1:
        return True
    if relative.parts[0]=='index' and len(relative.parts)==2 and relative.suffix in {'.csv','.json'}:
        return True
    if relative.parts[0]=='billing' and len(relative.parts) in (2,3) and relative.suffix in {'.csv','.json'}:
        return True
    site_file = (len(relative.parts)==3 or (len(relative.parts)==4 and re.fullmatch(r'attempt_\d+', relative.parts[2])) or (len(relative.parts)==5 and relative.parts[2]=='attempts'))
    return (relative.parts[0] == 'sites' and site_file and name in {
        'P1_prompt.md', 'P5_prompt.md', 'dialogue.md', 'p1_dialogue.json', 'p5_dialogue.json',
        'P1_dialogue.json', 'P5_dialogue.json', 'p5_formal_receipt.json', 'independent_acceptance.json',
        'p1_usage.json', 'p5_usage.json', 'tool-trace.jsonl', 'numerical_status.json', 'numerical_result.json'})


def _published(batch):
    from json import loads
    manifest = batch/'release_manifest.json'
    if manifest.resolve()!=manifest or not manifest.is_file():
        return set()
    report = loads(manifest.read_bytes())
    rows = report.get('release_files', {})
    names = set(rows) if isinstance(rows, dict) else set()
    for row in report.get('files', []):
        if isinstance(row,dict) and isinstance(row.get('path'),str):
            names.add(row['path'])
    return {name for name in names if name and not Path(name).is_absolute()
            and not any(part.startswith('.') for part in Path(name).parts)}


def read_review(arguments, context, project):
    name = context.get('_requested_review_batch')
    if not isinstance(name, str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,127}', name):
        raise ValueError('No historical batch was specified for this turn. To review one, start the request with /review-batch <batch-id> <question>.')
    runs = load_archive_root(Path(project))
    if not runs:
        raise ValueError('No task archive location has been registered.')
    root = runs.parent / 'experiments'
    # Regular batches and development rounds reside under the experiment, formal group or development-round directory.
    candidates = [path for pattern in ('*/'+name, '*/formal/'+name, '*/development/*/'+name)
                  for path in root.glob(pattern)
                  if path.is_dir() and path.resolve() == path
                  and ((path/'sites').is_dir() or (path/'release_manifest.json').is_file())]
    if len(candidates) != 1:
        raise ValueError('No unique registered batch matched. Check the batch ID.')
    batch = candidates[0]
    reviews = batch.parent/'operations'/name/'answer_reviews'
    published = _published(batch)
    relative = arguments.get('path')
    offset = arguments.get('offset', 0)
    if type(offset) != int or offset < 0:
        raise ValueError('offset must be a nonnegative integer.')
    if relative is None:
        # Scan only known directory levels, skipping raw session environments and large numerical files.
        patterns = ['*', 'index/*', 'billing/*', 'billing/*/*', 'sites/*/*', 'sites/*/attempt_*/*', 'sites/*/attempts/*/*']
        files = sorted(str(f.relative_to(batch)) for pattern in patterns for f in batch.glob(pattern)
                       if _review_file(f.relative_to(batch)) and f.is_file() and f.resolve() == f)
        files = sorted(set(files) | published)
        if reviews.is_dir() and reviews.resolve()==reviews:
            files.extend('answer_reviews/'+f.name for f in sorted(reviews.glob('*.json')) if f.is_file() and f.resolve()==f)
        return dict(batch=name, files=files[offset:offset+100], total=len(files),
                    next_offset=offset+100 if offset+100 < len(files) else None)
    if not isinstance(relative, str) or not relative or len(relative)>1024:
        raise ValueError('Specify a file path relative to this batch.')
    rel = Path(relative)
    if not rel.parts:
        raise ValueError('Specify a file path.')
    supplemental = len(rel.parts)==2 and rel.parts[0]=='answer_reviews' and rel.suffix=='.json' and not rel.name.startswith('.')
    target = reviews/rel.name if supplemental else batch/rel
    if rel.is_absolute() or '..' in rel.parts or not (supplemental or rel.as_posix() in published or _review_file(rel)) or target.resolve()!=target or not target.is_file():
        raise ValueError("The selected file is not among this batch's readable deliverables.")
    size = target.stat().st_size
    with target.open('rb') as stream:
        stream.seek(min(offset, size))
        data = stream.read(16000)
    # Page by byte offset without splitting Chinese characters between adjacent pages.
    if rel.suffix.lower() not in {'.md','.csv','.tsv','.txt','.json','.jsonl','.log','.yaml','.yml','.toml','.ini','.py','.html','.svg'}:
        return dict(batch=name,path=rel.as_posix(),size=size,encoding='base64',data=base64.b64encode(data).decode('ascii'),
                    next_offset=offset+len(data) if offset+len(data)<size else None)
    decoder = codecs.getincrementaldecoder('utf-8')(errors='replace')
    text = decoder.decode(data, final=offset+len(data)>=size)
    consumed = len(data)-len(decoder.getstate()[0])
    return dict(batch=name, path=rel.as_posix(), text=text,
                next_offset=offset+consumed if offset+consumed<size else None)
