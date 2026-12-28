"""Verify the fixed-basin native D8 reader against real raster inputs."""
import json
from pathlib import Path
import tempfile
import unittest

import numpy as np
import rasterio
from rasterio.transform import array_bounds, from_origin
from shapely.geometry import box, mapping

from rvic_route_prep.basin_inputs import inventory_basin, read_native
from rvic_route_prep.fixed_config import load_fixed_config
from rvic_route_prep.utils import BuildError


class NativeDirectionTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix='fixed-native-direction-')
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.transform = from_origin(10, 40, .125, .125)

    def write(self, name, values, nodata=None):
        height, width = values.shape
        path = self.root / name
        with rasterio.open(path, 'w', driver='GTiff', width=width, height=height,
                           count=1, dtype=values.dtype, crs='EPSG:4326',
                           transform=self.transform, nodata=nodata) as dataset:
            dataset.write(values, 1)
        return path

    def read(self, direction, shape, *, native_bounds=None):
        self.write('area.tif', np.full(shape, 1, dtype=np.float32), nodata=-9999)
        bounds = array_bounds(*shape, self.transform)
        (self.root / 'basin.geojson').write_text(json.dumps(dict(
            type='FeatureCollection', features=[
                dict(type='Feature', properties={}, geometry=mapping(box(*bounds))),
            ],
        )))
        path = self.root / 'case.ini'
        path.write_text(f'''[case]
id = native-direction
run_id = test
[basin]
path = basin.geojson
[source]
dataset = merit_hydro
direction = {direction.name}
upstream_area = area.tif
encoding = arcgis
area_units = km2
''')
        config = load_fixed_config(path)
        inputs = inventory_basin(config, native_bounds=native_bounds or bounds)
        return read_native(inputs, config)

    def test_untagged_merit_byte_preserves_both_terminals(self):
        values = np.array([[0, 1, 2, 247, 255]], dtype=np.uint8)
        source = self.write('direction.tif', values)

        direction, _, valid, area_valid, transform = self.read(source, values.shape)

        np.testing.assert_array_equal(direction, [[0, 1, 2, 247, 255]])
        np.testing.assert_array_equal(valid, [[True, True, True, False, True]])
        self.assertTrue(area_valid.all())
        self.assertEqual(transform, self.transform)

    def test_byte_vrt_with_signed_nodata_metadata_masks_undefined_only(self):
        values = np.array([[0, 1, 2, 247, 255]], dtype=np.uint8)
        self.write('direction.tif', values)
        vrt = self.root / 'direction.vrt'
        vrt.write_text('''<VRTDataset rasterXSize="5" rasterYSize="1">
  <SRS>EPSG:4326</SRS>
  <GeoTransform>10, 0.125, 0, 40, 0, -0.125</GeoTransform>
  <VRTRasterBand dataType="Byte" band="1">
    <NoDataValue>-9</NoDataValue>
    <SimpleSource>
      <SourceFilename relativeToVRT="1">direction.tif</SourceFilename>
      <SourceBand>1</SourceBand>
      <SrcRect xOff="0" yOff="0" xSize="5" ySize="1"/>
      <DstRect xOff="0" yOff="0" xSize="5" ySize="1"/>
    </SimpleSource>
  </VRTRasterBand>
</VRTDataset>
''')

        direction, _, valid, _, _ = self.read(vrt, values.shape)

        np.testing.assert_array_equal(direction, [[0, 1, 2, 247, 255]])
        np.testing.assert_array_equal(valid, [[True, True, True, False, True]])

    def test_signed_merit_byte_preserves_valid_negative_codes(self):
        values = np.array([[0, -128, -1, -9, 2]], dtype=np.int8)
        source = self.write('direction.tif', values)

        direction, _, valid, _, _ = self.read(source, values.shape)

        np.testing.assert_array_equal(direction, [[0, 128, 255, 247, 2]])
        np.testing.assert_array_equal(valid, [[True, True, True, False, True]])

    def test_explicit_source_mask_is_preserved(self):
        values = np.array([[0, 1, 247, 255]], dtype=np.uint8)
        source = self.write('direction.tif', values, nodata=0)

        direction, _, valid, _, _ = self.read(source, values.shape)

        np.testing.assert_array_equal(direction, [[247, 1, 247, 255]])
        np.testing.assert_array_equal(valid, [[False, True, False, True]])

    def test_rejects_unmasked_illegal_code_with_source_pixel_details(self):
        values = np.ones((2, 5), dtype=np.uint8)
        values[1, 3:] = 3
        source = self.write('direction_bad.tif', values)
        # The bad pixel is (0, 2) in the requested crop and (1, 3) in the tile.
        cropped = (10.125, 39.75, 10.625, 39.875)

        with self.assertRaisesRegex(BuildError, 'Invalid.*ArcGIS D8 code') as caught:
            self.read(source, values.shape, native_bounds=cropped)

        detail = str(caught.exception)
        self.assertIn(source.name, detail)
        self.assertRegex(detail, r'\b2\s+pixels?\b')
        self.assertRegex(detail, r'(?:raw|value|code)[^;\n]*\b3\b')
        self.assertRegex(detail, r'\brow\b\s*[:=]?\s*1\b')
        self.assertRegex(detail, r'\bcol(?:umn)?\b\s*[:=]?\s*3\b')

    def test_larger_and_fractional_codes_cannot_be_truncated_to_d8(self):
        for dtype, invalid in ((np.int16, 257), (np.int16, -1), (np.float32, 1.5)):
            with self.subTest(value=invalid, dtype=dtype):
                values = np.array([[1, invalid, 2]], dtype=dtype)
                source = self.write('direction.tif', values)
                with self.assertRaisesRegex(BuildError, 'Invalid.*ArcGIS D8 code'):
                    self.read(source, values.shape)
