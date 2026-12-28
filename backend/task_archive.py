"""Server-owned task directories for a logical task and its numerical runs."""
from pathlib import Path
import json
import re
import uuid

from backend.codex_bridge import write_private


def validated_id(value):
    if not isinstance(value, str) or not re.fullmatch(r'[a-f0-9]{32}', value):
        raise ValueError('The task or numerical Run ID must be a 32-character identifier registered by the server.')
    return value


class TaskArchive:
    def __init__(self, root):
        root = Path(root)
        if not root.is_absolute() or root.resolve() != root:
            raise ValueError('The task archive root must be registered as an absolute path.')
        self.root = root

    def directory(self, logical_task_id, *, registered=True):
        target = self.root / validated_id(logical_task_id)
        manifest = target / 'task.json'
        if target.resolve() != target or manifest.is_symlink():
            raise ValueError('The task archive directory or registration file points to another location.')
        if registered:
            try:
                value = json.loads(manifest.read_text(encoding='utf-8'))
            except FileNotFoundError as error:
                raise ValueError('The registered task directory was not found.') from error
            if not isinstance(value, dict) or value.get('schema_version') != 1 or value.get('logical_task_id') != logical_task_id:
                raise ValueError('The task directory does not match the registered identity.')
        return target

    def reserve(self, request=None, *, logical_task_id=None):
        logical_task_id = validated_id(logical_task_id) if logical_task_id is not None else uuid.uuid4().hex
        target = self.directory(logical_task_id, registered=False)
        self.root.mkdir(parents=True, exist_ok=True, mode=0o700)
        try:
            target.mkdir(mode=0o700)
        except FileExistsError:
            return self.directory(logical_task_id)
        manifest = dict(schema_version=1, logical_task_id=logical_task_id)
        if request is not None:
            manifest['request'] = request
        write_private(target / 'task.json', manifest)
        return target

    def control_directory(self, logical_task_id, run_id, *, registered=True):
        target = self.directory(logical_task_id, registered=registered) / 'control' / validated_id(run_id)
        if target.resolve() != target:
            raise ValueError('The numerical execution directory points to another task.')
        return target
