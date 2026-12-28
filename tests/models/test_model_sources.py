"""Reject foreign MetSim imports and invalidate reuse after model source edits."""

from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts/metsim'))
sys.path.insert(0, str(ROOT / 'scripts/orchestration'))
sys.path.insert(0, str(ROOT / 'scripts/workflow'))
import metsim_runtime
import engine
import run_simulation


def test_metsim_accepts_this_checkout(monkeypatch):
    model = object()
    monkeypatch.setitem(sys.modules, 'metsim', SimpleNamespace(
        __file__=str(ROOT / 'src/metsim/__init__.py'), MetSim=model))
    assert metsim_runtime.load_metsim() is model


@pytest.mark.parametrize('location', ['site-packages/metsim', 'other-checkout/src/metsim'])
def test_metsim_rejects_original_and_other_checkouts(tmp_path, monkeypatch, location):
    monkeypatch.setitem(sys.modules, 'metsim', SimpleNamespace(
        __file__=str(tmp_path / location / '__init__.py'), MetSim=object()))
    with pytest.raises(RuntimeError, match='MetSim import points to'):
        metsim_runtime.load_metsim()


def test_missing_metsim_explains_local_install(monkeypatch):
    monkeypatch.setitem(sys.modules, 'metsim', None)
    with pytest.raises(RuntimeError, match='-e src/metsim'):
        metsim_runtime.load_metsim()


@pytest.mark.parametrize('stage,package', [('forcing', 'metsim'),
                                          ('simulation', 'metsim'),
                                          ('routing', 'rvic')])
def test_model_source_changes_invalidate_stage_signature(tmp_path, monkeypatch, stage, package):
    monkeypatch.setattr(engine, 'ROOT', tmp_path)
    monkeypatch.setattr(engine, 'configs', lambda *args: {})
    monkeypatch.setattr(engine, 'source_files', lambda *args: [])
    source = tmp_path / 'src' / package / 'physics.py'
    source.parent.mkdir(parents=True)
    source.write_text('value = 1\n')
    request = dict(resources={'threads': 1}, source_verification={'mode': 'metadata'},
                   data_versions={'era5land': 'test', 'routing': 'test'},
                   forcing={'mode': 'run'}, time_policy={},
                   runtime={k: sys.executable for k in
                            ('python', 'metsim_python', 'vic_binary', 'routing_python')})
    before = engine.signature(request, stage, {})
    source.write_text('value = 2\n')
    after = engine.signature(request, stage, {})
    assert before['code'][str(source)]['sha256'] != after['code'][str(source)]['sha256']


def test_relocated_rvic_extension_performs_convolution():
    import numpy as np
    import rvic
    from rvic.core.convolution_wrapper import rvic_convolve
    assert Path(rvic.__file__).resolve().parent == ROOT / 'src/rvic'
    indices = lambda values: np.array(values, dtype=np.int32)
    hydrograph = np.array([[.25, .5], [.75, .5]], dtype=np.float64)
    runoff = np.array([[4., 8.]], dtype=np.float64)
    ring = np.zeros((3, 1), dtype=np.float64)
    rvic_convolve(2, 1, 2, 2, indices([0, 0]), indices([0, 0]),
                  indices([0, 1]), indices([0, 1]), hydrograph, runoff, ring)
    np.testing.assert_array_equal(ring[:, 0], [1., 7., 4.])


def test_simulation_child_receives_plot_font_without_stale_model_settings(tmp_path, monkeypatch):
    font = tmp_path / 'plot-font.ttf'
    monkeypatch.setenv('VIC_PLOT_FONT', str(font))
    monkeypatch.setenv('VIC_GLOBAL_PARAM', '/stale/global.txt')
    config = {'runtime': {'python': sys.executable, 'threads': '1', 'launch_mode': 'direct'}}
    result = subprocess.run([sys.executable, '-c',
        'import os; assert "VIC_GLOBAL_PARAM" not in os.environ; '
        'print(os.environ["VIC_PLOT_FONT"])'],
        env=run_simulation.runtime_env(config), capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == str(font)


def test_environment_preflight_rejects_unusable_plot_font(tmp_path, monkeypatch):
    font = tmp_path / 'invalid-font.ttf'
    font.write_bytes(b'not a font')
    monkeypatch.setenv('VIC_PLOT_FONT', str(font))
    config = {'runtime': {'python': sys.executable, 'threads': '1', 'launch_mode': 'direct'},
              'vic': {'binary': sys.executable}, 'forcing': {'mode': 'reuse'}}
    with pytest.raises(subprocess.CalledProcessError) as error:
        run_simulation.check_environment(config)
    assert 'font' in error.value.stderr.lower()
