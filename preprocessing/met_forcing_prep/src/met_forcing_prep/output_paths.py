"""Output safeguards shared by orchestration and standalone preprocessing."""
import os
from pathlib import Path


def ensure_writable_output(path):
    """Reject output under any configured read-only tree, including aliases."""
    roots = [Path(item).expanduser() for item in
             os.environ.get('HYSIMAGENT_READONLY_ROOTS', '').split(os.pathsep) if item]
    if any(not root.is_absolute() for root in roots):
        raise ValueError('HYSIMAGENT_READONLY_ROOTS requires absolute paths')

    def check(candidate, seen):
        # Refuse direct paths before querying a potentially remote mount.
        if any(candidate.is_relative_to(root) for root in roots):
            raise ValueError('Output under a read-only data source refused: ' + str(path))
        for parent in reversed((candidate, *candidate.parents)):
            if parent.is_symlink():
                if parent in seen:
                    raise ValueError('Output path contains a symlink loop: ' + str(path))
                target = parent.readlink()
                check(target if target.is_absolute() else parent.parent / target, seen | {parent})
        resolved = candidate.resolve()
        if any(resolved.is_relative_to(root.resolve()) for root in roots):
            raise ValueError('Output under a read-only data source refused: ' + str(path))

    check(Path(path).expanduser().absolute(), set())
