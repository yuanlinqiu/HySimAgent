"""Discover logical CPUs available to the calibration process at execution."""
from __future__ import annotations

import os
from pathlib import Path
import re


def _cgroup_cpu_limits(proc=Path('/proc/self')):
    """Read CPU quotas for the current cgroup and its mounted ancestors."""
    try:
        groups = dict((controllers, path) for _, controllers, path in
                      (line.split(':', 2) for line in (proc/'cgroup').read_text().splitlines()))
        mounts = (proc/'mountinfo').read_text().splitlines()
    except OSError:
        return

    def unescape(raw):
        return re.sub(r'\\([0-7]{3})', lambda match: chr(int(match[1], 8)), raw)

    for line in mounts:
        mount, filesystem = line.split(' - ', 1)
        fstype, _, options = filesystem.split()
        if fstype == 'cgroup2':
            group = groups.get('')
        elif fstype == 'cgroup' and 'cpu' in options.split(','):
            group = next((path for controllers, path in groups.items() if 'cpu' in controllers.split(',')), None)
        else:
            continue
        if group is None:
            continue
        root, location = map(lambda p: Path(unescape(p)), mount.split()[3:5])
        group = Path(group)
        if not group.is_relative_to(root):
            continue
        path = location/group.relative_to(root)
        while path.is_relative_to(location):
            try:
                if fstype == 'cgroup2':
                    quota, period = (path/'cpu.max').read_text().split()
                    if quota != 'max':
                        yield max(1, int(quota)//int(period))
                else:
                    quota = int((path/'cpu.cfs_quota_us').read_text())
                    if quota > 0:
                        yield max(1, quota//int((path/'cpu.cfs_period_us').read_text()))
            except OSError:
                pass
            if path == location:
                break
            path = path.parent


def available_cpu_threads():
    try:
        count = len(os.sched_getaffinity(0))
    except (AttributeError, OSError):
        count = os.cpu_count() or 1
    return min([count, *_cgroup_cpu_limits()])
