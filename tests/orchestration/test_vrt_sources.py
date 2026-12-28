"""VRT source inventories bind local raster archives without extracting them."""
import hashlib
import io
import os
from pathlib import Path
import sys
import tarfile
import tempfile
import unittest
from unittest.mock import patch
import xml.etree.ElementTree as ET

import numpy as np
import rasterio
from rasterio.io import MemoryFile

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'scripts/orchestration'))
import engine
import request as model


MEMBER = 'tiles/elevation.tif'


def raster_bytes(value):
    with MemoryFile() as memory:
        with memory.open(driver='GTiff', width=2, height=2, count=1, dtype='uint8',
                         crs='EPSG:4326', transform=rasterio.transform.from_origin(1, 2, .01, .01)) as dataset:
            dataset.write(np.full((2, 2), value, dtype=np.uint8), 1)
        return memory.read()


def write_tar(path, value=1):
    payload = raster_bytes(value)
    with tarfile.open(path, 'w:') as archive:
        member = tarfile.TarInfo(MEMBER)
        member.size = len(payload)
        archive.addfile(member, io.BytesIO(payload))


def write_vrt(path, source, relative=False):
    path.parent.mkdir(parents=True, exist_ok=True)
    root = ET.Element('VRTDataset', rasterXSize='2', rasterYSize='2')
    ET.SubElement(root, 'SRS').text = 'EPSG:4326'
    ET.SubElement(root, 'GeoTransform').text = '1,0.01,0,2,0,-0.01'
    band = ET.SubElement(root, 'VRTRasterBand', dataType='Byte', band='1')
    simple = ET.SubElement(band, 'SimpleSource')
    ET.SubElement(simple, 'SourceFilename', relativeToVRT='1' if relative else '0').text = str(source)
    ET.SubElement(simple, 'SourceBand').text = '1'
    ET.ElementTree(root).write(path, encoding='utf-8')


class VrtSourceTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix='vic-vrt-sources-')
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.folder = self.root/'dem'
        self.folder.mkdir()
        paths = {}
        for name in ('source_parameters', 'source_domain'):
            path = self.root/(name+'.nc')
            path.write_bytes(b'parameter-source-fixture')
            paths[name] = str(path)
        executable = self.root/'runtime/bin/python'
        executable.parent.mkdir(parents=True)
        executable.write_bytes(b'runtime fingerprint fixture, never executed')
        self.request = dict(task='simulate', profiles=dict(parameters=dict(paths=paths,
            snow_bands=dict(dem_root=str(self.folder), dem_pattern='*.vrt'))),
            runtime=dict(parameters_python=str(executable)), resources=dict(threads=1),
            data_versions=dict(vicglobal='synthetic', merit_dem='synthetic'),
            source_verification=dict(mode='metadata'), forcing=dict(mode='run'))
        self.archive = self.root/'elevation.tar'

    def test_nested_vrt_binds_one_tar_and_reads_original_pixels(self):
        write_tar(self.archive, 7)
        inner = self.folder/'nested/inner.vrt'
        outer = self.folder/'outer.vrt'
        another = self.folder/'another.vrt'
        write_vrt(inner, f'/vsitar/{self.archive}/{MEMBER}')
        write_vrt(outer, 'nested/inner.vrt', relative=True)
        write_vrt(another, f'/vsitar/{self.archive}/{MEMBER}')
        with patch.object(model.tarfile, 'open', wraps=tarfile.open) as opened:
            sources = model.source_files(self.request, 'parameters')
        self.assertEqual(opened.call_count, 1)
        self.assertTrue({str(self.archive), str(inner), str(outer), str(another)} <= set(sources))
        self.assertEqual(sources.count(str(self.archive)), 1)
        self.assertFalse(any('/vsitar/' in path for path in sources))
        with rasterio.open(outer) as dataset:
            self.assertTrue(np.all(dataset.read(1) == 7))
        self.assertFalse((self.root/'tiles').exists())

    def test_tar_byte_change_invalidates_signature_with_unchanged_vrt(self):
        vrt = self.folder/'elevation.vrt'
        write_tar(self.archive, 1)
        write_vrt(vrt, f'/vsitar/{self.archive}/{MEMBER}')
        with patch.object(engine, 'ROOT', self.root/'checkout'), patch.object(engine, 'configs', return_value={}):
            before = engine.signature(self.request, 'parameters', {})
            original_vrt = hashlib.sha256(vrt.read_bytes()).hexdigest()
            stat = self.archive.stat()
            write_tar(self.archive, 2)
            os.utime(self.archive, ns=(stat.st_atime_ns, stat.st_mtime_ns))
            self.assertEqual(self.archive.stat().st_size, stat.st_size)
            after = engine.signature(self.request, 'parameters', {})
        self.assertEqual(hashlib.sha256(vrt.read_bytes()).hexdigest(), original_vrt)
        self.assertEqual(before['sources'][str(vrt)], after['sources'][str(vrt)])
        self.assertNotEqual(before['sources'][str(self.archive)]['sha256'], after['sources'][str(self.archive)]['sha256'])
        self.assertNotEqual(before, after)

    def test_ordinary_relative_and_nested_vrt_sources_still_work(self):
        raster = self.folder/'tiles/elevation.tif'
        raster.parent.mkdir()
        raster.write_bytes(raster_bytes(9))
        inner, outer = self.folder/'nested/inner.vrt', self.folder/'outer.vrt'
        write_vrt(inner, '../tiles/elevation.tif', relative=True)
        write_vrt(outer, 'nested/inner.vrt', relative=True)
        self.assertTrue({str(raster), str(inner), str(outer)} <= set(model.source_files(self.request, 'parameters')))
        with rasterio.open(outer) as dataset:
            self.assertTrue(np.all(dataset.read(1) == 9))

    def test_unsafe_or_unsupported_virtual_sources_are_rejected(self):
        write_tar(self.archive)
        references = [
            '/vsitar/https://example.invalid/elevation.tar/tiles/elevation.tif',
            '/vsitar//vsicurl/https://example.invalid/elevation.tar/tiles/elevation.tif',
            '/vsitar///server/share/elevation.tar/tiles/elevation.tif',
            f'/vsitar/{self.archive}/../elevation.tif',
            f'/vsitar/{self.archive}//tiles/elevation.tif',
            f'/vsitar/{self.root}/../elevation.tar/tiles/elevation.tif',
            f'/vsitar/{self.archive}/nested/source.vrt',
            f'/vsizip/{self.archive}/tiles/elevation.tif',
        ]
        for reference in references:
            with self.subTest(reference=reference):
                write_vrt(self.folder/'elevation.vrt', reference)
                with self.assertRaisesRegex(model.RequestError, 'VRT'):
                    model.source_files(self.request, 'parameters')

    def test_tar_member_must_exist_unambiguously_as_a_regular_raster(self):
        for fault in ('missing', 'symlink', 'duplicate', 'relative_flag'):
            with self.subTest(fault=fault):
                write_tar(self.archive)
                member_name = MEMBER
                if fault == 'missing':
                    member_name = 'tiles/missing.tif'
                elif fault in ('symlink', 'duplicate'):
                    with tarfile.open(self.archive, 'a:') as stream:
                        member_name = 'tiles/linked.tif' if fault == 'symlink' else MEMBER
                        item = tarfile.TarInfo(member_name)
                        item.type, item.linkname = tarfile.SYMTYPE, '../outside.tif'
                        stream.addfile(item)
                write_vrt(self.folder/'elevation.vrt', f'/vsitar/{self.archive}/{member_name}',
                          relative=fault == 'relative_flag')
                with self.assertRaisesRegex(model.RequestError, 'VRT'):
                    model.source_files(self.request, 'parameters')


if __name__ == '__main__':
    unittest.main()
