"""The river-network index reads the extent of the complete spatial-review figure."""
from contextlib import closing
import json
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

import shapely
from shapely.geometry import LineString

from backend.merit import MeritStore


class SpatialReviewNetworkTest(unittest.TestCase):
    def test_viewport_reads_all_reaches_from_intersecting_published_partitions(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            store = MeritStore.__new__(MeritStore)
            store.root = root
            store.display_cache = root
            store.pairs = {
                '10': {'bounds': (0, 0, 2, 2)},
                '20': {'bounds': (2, 0, 4, 2)},
                '30': {'bounds': (4, 0, 6, 2)},
            }
            store._manifest_stamp, store._manifest = None, {}
            published = {code: {'file': f'rivers-{code}-v1-{"0" * 20}.sqlite'} for code in store.pairs}
            (root/'display-manifest.json').write_text(json.dumps({
                'status': 'completed', 'merit_root': str(root), 'partitions': published,
            }))

            # Use more than one batch, including reaches without area and geometries touching only the viewport edge.
            inside = LineString([(0, .5), (2, .5)])
            touches_only = LineString([(0, 0), (1, 0)])
            for code, lines in [
                ('10', [(None, inside)] * 4097 + [(1, touches_only)]),
                ('20', [(0, LineString([(2, 0), (4, 2)]))]),
            ]:
                with closing(sqlite3.connect(root/published[code]['file'])) as db, db:
                    db.executescript("""
                        CREATE TABLE reaches(fid INTEGER PRIMARY KEY, area REAL, geometry BLOB);
                        CREATE VIRTUAL TABLE spatial USING rtree(fid,minx,maxx,miny,maxy);
                    """)
                    for fid, (area, geometry) in enumerate(lines):
                        west, south, east, north = geometry.bounds
                        db.execute('INSERT INTO reaches VALUES(?,?,?)', (fid, area, shapely.to_wkb(geometry)))
                        db.execute('INSERT INTO spatial VALUES(?,?,?,?,?)', (fid, west, east, south, north))

            with patch.object(store, 'source_files', side_effect=AssertionError('使用已发布的显示索引')):
                rendered = list(store.review_rivers((1, 0, 3, 1.5)))
            self.assertEqual(len(rendered), 4098)
            self.assertTrue(all(line.bounds == (1, .5, 2, .5) for line in rendered[:-1]))
            self.assertEqual(rendered[-1].bounds, (2, 0, 3, 1))
