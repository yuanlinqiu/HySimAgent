from datetime import datetime, timezone
import json
from pathlib import Path


def read_calibration_progress(task_dir, stage, *, active, max_evaluations, archive_dir):
    """Summarize registered calibration trials from their small progress records."""
    checked_at = datetime.now(timezone.utc).isoformat()
    counts = dict(completed=0, failed=0, interrupted=0, running=0)
    result = dict(status='unavailable', search_evaluation_limit=max_evaluations, search_evaluations_counted=None,
                  **{f'{state}_evaluations': None for state in counts},
                  current_trials=None, cache_hits=None, best_reruns=None, current_best_rerun=None,
                  updated_at=None, checked_at=checked_at)
    latest = 0.0
    try:
        if max_evaluations is not None and (type(max_evaluations) is not int or max_evaluations <= 0):
            raise ValueError('Invalid calibration evaluation limit.')
        if not isinstance(stage, dict):
            raise ValueError('The calibration stage record is missing.')
        if not stage:
            result.update(status='not_started', search_evaluations_counted=0, current_trials=[],
                          **{f'{state}_evaluations': 0 for state in counts}, cache_hits=0, best_reruns=counts)
            return result

        task = Path(task_dir).resolve()
        stage_root = task/'stages/calibration'
        attempt = Path(stage.get('attempt') or stage_root)
        work = attempt/'work'
        if not attempt.is_relative_to(stage_root) or work.resolve() != work:
            raise ValueError("The calibration directory does not match the current Run's stage record.")
        reported = stage.get('outputs', {}).get('run_dir')
        if reported and Path(reported).resolve() != work:
            raise ValueError('The calibration artifact registration does not match the current attempt.')
        # Point basins write directly to this Run's archive; unified orchestration separates task and stage attempts.
        archive = Path(archive_dir)
        if attempt != stage_root:
            archive = archive/task.name/attempt.name

        def load(path, *, archived_trial=False):
            nonlocal latest
            resolved = path.resolve()
            if resolved != path and not (archived_trial and resolved == archive/path.relative_to(work)):
                raise ValueError('The calibration progress file does not match the registered location for this attempt.')
            value = json.loads(resolved.read_text(encoding='utf-8'))
            if not isinstance(value, dict):
                raise ValueError('The calibration progress file must be a JSON object.')
            latest = max(latest, resolved.stat().st_mtime)
            return value

        counter_path = work/'attempts.json'
        counter = load(counter_path)
        calls = counter.get('model_calls')
        if type(calls) is not int or calls < 0 or (max_evaluations is not None and calls > max_evaluations):
            raise ValueError('The calibration evaluation count does not match the registered limit.')
        # Trials count toward the budget before model inputs are prepared; ledger totals remain readable before details are complete.
        result['search_evaluations_counted'] = calls
        context = counter.get('context')
        if not isinstance(context, str) or not context:
            raise ValueError('The trial ledger is missing the calibration input identity.')
        live_stage = active and stage.get('status') in ('running', 'preparing', 'validating')

        def trial_status(path, purpose):
            row = load(path, archived_trial=True)
            status = row.get('status')
            # The numerical worker may stop after creating a directory; classify recovery records by directory and input identity.
            recovered = (status == 'interrupted' and 'purpose' not in row
                         and row.get('error') == 'interrupted_before_candidate_state')
            if row.get('context') != context or (row.get('purpose') != purpose and not recovered):
                raise ValueError('The trial does not match the current calibration inputs or evaluation type.')
            if status == 'complete':
                return 'completed'
            if status == 'running' and not live_stage:
                return 'interrupted'
            if status not in ('running', 'failed', 'interrupted'):
                raise ValueError('Invalid calibration trial status.')
            return status

        current = []
        for number in range(1, calls+1):
            trial = f'{number:06d}'
            state = trial_status(work/'trials'/trial/'trial.json', 'search')
            counts[state] += 1
            if state == 'running':
                current.append(trial)
        best = dict.fromkeys(counts, 0)
        current_best = None
        best_path = work/'best'
        if best_path.resolve() != best_path:
            raise ValueError('The best-parameter rerun directory does not match the registered location for this attempt.')
        for directory in best_path.glob('full_*'):
            if directory.name.removeprefix('full_').isdigit():
                state = trial_status(directory/'trial.json', 'best_full_rerun')
                best[state] += 1
                if state == 'running':
                    current_best = directory.name
        cache_path = work/'cache.json'
        hits = 0
        if cache_path.exists() or cache_path.is_symlink():
            cache = load(cache_path)
            hits = cache.get('hits')
            if cache.get('context') != context or type(hits) is not int or hits < 0:
                raise ValueError('The cache-hit record does not match the current calibration.')
        # A new evaluation may start during the read; wait for the next status query to return a consistent snapshot.
        if load(counter_path) != counter:
            result.update(status='updating', search_evaluations_counted=None,
                          reason='The calibration trial ledger is being updated.')
        elif best['running'] > 1 or (current and best['running']):
            result['reason'] = 'The active records for search trials and the best-parameter rerun are inconsistent; progress needs verification.'
        else:
            result.update(status='available', **{f'{state}_evaluations': n for state, n in counts.items()},
                          current_trials=current,
                          cache_hits=hits, best_reruns=best, current_best_rerun=current_best,
                          updated_at=datetime.fromtimestamp(latest, timezone.utc).isoformat())
    except (OSError, UnicodeError, json.JSONDecodeError, TypeError, AttributeError, RuntimeError) as error:
        result['reason'] = f'The calibration progress file is temporarily unreadable or incomplete ({type(error).__name__}).'
    except ValueError as error:
        result['reason'] = str(error)
    return result
