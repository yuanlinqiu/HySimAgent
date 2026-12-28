"""Run and supervise the private Harness process for expert diagnostics."""
import codecs
from contextlib import contextmanager
from datetime import datetime, timezone
import fcntl
import os
from pathlib import Path
import signal
import subprocess
import threading
import time

from .harness_storage import write_record as write_private


def now():
    return datetime.now(timezone.utc).isoformat()


def identity(pid):
    fields = Path(f'/proc/{pid}/stat').read_text().rsplit(')', 1)[1].split()
    return dict(pid=pid, start_ticks=fields[19],
                boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip())


def alive(owner):
    try:
        return (identity(owner['pid']) == {key: owner[key] for key in ('pid', 'start_ticks', 'boot_id')} and
                Path(f"/proc/{owner['pid']}/stat").read_text().rsplit(')', 1)[1].split()[0] != 'Z')
    except (OSError, KeyError, TypeError, IndexError):
        return False


@contextmanager
def lock(path, *, wait=False):
    with Path(path).open('a') as stream:
        try:
            fcntl.flock(stream, fcntl.LOCK_EX | (0 if wait else fcntl.LOCK_NB))
        except BlockingIOError:
            raise ValueError('This launcher operation is already active') from None
        yield


def private_text(path, text):
    with Path(path).open('x', encoding='utf-8') as stream:
        os.chmod(path, 0o600)
        stream.write(text)


def redact(text, secrets):
    for secret in secrets:
        if secret:
            text = text.replace(secret, '[REDACTED]')
    return text


def run_harness(plan, directory, stop_path, timeout, max_log_mb):
    """Drain both pipes with bounded storage; keep provider keys out of saved logs."""
    directory = Path(directory)
    started = now()
    process = subprocess.Popen(plan['argv'], cwd=plan['cwd'], env=plan['env'],
        stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        start_new_session=True, close_fds=True)
    secrets = plan['secrets']
    receipt = dict(argv=plan['argv'], cwd=plan['cwd'], started_utc=started,
                   owner=identity(process.pid), execution_status='running', exit_code=None)
    write_private(directory / 'execution.json', receipt)
    exceeded = threading.Event()

    def drain(stream, target):
        decoder = codecs.getincrementaldecoder('utf-8')(errors='replace')
        hold = max([len(s) for s in secrets] + [1]) - 1
        pending, written = '', 0
        descriptor = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(descriptor, 'w', encoding='utf-8') as output:
            while True:
                data = stream.read1(4096)
                pending = redact(pending + decoder.decode(data, final=not data), secrets)
                size = max(0, len(pending) - hold) if data else len(pending)
                text, pending = pending[:size], pending[size:]
                written += len(text.encode('utf-8'))
                if written <= max_log_mb * 1024 * 1024:
                    output.write(text)
                    output.flush()
                else:
                    exceeded.set()
                if not data:
                    break
        stream.close()

    threads = [threading.Thread(target=drain, args=(stream, directory / name), daemon=True)
               for stream, name in ((process.stdout, 'stdout.jsonl'), (process.stderr, 'stderr.log'))]
    for thread in threads:
        thread.start()

    # Feeding stdin in a thread prevents a non-reading CLI from blocking the watchdog.
    def feed():
        try:
            process.stdin.write(plan['stdin'].encode())
            process.stdin.close()
        except (BrokenPipeError, OSError):
            pass
    threading.Thread(target=feed, daemon=True).start()
    deadline = time.monotonic() + timeout
    reason = None
    while process.poll() is None:
        if Path(stop_path).exists():
            reason = 'stopped'
        elif exceeded.is_set():
            reason = 'log_limit'
        elif time.monotonic() >= deadline:
            reason = 'timeout'
        if reason:
            break
        time.sleep(.1)
    if reason:
        try:
            os.killpg(process.pid, signal.SIGTERM)
            process.wait(timeout=3)
        except subprocess.TimeoutExpired:
            os.killpg(process.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
    process.wait()
    for thread in threads:
        thread.join(timeout=3)
    if exceeded.is_set() and reason is None:
        reason = 'log_limit'
    if any(thread.is_alive() for thread in threads) and reason is None:
        reason = 'output_incomplete'
    receipt.update(execution_status=reason or 'exited', exit_code=process.returncode, finished_utc=now())
    write_private(directory / 'execution.json', receipt)
    return receipt


if __name__ == '__main__':
    raise SystemExit('This module is for internal use by chat or expert diagnostics only.')
