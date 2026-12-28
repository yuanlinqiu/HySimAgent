import sysconfig
from setuptools import setup, Extension

ext_suffix = sysconfig.get_config_var("EXT_SUFFIX")
rvic_convolution = Extension(
    name="rvic_convolution",
    sources=["src/rvic/clib/rvic_convolution.c"],
)

setup(
    ext_modules=[rvic_convolution],
    options={"egg_info": {"egg_base": "src"}},
)
