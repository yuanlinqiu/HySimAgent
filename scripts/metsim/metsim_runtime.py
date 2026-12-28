"""Require the MetSim source maintained by this checkout."""

from pathlib import Path


def load_metsim():
    expected = Path(__file__).resolve().parents[2] / 'src/metsim'
    install = ('Install with the configured MetSim interpreter: '
               'python -m pip install --no-deps --no-build-isolation -e src/metsim')
    try:
        import metsim
    except ImportError as exc:
        raise RuntimeError('Local MetSim or its Conda dependencies are unavailable. ' + install) from exc
    actual = Path(metsim.__file__).resolve().parent
    if actual != expected.resolve():
        raise RuntimeError(f'MetSim import points to {actual}; expected {expected}. ' + install)
    return metsim.MetSim
