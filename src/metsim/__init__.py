"""
MetSim global module
"""

from .metsim import MetSim

from . import _version
__upstream_version__ = _version.get_versions()['version']
__version__ = '2.4.4-x'
