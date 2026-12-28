"""Read-only MERIT map queries; derived display cache is separate from source data."""
from __future__ import annotations

from contextlib import closing
import hashlib
import fcntl
import gzip
import io
import json
import math
from pathlib import Path
import re
import shutil
import sqlite3
import struct
import sys
import threading
import time
import zipfile
import uuid

import numpy as np
import pyogrio
from pyogrio.raw import read
from pyproj import CRS, Transformer
import shapely
from shapely.geometry import Point, mapping
from shapely.ops import transform

from rvic_route_prep.merit_input_prep import assemble_vectors, vector_records
from rvic_route_prep import merit_input_prep as spatial_assembly


REACH_SEARCH_RADIUS_M = 5000
REACH_AREA_RELATIVE_TOLERANCE = .10


class QueryError(ValueError):
    pass


def intersects(a, b):
    return a[0] <= b[2] and a[2] >= b[0] and a[1] <= b[3] and a[3] >= b[1]


def collection(features=()):
    return {"type": "FeatureCollection", "features": list(features)}


def feature(geometry, **properties):
    return {"type": "Feature", "geometry": mapping(geometry), "properties": properties}


def signature(paths):
    facts = [(str(p), p.stat().st_size, p.stat().st_mtime_ns) for p in paths]
    return hashlib.sha256(json.dumps(facts).encode()).hexdigest()[:20]


def cache_root(config, field, fallback):
    value = config.get(field)
    if value is None:
        return fallback
    if not isinstance(value, str) or not value.strip() or not Path(value).expanduser().is_absolute():
        raise QueryError(f'{field} must be an absolute path.')
    return Path(value).expanduser().resolve()


def cache_roots(config, default):
    data = cache_root(config, 'data_cache_root', Path(default).resolve())
    return data, cache_root(config, 'display_cache_root', data)


class MeritStore:
    def __init__(self, config, cache, *, data_cache_default=None, config_path=None):
        self.config = config
        self.config_path = Path(config_path) if config_path is not None else None
        self.root = Path(config["merit_root"]).expanduser().resolve(strict=True)
        self.cache = Path(cache).resolve()
        self.data_cache, self.display_cache = cache_roots(config, data_cache_default or self.cache)
        self.cache.mkdir(parents=True, exist_ok=True)
        self.data_cache.mkdir(parents=True, exist_ok=True)
        self.display_cache.mkdir(parents=True, exist_ok=True)
        self.lock = threading.RLock()
        self.tables = {}
        self.pairs = {}
        self.status = "ready"
        self.cache_stats = {}
        self._overview_checked = 0
        self._overview_target = None
        self._manifest_stamp = None
        self._manifest = {}
        for river in sorted(self.root.glob('riv_pfaf_*.shp')):
            match = re.fullmatch(r'riv_pfaf_(\d{2})_(.+)\.shp', river.name)
            if not match:
                continue
            cat = river.with_name('cat_' + river.name[4:])
            if not cat.is_file():
                continue
            with river.open('rb') as handle:
                header = handle.read(100)
            if len(header) != 100 or struct.unpack_from('>i', header)[0] != 9994:
                raise QueryError('Invalid MERIT shapefile header')
            self.pairs[match[1]] = {
                'rivers': str(river), 'catchments': str(cat),
                'bounds': struct.unpack_from('<4d', header, 36),
            }
        if not self.pairs:
            raise QueryError('No matching MERIT reach and catchment polygon files were found.')

    def source_files(self, code, both=False):
        keys = ('rivers', 'catchments') if both else ('rivers',)
        files = []
        for key in keys:
            path = Path(self.pairs[code][key])
            files.extend(path.with_suffix(ext) for ext in ('.shp', '.shx', '.dbf', '.prj', '.cpg')
                         if path.with_suffix(ext).is_file())
        return files

    def display_manifest(self):
        """Published display version; viewport reads never stat the remote sources."""
        path = self.display_cache / 'display-manifest.json'
        if not path.is_file():
            return {}
        stamp = path.stat().st_mtime_ns
        if stamp != self._manifest_stamp:
            manifest = json.loads(path.read_text(encoding='utf-8'))
            self._manifest = manifest if (manifest.get('status') == 'completed'
                and manifest.get('merit_root') == str(self.root)
                and set(manifest.get('partitions', {})) == set(self.pairs)) else {}
            self._manifest_stamp = stamp
        return self._manifest

    def published_path(self, name, pattern):
        if not isinstance(name, str) or not re.fullmatch(pattern, name):
            return None
        path = self.display_cache / name
        return path if path.is_file() else None

    def db(self, code, validate=True):
        """One sequential source read, then indexed, simplified local display geometry."""
        if not validate:
            entry = self.display_manifest().get('partitions', {}).get(code, {})
            path = self.published_path(entry.get('file'), rf'rivers-{code}-v1-[a-f0-9]{{20}}\.sqlite')
            if path:
                return path
        sources = self.source_files(code)
        stamp = signature(sources)
        target = self.display_cache / f'rivers-{code}-v1-{stamp}.sqlite'
        if target.is_file():
            return target
        with self.lock, target.with_suffix('.lock').open('a') as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            if target.is_file():
                return target
            self.status = f'indexing:{code}'
            started = time.monotonic()
            temp = target.with_suffix(f'.{uuid.uuid4().hex}.building')
            try:
                # A memory ZIP avoids tens of thousands of small random NAS reads.
                # Full source geometry is transient; only a simplified display copy is cached.
                buffer = io.BytesIO()
                with zipfile.ZipFile(buffer, 'w', compression=zipfile.ZIP_STORED) as archive:
                    for path in sources:
                        archive.writestr(path.name, path.read_bytes())
                payload = buffer.getvalue()
                meta, fids, raw, arrays = read(payload, columns=['COMID', 'NextDownID', 'uparea'],
                                              return_fids=True, force_2d=True)
                del payload, buffer
                source_crs = meta.get('crs') or self.config.get('crs_if_missing')
                if not source_crs:
                    raise QueryError('The river network has no coordinate system. Set crs_if_missing using the source metadata.')
                if CRS.from_user_input(source_crs) != CRS.from_epsg(4326):
                    raise QueryError('The river network must use WGS84.')
                props = dict(zip(meta['fields'], arrays))
                if not np.all(props['COMID'] // 1000000 == int(code)):
                    raise QueryError('The COMID does not match the local partition ID.')
                geoms = shapely.from_wkb(raw)
                if np.any(shapely.is_empty(geoms)) or np.any(shapely.is_missing(geoms)):
                    raise QueryError('The river network contains empty geometry.')
                bounds = shapely.bounds(geoms)
                display = shapely.to_wkb(shapely.simplify(geoms, .0005, preserve_topology=True))
                del raw, geoms
                with closing(sqlite3.connect(temp)) as connection, connection:
                    connection.executescript('''
                        DROP TABLE IF EXISTS reaches; DROP TABLE IF EXISTS spatial;
                        CREATE TABLE reaches(fid INTEGER PRIMARY KEY, comid INTEGER UNIQUE,
                            nextdown INTEGER, area REAL, geometry BLOB);
                        CREATE VIRTUAL TABLE spatial USING rtree(fid, minx, maxx, miny, maxy);
                        CREATE INDEX area_index ON reaches(area);
                    ''')
                    connection.executemany('INSERT INTO reaches VALUES(?,?,?,?,?)',
                        ((int(fid), int(cid), int(down), float(area), bytes(wkb))
                         for fid, cid, down, area, wkb in zip(fids, props['COMID'],
                             props['NextDownID'], props['uparea'], display)))
                    connection.executemany('INSERT INTO spatial VALUES(?,?,?,?,?)',
                        ((int(fid), float(b[0]), float(b[2]), float(b[1]), float(b[3]))
                         for fid, b in zip(fids, bounds)))
                if signature(sources) != stamp:
                    raise QueryError('The source data changed during indexing. Try again.')
                temp.replace(target)
                self.cache_stats[code] = {'seconds': round(time.monotonic()-started, 3),
                                         'bytes': target.stat().st_size, 'features': len(fids)}
                print(json.dumps({'display_cache': code, **self.cache_stats[code]}), file=sys.stderr, flush=True)
                return target
            finally:
                temp.unlink(missing_ok=True)
                self.status = 'ready'

    def overview_path(self, refresh=False):
        # Used during preparation, never on the hot viewport-query path.
        if refresh or time.monotonic() - self._overview_checked >= 60 or self._overview_target is None:
            stamps = {code: signature(self.source_files(code)) for code in self.pairs}
            stamp = hashlib.sha256(json.dumps(stamps, sort_keys=True).encode()).hexdigest()[:20]
            self._overview_target = self.display_cache / f'overview-v1-{stamp}.sqlite'
            self._overview_checked = time.monotonic()
        return self._overview_target

    def prepare_overview(self):
        """Build one small, indexed global layer from immutable display partitions."""
        databases = {code: self.db(code) for code in self.pairs}
        stamps = {code: path.stem.rsplit('-', 1)[1] for code, path in databases.items()}
        stamp = hashlib.sha256(json.dumps(stamps, sort_keys=True).encode()).hexdigest()[:20]
        target = self.display_cache / f'overview-v1-{stamp}.sqlite'
        if self.overview_path(refresh=True) != target:
            raise QueryError('The source data changed after partition preparation. Rebuild the display cache.')
        with target.with_suffix('.lock').open('a') as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            if target.is_file():
                return target
            temp = target.with_suffix(f'.{uuid.uuid4().hex}.building')
            try:
                with closing(sqlite3.connect(temp)) as output, output:
                    output.executescript('''
                        CREATE TABLE reaches(comid INTEGER PRIMARY KEY, code TEXT, fid INTEGER,
                            nextdown INTEGER, area REAL, geometry BLOB);
                        CREATE VIRTUAL TABLE spatial USING rtree(comid, minx, maxx, miny, maxy);
                        CREATE INDEX area_index ON reaches(area);
                    ''')
                    for code, path in databases.items():
                        with closing(sqlite3.connect(f'file:{path}?mode=ro', uri=True)) as source, source:
                            rows = source.execute('''SELECT r.comid,r.fid,r.nextdown,r.area,r.geometry,
                                s.minx,s.maxx,s.miny,s.maxy FROM reaches r JOIN spatial s USING(fid)
                                WHERE r.area>=5000''').fetchall()
                        if not rows:
                            continue
                        geoms = shapely.from_wkb([row[4] for row in rows])
                        display = shapely.to_wkb(shapely.simplify(geoms, .01, preserve_topology=True))
                        output.executemany('INSERT INTO reaches VALUES(?,?,?,?,?,?)',
                            ((row[0], code, row[1], row[2], row[3], bytes(wkb))
                             for row, wkb in zip(rows, display)))
                        output.executemany('INSERT INTO spatial VALUES(?,?,?,?,?)',
                            ((row[0], *row[5:]) for row in rows))
                if self.overview_path(refresh=True) != target:
                    raise QueryError('The source data changed while building the global overview. Try again.')
                temp.replace(target)
            finally:
                temp.unlink(missing_ok=True)
        return target

    def overview_rows(self, bounds, minimum_area, limit):
        entry = self.display_manifest().get('overview', {})
        path = self.published_path(entry.get('file'), r'overview-v1-[a-f0-9]{20}\.sqlite')
        path = path or self._overview_target
        if not path or not path.is_file():
            return self.rows(bounds, minimum_area, limit, display_only=True)
        with sqlite3.connect(f'file:{path}?mode=ro', uri=True) as connection:
            return connection.execute('''SELECT r.code,r.fid,r.comid,r.nextdown,r.area,r.geometry
                FROM spatial s JOIN reaches r USING(comid)
                WHERE s.minx<=? AND s.maxx>=? AND s.miny<=? AND s.maxy>=? AND r.area>=?
                ORDER BY r.area DESC LIMIT ?''',
                (bounds[2], bounds[0], bounds[3], bounds[1], minimum_area, limit)).fetchall()

    def rows(self, bounds, minimum_area=0, limit=2000, display_only=False):
        result = []
        for code, pair in self.pairs.items():
            if not intersects(pair['bounds'], bounds):
                continue
            with sqlite3.connect(f'file:{self.db(code, validate=not display_only)}?mode=ro', uri=True) as connection:
                records = connection.execute('''SELECT r.fid,r.comid,r.nextdown,r.area,r.geometry
                    FROM spatial s JOIN reaches r USING(fid)
                    WHERE s.minx<=? AND s.maxx>=? AND s.miny<=? AND s.maxy>=? AND r.area>=?
                    ORDER BY r.area DESC LIMIT ?''',
                    (bounds[2], bounds[0], bounds[3], bounds[1], minimum_area, limit)).fetchall()
                result.extend((code, *row) for row in records)
        return sorted(result, key=lambda row: row[4], reverse=True)

    def review_rivers(self, bounds):
        """Clip all registered MERIT display reaches to one spatial review panel."""
        view = shapely.box(*bounds)
        for code, pair in self.pairs.items():
            if not intersects(pair['bounds'], bounds):
                continue
            # Prefer published partition indexes; use the existing on-demand cache for unpublished partitions.
            path = self.db(code, validate=False)
            with closing(sqlite3.connect(f'file:{path}?mode=ro', uri=True)) as connection:
                rows = connection.execute("""SELECT r.geometry
                    FROM spatial s JOIN reaches r USING(fid)
                    WHERE s.minx<=? AND s.maxx>=? AND s.miny<=? AND s.maxy>=?""",
                    (bounds[2], bounds[0], bounds[3], bounds[1]))
                while batch := rows.fetchmany(4096):
                    clipped = shapely.intersection(shapely.from_wkb([row[0] for row in batch]), view)
                    for geometry in clipped:
                        # Clipping can produce both lines and points; pass only drawable lines to plotting.
                        parts = geometry.geoms if geometry.geom_type == 'GeometryCollection' else (geometry,)
                        yield from (part for part in parts
                                    if not part.is_empty and part.geom_type in ('LineString', 'MultiLineString'))

    def map_data(self, bounds, zoom, include_units):
        started = time.monotonic()
        minimum = (100000 if zoom < 3 else 50000 if zoom < 4 else 20000 if zoom < 5
                   else 5000 if zoom < 6 else 1500 if zoom < 8
                   else 300 if zoom < 9 else 60 if zoom < 10 else 0)
        rows = (self.overview_rows(bounds, minimum, 2001) if zoom < 6
                else self.rows(bounds, minimum, 2001, display_only=True))
        limited = len(rows) > 2000
        rows = rows[:2000]
        tolerance = max(.0005, 360 / (256 * 2**zoom) * .35)
        view = shapely.box(*bounds)
        geometry = shapely.intersection(shapely.simplify(shapely.from_wkb([row[5] for row in rows]), tolerance), view)
        rivers = collection(feature(geom, COMID=row[2], NextDownID=row[3], uparea_km2=row[4])
                            for row, geom in zip(rows, geometry)
                            if not geom.is_empty and geom.geom_type in ('LineString', 'MultiLineString'))
        units = []
        if include_units and zoom >= 10:
            by_partition = {}
            for row in rows[:250]:
                by_partition.setdefault(row[0], set()).add(row[2])
            for code, wanted in by_partition.items():
                path = self.pairs[code]['catchments']
                fids, _, attrs, _ = vector_records(path, ['COMID'], missing_crs=self.config['crs_if_missing'])
                chosen = fids[np.isin(attrs['COMID'], list(wanted))]
                _, geometry, attrs, _ = vector_records(path, ['COMID'], fids=chosen.tolist(), geometry=True,
                    missing_crs=self.config['crs_if_missing'])
                units.extend(feature(shapely.simplify(shapely.from_wkb(g), tolerance), COMID=int(cid))
                    for g, cid in zip(geometry, attrs['COMID']))
        return {'rivers': rivers, 'units': collection(units), 'limited': limited,
                'minimum_area_km2': minimum, 'seconds': round(time.monotonic()-started, 3),
                'message': 'Zoom in to see catchment polygons.' if include_units and zoom < 10 else ''}

    def locate(self, lon, lat, *, all_candidates=False, preferred_comid=None):
        """Snap against exact MERIT geometries and retain all candidates for scientific screening."""
        radius = REACH_SEARCH_RADIUS_M
        dy = radius / 110000
        dx = radius / (110000 * math.cos(math.radians(abs(lat) + dy)))
        west, east = lon - dx, lon + dx
        # Both sides of the antimeridian belong to the search circle; index bounding boxes of unsimplified reaches.
        longitude_ranges = [(max(west, -180), min(east, 180))]
        if west < -180:
            longitude_ranges.append((west + 360, 180))
        if east > 180:
            longitude_ranges.append((-180, east - 360))
        windows = [(a, lat-dy, b, lat+dy) for a, b in longitude_ranges]
        codes = sorted(code for code, pair in self.pairs.items()
                       if any(intersects(pair['bounds'], bounds) for bounds in windows))
        source_stamps = {code: signature(self.source_files(code)) for code in codes}
        fids_by_code = {code: set() for code in codes}
        for code in codes:
            path = self.db(code)
            with closing(sqlite3.connect(f'file:{path}?mode=ro', uri=True)) as connection:
                for bounds in windows:
                    if intersects(self.pairs[code]['bounds'], bounds):
                        rows = connection.execute('''SELECT fid FROM spatial
                            WHERE minx<=? AND maxx>=? AND miny<=? AND maxy>=?''',
                            (bounds[2], bounds[0], bounds[3], bounds[1]))
                        fids_by_code[code].update(fid for (fid,) in rows)
        crs = CRS.from_proj4(f'+proj=aeqd +lat_0={lat} +lon_0={lon} +datum=WGS84 +units=m')
        forward = Transformer.from_crs(4326, crs, always_xy=True).transform
        back = Transformer.from_crs(crs, 4326, always_xy=True).transform
        point = Point(0, 0)
        candidates = []
        for code, fids in fids_by_code.items():
            if not fids:
                continue
            _, geoms, attrs, _ = vector_records(self.pairs[code]['rivers'], ['COMID', 'uparea'],
                fids=sorted(fids), geometry=True, missing_crs=self.config.get('crs_if_missing'))
            if len(geoms) != len(fids):
                raise QueryError('The source reach records are incomplete. Search again.')
            for raw, cid, area in zip(geoms, attrs['COMID'], attrs['uparea']):
                line = shapely.from_wkb(raw)
                projected = transform(forward, line)
                distance = projected.distance(point)
                if distance > radius:
                    continue
                nearest = projected.interpolate(projected.project(point))
                snapped = transform(back, nearest)
                valid_area = area is not None and math.isfinite(area) and area > 0
                candidates.append({'comid': int(cid), 'uparea_km2': float(area) if valid_area else None,
                    'distance_m': distance, 'snapped': [snapped.x, snapped.y],
                    'reach': feature(line, COMID=int(cid))})
        if any(signature(self.source_files(code)) != stamp for code, stamp in source_stamps.items()):
            raise QueryError('The source data changed during the search. Search again.')
        candidates.sort(key=lambda row: (row['distance_m'], row['comid']))
        if not candidates:
            raise QueryError(f'No MERIT reach was found within {radius / 1000:g} km. Select a point closer to the river network.')
        preferred = next((row for row in candidates if row['comid'] == preferred_comid), None)
        visible = candidates if all_candidates else candidates[:3]
        if preferred is not None and preferred not in visible:
            visible[-1] = preferred
        return {'requested': [lon, lat], 'candidates': visible, 'candidate_count': len(candidates),
                'radius_m': radius, 'vector_sources': source_stamps, 'recommended': candidates[0],
                'preferred_found': preferred is not None}

    def topology(self, code):
        with self.lock:
            stamp = signature(self.source_files(code))
            cached = self.tables.get(code)
            if cached and cached[0] == stamp:
                return cached[1]
            _, _, arrays, _ = vector_records(self.pairs[code]['rivers'],
                ['COMID', 'NextDownID', 'up1', 'up2', 'up3', 'up4'],
                missing_crs=self.config.get('crs_if_missing'))
            order = np.argsort(arrays['COMID'])
            table = {key: val[order] for key, val in arrays.items()}
            self.tables[code] = (stamp, table)
            return table

    def reach_shortlist(self, candidates, reference_area_km2=None):
        """Filter by vector area, then group only along proven directed MERIT paths."""
        if reference_area_km2 is not None and (not math.isfinite(reference_area_km2)
                                              or reference_area_km2 <= 0):
            raise QueryError('The reference drainage area must be positive.')
        ranked = sorted(candidates, key=lambda row: (row['distance_m'], row['comid']))
        eligible, excluded, area_errors = {}, [], {}
        for row in ranked:
            area = row['uparea_km2']
            if reference_area_km2 is None:
                eligible[row['comid']] = row
                continue
            if area is None or not math.isfinite(area) or area <= 0:
                excluded.append(dict(row, area_filter='missing_vector_area'))
                continue
            difference = abs(area - reference_area_km2) / reference_area_km2
            if difference > REACH_AREA_RELATIVE_TOLERANCE + 1e-12:
                excluded.append(dict(row, area_filter='outside_vector_area_tolerance',
                                     vector_area_relative_error=difference))
                continue
            eligible[row['comid']] = row
            area_errors[row['comid']] = difference

        tables, stamps, problems = {}, {}, []
        successors, downstream_candidates = {}, {}
        # Follow NextDownID to the next eligible candidate; intermediate reaches need not themselves be selected.
        for start in eligible:
            current, visited = start, set()
            while current:
                if current in visited:
                    problems.append(dict(comid=start, affected_comid=current, reason='cycle'))
                    break
                if current != start and current in eligible:
                    successors[start] = current
                    downstream_candidates[start] = dict(comid=current, reach_steps=len(visited))
                    break
                visited.add(current)
                code = str(current)[:2]
                if code not in tables:
                    try:
                        with self.lock:
                            tables[code] = self.topology(code)
                            stamps[code] = self.tables[code][0]
                    except (KeyError, OSError, QueryError, pyogrio.errors.DataSourceError):
                        tables[code] = None
                table = tables[code]
                if table is None:
                    problems.append(dict(comid=start, affected_comid=current, reason='missing_partition'))
                    break
                ids = table['COMID']
                index = int(np.searchsorted(ids, current))
                if index == len(ids) or ids[index] != current:
                    problems.append(dict(comid=start, affected_comid=current, reason='missing_reach'))
                    break
                current = int(table['NextDownID'][index])

        # Independent upstream candidates start separate paths; downstream confluence candidates must not merge the branches into one path.
        downstream = set(successors.values())
        memberships = {comid: [] for comid in eligible}
        for start in eligible:
            if start in downstream:
                continue
            current, visited = start, set()
            while current is not None and current not in visited:
                memberships[current].append(start)
                visited.add(current)
                current = successors.get(current)
            if current is not None:
                problems.append(dict(comid=start, affected_comid=current, reason='cycle'))
        groups, shared = {}, []
        for comid, row in eligible.items():
            paths = memberships[comid]
            if len(paths) > 1:
                shared.append(row)
            elif paths:
                groups.setdefault(paths[0], []).append(row)
            else:
                problems.append(dict(comid=comid, affected_comid=comid, reason='cycle'))
                groups[comid] = [row]

        ranked_groups = []
        distance_tie = rank_tie = False
        for rows in groups.values():
            nearest = rows[0]['distance_m']

            # Within the nearest-reach distance tolerance, rank by reference-area deviation.
            def rank(row):
                offset = row['distance_m'] - nearest
                return (0.0 if offset <= 1e-6 else offset, area_errors.get(row['comid'], 0.0))

            rows.sort(key=rank)
            if len(rows) > 1 and rank(rows[1])[0] == 0:
                distance_tie = True
                if reference_area_km2 is not None and math.isclose(rank(rows[0])[1], rank(rows[1])[1],
                                                                  rel_tol=0, abs_tol=1e-12):
                    rank_tie = True
            ranked_groups.append(dict(representative=rows[0], backups=rows[1:]))
        if any(signature(self.source_files(code)) != stamp for code, stamp in stamps.items()):
            raise QueryError('The MERIT river network source changed during topology verification. Search again.')
        return dict(groups=ranked_groups, shared=shared, eligible=list(eligible.values()), excluded=excluded,
                    topology_complete=not problems, topology_problems=problems, topology_sources=stamps,
                    downstream_candidates=downstream_candidates, distance_tie=distance_tie, rank_tie=rank_tie)

    def reach_confluence(self, candidate):
        """Return the registered downstream junction and its immediate MERIT branches."""
        tables, stamps = {}, {}

        def topology_row(comid):
            code = str(comid)[:2]
            if code not in self.pairs:
                raise QueryError('The partition containing the adjacent MERIT reach is not registered.')
            if code not in tables:
                with self.lock:
                    tables[code] = self.topology(code)
                    stamps[code] = self.tables[code][0]
            table = tables[code]
            index = int(np.searchsorted(table['COMID'], comid))
            if index == len(table['COMID']) or table['COMID'][index] != comid:
                raise QueryError('The adjacent MERIT reach is missing from the registered topology.')
            return {field: int(values[index]) for field, values in table.items()}

        def exact_reach(comid):
            code = str(comid)[:2]
            with closing(sqlite3.connect(f'file:{self.db(code)}?mode=ro', uri=True)) as conn:
                row = conn.execute('SELECT fid FROM reaches WHERE comid=?', (comid,)).fetchone()
            if row is None:
                raise QueryError('The adjacent MERIT reach is missing from the source index.')
            _, geoms, attrs, _ = vector_records(self.pairs[code]['rivers'], ['COMID'], fids=[row[0]],
                geometry=True, missing_crs=self.config.get('crs_if_missing'))
            if len(geoms) != 1 or int(attrs['COMID'][0]) != comid:
                raise QueryError('The source geometry of the adjacent MERIT reach does not match the registered topology.')
            return feature(shapely.from_wkb(geoms[0]), COMID=comid)

        def checked_source_paths():
            if any(signature(self.source_files(code)) != stamp for code, stamp in stamps.items()):
                raise QueryError('The source reach data at the confluence changed during verification.')
            return sorted(str(path) for code in stamps for path in self.source_files(code))

        comid = candidate['comid']
        downstream = topology_row(comid)['NextDownID']
        if not downstream:
            return dict(next_comid=0, downstream=None, tributaries=[], source_paths=checked_source_paths())
        node = topology_row(downstream)
        upstream = [node[key] for key in ('up1', 'up2', 'up3', 'up4') if node[key] > 0]
        if upstream.count(comid) != 1 or len(upstream) != len(set(upstream)):
            raise QueryError('The downstream MERIT reach does not refer back uniquely to the selected reach.')
        tributaries = []
        for branch in upstream:
            if branch != comid:
                if topology_row(branch)['NextDownID'] != downstream:
                    raise QueryError('The adjacent MERIT tributary does not refer back to the same confluence reach.')
                tributaries.append(exact_reach(branch))
        joined = exact_reach(downstream)
        return dict(next_comid=downstream, downstream=joined, tributaries=tributaries,
                    source_paths=checked_source_paths())

    def exact_partition(self, code, notify):
        """One shared, byte-identical snapshot avoids random reads over NAS."""
        sources = self.source_files(code, both=True)
        stamp = signature(sources)
        root = self.data_cache / 'exact-vectors'
        root.mkdir(exist_ok=True)
        target = root / f'{code}-{stamp}'
        with (root / f'{code}-{stamp}.lock').open('a') as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            receipt_path = target / 'receipt.json'
            if receipt_path.is_file():
                receipt = json.loads(receipt_path.read_text())
                if all((target / item['name']).is_file()
                       and (target / item['name']).stat().st_size == item['bytes']
                       and (target / item['name']).stat().st_mtime_ns == item['mtime_ns']
                       for item in receipt['files']):
                    return {key: str(target / Path(self.pairs[code][key]).name)
                            for key in ('rivers', 'catchments')}
                raise QueryError('The local full-resolution vector cache changed. Prepare the partition again.')
            temp = root / f'.{code}-{uuid.uuid4().hex}.building'
            temp.mkdir()
            try:
                receipt = dict(source_fingerprint=stamp, files=[])
                total = sum(p.stat().st_size for p in sources)
                copied = 0
                for source in sources:
                    destination = temp / source.name
                    digest = hashlib.sha256()
                    with source.open('rb') as src, destination.open('wb') as dst:
                        while chunk := src.read(4 * 1024 * 1024):
                            dst.write(chunk)
                            digest.update(chunk)
                            copied += len(chunk)
                            notify('Preparing local data', copied_bytes=copied, total_bytes=total)
                    destination.chmod(0o444)
                    stat = destination.stat()
                    receipt['files'].append(dict(name=source.name, bytes=stat.st_size,
                        mtime_ns=stat.st_mtime_ns, sha256=digest.hexdigest()))
                if signature(sources) != stamp:
                    raise QueryError('The source data changed during staging.')
                (temp / 'receipt.json').write_text(json.dumps(receipt), encoding='utf-8')
                temp.replace(target)
            finally:
                if temp.exists():
                    shutil.rmtree(temp)
        return {key: str(target / Path(self.pairs[code][key]).name)
                for key in ('rivers', 'catchments')}

    def upstream(self, comid, progress=None):
        started = time.monotonic()
        notify = progress or (lambda *args, **kwargs: None)
        timings = {}
        cache_key = hashlib.sha256((json.dumps({key: self.config.get(key) for key in
            ('crs_if_missing', 'missing_crs_reason')}, sort_keys=True)
            + Path(spatial_assembly.__file__).read_text() + 'frontend-exact-unchecked-v2').encode()).hexdigest()
        results_root = self.data_cache / 'basins'
        results_root.mkdir(exist_ok=True)
        result_path = results_root / f'{comid}.json.gz'
        notify('Reading the extraction cache')
        if result_path.is_file():
            with gzip.open(result_path, 'rt', encoding='utf-8') as handle:
                cached = json.load(handle)
            files = [path for code in cached['partitions'] for path in self.source_files(code, both=True)]
            if cached['key'] == cache_key and signature(files) == cached['fingerprint']:
                result = cached['result']
                if result['report']['merged_unit_catchments'] > self.config.get('max_upstream_units', 100000):
                    raise QueryError('The number of upstream catchments exceeds the interactive delineation limit.')
                result['report']['cache_hit'] = True
                result['report']['elapsed_seconds'] = round(time.monotonic()-started, 3)
                return result
        notify('Tracing the upstream river network')
        pending, seen, codes, tables = [comid], set(), set(), {}
        while pending:
            cid = pending.pop()
            if cid in seen:
                continue
            seen.add(cid)
            if len(seen) > self.config.get('max_upstream_units', 100000):
                raise QueryError('The number of upstream catchments exceeds the interactive delineation limit. Select a reach farther upstream.')
            code = str(cid)[:2]
            if code not in self.pairs:
                raise QueryError(f'The source partition is missing for COMID {cid}.')
            codes.add(code)
            if code not in tables:
                tables[code] = self.topology(code)
            table = tables[code]
            row = np.searchsorted(table['COMID'], cid)
            if row >= len(table['COMID']) or table['COMID'][row] != cid:
                raise QueryError(f'The source partition does not contain COMID {cid}.')
            pending.extend(int(table[f'up{i}'][row]) for i in range(1, 5) if table[f'up{i}'][row] > 0)
        timings['topology'] = round(time.monotonic()-started, 3)
        source_files = [path for code in sorted(codes) for path in self.source_files(code, both=True)]
        before = signature(source_files)
        stage_started = time.monotonic()
        sources = {key: self.config[key] for key in ('crs_if_missing', 'missing_crs_reason')}
        sources['partitions'] = [self.exact_partition(code, notify) for code in sorted(codes)]
        timings['local_snapshot'] = round(time.monotonic()-stage_started, 3)
        notify('Merging source basin boundaries', units=len(seen))
        stage_started = time.monotonic()
        polygon, reach, report = assemble_vectors(comid, sources, validate=False)
        timings['assembly'] = round(time.monotonic()-stage_started, 3)
        for item in report['catchment_crs']:
            item['local_snapshot'] = item['path']
            item['path'] = str(self.root / Path(item['path']).name)
        notify('Preparing display results', units=len(seen))
        stage_started = time.monotonic()
        network_rows = []
        for code in sorted(codes):
            with sqlite3.connect(f'file:{self.db(code)}?mode=ro', uri=True) as connection:
                for batch_start in range(0, len(report['upstream_comids']), 500):
                    batch = report['upstream_comids'][batch_start:batch_start+500]
                    sql = 'SELECT comid,area,geometry FROM reaches WHERE comid IN (' + ','.join('?'*len(batch)) + ')'
                    network_rows.extend(connection.execute(sql, batch))
        network_rows.sort(key=lambda row: row[1], reverse=True)
        tolerance = max(.0005, (polygon.bounds[2]-polygon.bounds[0]) / 1500 * .35)
        network = [feature(shapely.simplify(shapely.from_wkb(g), tolerance), COMID=cid, uparea_km2=area)
                   for cid, area, g in network_rows[:2000]]
        report['source_fingerprint'] = before
        report['elapsed_seconds'] = round(time.monotonic()-started, 3)
        report['cache_hit'] = False
        report['display_reaches'] = len(network)
        report['scope'] = 'MERIT reach-end upstream unit catchments; not a point-specific D8 watershed'
        display = collection([feature(shapely.simplify(polygon, tolerance, preserve_topology=True), COMID=comid)])
        exact = collection([feature(polygon, COMID=comid, area_km2=report['polygon_area_km2'],
                                     upstream_units=len(seen), source_fingerprint=before)])
        timings['display'] = round(time.monotonic()-stage_started, 3)
        report['timings_seconds'] = timings
        report['elapsed_seconds'] = round(time.monotonic()-started, 3)
        result = {'boundary': display, 'network': collection(network), 'reach': collection([feature(reach, COMID=comid)]),
                  'report': report, 'exact': exact}
        temp = result_path.with_suffix(f'.{uuid.uuid4().hex}.pending')
        try:
            with gzip.open(temp, 'wt', encoding='utf-8', compresslevel=3) as handle:
                json.dump(dict(key=cache_key, partitions=sorted(codes), fingerprint=before, result=result), handle)
            temp.replace(result_path)
        finally:
            temp.unlink(missing_ok=True)
        return result
