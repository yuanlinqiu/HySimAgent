"""Shared helpers for launching VIC simulations."""

import os
import re
import shlex
import subprocess


def _safe_prefix(value):
    return re.sub(r'[^A-Za-z0-9_.-]+', '_', value)


def _write_command_failure_log(proj_root, prefix, cmd, result, log_dir=None):
    log_dir = log_dir or os.path.join(proj_root, 'logs')
    os.makedirs(log_dir, exist_ok=True)
    path = os.path.join(log_dir, f'{_safe_prefix(prefix)}_failed_{os.getpid()}.log')
    with open(path, 'w', encoding='utf-8') as f:
        f.write(f'command: {shlex.join(cmd)}\n')
        f.write(f'exit_code: {result.returncode}\n\n')
        f.write('[stdout]\n')
        f.write(result.stdout or '')
        f.write('\n\n[stderr]\n')
        f.write(result.stderr or '')
        f.write('\n')
    return path


def run_vic_command(proj_root, vic_bin, global_param, log_prefix='vic',
                    failure_log_dir=None):
    """Run VIC locally and preserve the full output on failure."""
    launch_mode = os.environ.get('VIC_LAUNCH_MODE', 'direct').strip().lower()
    if launch_mode != 'direct':
        raise ValueError('VIC_LAUNCH_MODE must be direct')
    if os.environ.get('VIC_RUNNER', '').strip():
        raise ValueError('VIC_RUNNER is unsupported; configure the local VIC binary')
    cmd = [vic_bin, '-g', global_param]

    result = subprocess.run(cmd, cwd=proj_root, capture_output=True, text=True)
    if result.returncode != 0:
        output = (result.stderr or result.stdout or '').strip()
        last = output.split('\n')[-8:] if output else []
        fail_log = _write_command_failure_log(proj_root, log_prefix, cmd, result,
                                             log_dir=failure_log_dir)
        raise RuntimeError(
            f"VIC failed (exit={result.returncode}; cmd={shlex.join(cmd)}): "
            f"full log: {fail_log}; "
            f"{'; '.join(last)}")
