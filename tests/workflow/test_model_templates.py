"""MERIT forcing settings, RVIC domain templates and project environment paths."""

import configparser
import importlib.util
from pathlib import Path
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[2]
CONFIG_PATH = ROOT / 'preprocessing/met_forcing_prep/src/met_forcing_prep/config.py'
SPEC = importlib.util.spec_from_file_location('met_config_contract', CONFIG_PATH)
met_config = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = met_config
SPEC.loader.exec_module(met_config)


class MeritConfigTests(unittest.TestCase):
    def load(self, dataset='MERIT', temporal_mode='hourly'):
        parser = configparser.ConfigParser(interpolation=None)
        parser.read(ROOT / 'preprocessing/met_forcing_prep/configs/era5land_target.ini')
        if dataset is None:
            parser.remove_option('domain', 'elevation_dataset')
        else:
            parser['domain']['elevation_dataset'] = dataset
        parser['source']['temporal_mode'] = temporal_mode
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'basin.ini'
            with path.open('w') as handle:
                parser.write(handle)
            return met_config.load_config(path)

    def test_merit_explicit_and_default(self):
        for dataset in ('MERIT', 'merit', None):
            with self.subTest(dataset=dataset):
                self.assertEqual(self.load(dataset).domain.elevation_dataset, 'MERIT')

    def test_other_elevation_sources_rejected(self):
        with self.assertRaisesRegex(met_config.ConfigError, 'elevation_dataset must be MERIT'):
            self.load('OTHER_DEM')

    def test_invalid_era5land_temporal_mode_is_rejected(self):
        with self.assertRaisesRegex(met_config.ConfigError, 'temporal_mode must be hourly or daily'):
            self.load(temporal_mode='weekly')


class ModelTemplateTests(unittest.TestCase):
    def test_rvic_templates_share_domain_and_coordinate_contract(self):
        expected = {
            'FILE_NAME': 'parameters/rvic/domain.nc',
            'LONGITUDE_VAR': 'lon', 'LATITUDE_VAR': 'lat',
            'AREA_VAR': 'area', 'LAND_MASK_VAR': 'mask', 'FRACTION_VAR': 'frac',
        }
        for name in ('parameters.cfg', 'convolution.cfg'):
            with self.subTest(template=name):
                config = configparser.ConfigParser()
                config.read(ROOT / 'config/rvic' / name)
                for key, value in expected.items():
                    actual = config['DOMAIN'][key]
                    self.assertEqual(Path(actual) if key == 'FILE_NAME' else actual,
                                     Path(value) if key == 'FILE_NAME' else value)

    def test_installation_guide_matches_runtime_paths(self):
        config = configparser.ConfigParser()
        config.read(ROOT / 'tests/workflow/fixtures/basin.ini')
        guide = (ROOT / 'docs/setup/bootstrap.md').read_text(encoding='utf-8')
        for key in ('python', 'metsim_python'):
            prefix = Path(config['runtime'][key]).parent.parent.as_posix()
            self.assertIn(f'conda env create --prefix "$PWD/{prefix}"', guide)


if __name__ == '__main__':
    unittest.main()
