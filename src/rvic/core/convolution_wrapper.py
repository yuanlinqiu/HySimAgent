# -*- coding: utf-8 -*-
'''
convolution_wrapper.py

ctypes wrapper for rvic_convolution.c

gcc -shared -o rvic_convolution.so rvic_convolution.c
'''

import os
from importlib.util import find_spec
import sysconfig
import numpy as np
import ctypes

SHAREDOBJECT = 'rvic_convolution' + sysconfig.get_config_var('EXT_SUFFIX')
# Locate the extension without importing it: it exposes a ctypes API, not PyInit.
_extension = find_spec('rvic_convolution')
if _extension is None or _extension.origin is None:
    raise ImportError('RVIC C extension not found; install this project and run '
                      'bash scripts/rvic/compile_cext.sh')
LIBPATH = os.path.dirname(_extension.origin)

try:
    _convolution = np.ctypeslib.load_library(SHAREDOBJECT, LIBPATH)
except ImportError as ie:
    print('error looking for shared object {0} in {1}'.format(SHAREDOBJECT,
                                                              LIBPATH))
    raise ImportError(ie)
except OSError as oe:
    print('error looking for shared object {0} in {1}'.format(SHAREDOBJECT,
                                                              LIBPATH))
    raise ImportError(oe)

_args = [ctypes.c_int,  # nsources
         ctypes.c_int,  # noutlets
         ctypes.c_int,  # subset_length
         ctypes.c_int,  # xsize
         np.ctypeslib.ndpointer(np.int32),  # source2outlet_ind
         np.ctypeslib.ndpointer(np.int32),  # source_y_ind
         np.ctypeslib.ndpointer(np.int32),  # source_x_ind
         np.ctypeslib.ndpointer(np.int32),  # source_time_offset
         np.ctypeslib.ndpointer(np.float64),  # unit_hydrograph
         np.ctypeslib.ndpointer(np.float64),  # aggrunin
         np.ctypeslib.ndpointer(np.float64)  # ring
         ]
_convolution.convolve.argtypes = _args
_convolution.convolve.restype = None

rvic_convolve = _convolution.convolve
