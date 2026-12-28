"""Render candidate and confirmed outlet maps from the saved spatial evidence."""

from __future__ import annotations

from math import cos, radians
from textwrap import wrap

from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.collections import LineCollection
from matplotlib.figure import Figure
from matplotlib.lines import Line2D
from matplotlib.patches import Patch, PathPatch, Rectangle
from matplotlib.path import Path
from matplotlib.ticker import MaxNLocator
from matplotlib.transforms import Bbox
from shapely import difference, intersection, union_all
from shapely.geometry import shape
from shapely.geometry.polygon import orient

RIVER_OUTSIDE = '#7774ce'
RIVER_INSIDE = '#007bc6'
BASIN = '#0089cb'
D8_BOUNDARY = '#12736c'
STATION = '#dc2626'
SNAPPED = '#f08c36'
UNSELECTED = '#42658e'
TEXT = '#172b40'


def _parts(geometry, kind):
    if geometry.geom_type == kind and not geometry.is_empty:
        yield geometry
    elif hasattr(geometry, 'geoms'):
        for part in geometry.geoms:
            yield from _parts(part, kind)


def _features(layer):
    return [shape(feature['geometry']) for feature in (layer or {}).get('features', [])]


def _bounds(geometries, points, margin, minimum=0.003):
    boxes = [geometry.bounds for geometry in geometries if not geometry.is_empty]
    boxes.extend((x, y, x, y) for x, y in points)
    west, south = min(b[0] for b in boxes), min(b[1] for b in boxes)
    east, north = max(b[2] for b in boxes), max(b[3] for b in boxes)
    dx = max(minimum, margin * (east - west))
    dy = max(minimum, margin * (north - south))
    return west - dx, south - dy, east + dx, north + dy


def _boundary(ax, geometries, *, facecolor, edgecolor, linestyle='solid', zorder=1):
    for geometry in geometries:
        for part in _parts(geometry, 'Polygon'):
            polygon = orient(part)
            rings = [Path(ring.coords, closed=True) for ring in (polygon.exterior, *polygon.interiors)]
            ax.add_patch(PathPatch(Path.make_compound_path(*rings), facecolor=facecolor,
                                   edgecolor=edgecolor, linestyle=linestyle, linewidth=1.15, zorder=zorder))


def _river_layer(ax, geometries, color, linewidth, zorder):
    lines = [part.coords for geometry in geometries for part in _parts(geometry, 'LineString')]
    if lines:
        ax.add_collection(LineCollection(lines, colors=color, linewidths=linewidth, zorder=zorder))


def _location_label(selection, grdc_station, point):
    properties = (grdc_station or {}).get('properties', {})
    station_id = properties.get('grdc_no') or selection.get('grdc_station_id')
    if station_id:
        name = properties.get('name') or selection.get('name') or ''
        return '\n'.join([f'GRDC {station_id}', *wrap(name, 24)])
    x, y = point
    return f'WGS84\n{abs(x):.5f}° {"W" if x < 0 else "E"}, {abs(y):.5f}° {"S" if y < 0 else "N"}'


def _label_points(ax, groups):
    # Fix the figure extent before avoiding label overlap in pixel space; keep point coordinates unchanged.
    renderer = ax.figure.canvas.get_renderer()
    pane = ax.get_window_extent(renderer).padded(-3)
    occupied = []
    for xy, _ in groups:
        x, y = ax.transData.transform(xy)
        occupied.append(Bbox.from_extents(x - 10, y - 10, x + 10, y + 10))
    directions = ((1, 1), (-1, 1), (1, -1), (-1, -1), (1, 0), (-1, 0), (0, 1), (0, -1))
    for xy, marks in groups:
        text = '\n'.join(mark['label'] for mark in marks)
        color = '#9d2525' if marks[0]['role'] == 'station' else TEXT
        label = ax.annotate(text, xy, xytext=(0, 0), textcoords='offset points', ha='center',
                            va='center', color=color, fontsize=8, zorder=10,
                            bbox=dict(boxstyle='round,pad=.23', fc='white', ec='#ced8e2'),
                            arrowprops=dict(arrowstyle='-', lw=.65, color='#617c96', shrinkB=5))
        best = None
        for radius in (19, 27, 37, 48, 63, 82, 109, 143, 170):
            for dx, dy in directions:
                offset = (dx * radius, dy * radius)
                label.set_position(offset)
                label.update_positions(renderer)
                label.update_bbox_position_size(renderer)
                box = label.get_bbox_patch().get_window_extent(renderer).padded(2)
                if not (pane.contains(box.x0, box.y0) and pane.contains(box.x1, box.y1)):
                    continue
                collisions = sum(box.overlaps(other) for other in occupied)
                if best is None or collisions < best[0]:
                    best = (collisions, offset, box)
                if collisions == 0:
                    break
            if best is not None and best[0] == 0:
                break
        if best is not None:
            _, offset, box = best
            label.set_position(offset)
            occupied.append(box)
        else:
            label.set_position((8, 12))


def _area_km2(value):
    return f'{value:,.1f} km²' if value is not None else '—'


def _native_key(row, selected):
    lines = []
    area = row.get('upstream_area_km2')
    if selected or area is not None:
        lines.append(f'Official UPA: {_area_km2(area)}')
    if not selected and row.get('distance_m') is not None:
        lines.append(f"Distance: {row['distance_m']:,.1f} m")
    return '\n'.join(lines) or 'D8 candidate'


def plot_review(path, *, parent_boundary, station_boundary, selection, candidates, candidate_id,
                reaches, selected_reach, native_outlet=None, native_candidates=(),
                river_loader=None, grdc_station=None, selected_native_id=None, proposed=False,
                reference_area_km2=None):
    parent = _features(parent_boundary)
    station = _features(station_boundary)
    basin = union_all(parent)
    selected_lines = _features(selected_reach)
    chosen = next(row for row in candidates if row['candidate_id'] == candidate_id)

    marks = []
    requested = selection.get('requested')
    if requested:
        marks.append(dict(xy=tuple(requested), label=_location_label(selection, grdc_station, requested),
                          role='station', selected=True))
    for index, row in enumerate(candidates, 1):
        if row.get('vector_snapped'):
            text = f"COMID {row['comid']}\nMERIT upstream: {_area_km2(row.get('vector_upstream_area_km2'))}"
            marks.append(dict(xy=tuple(row['vector_snapped']), label=f'R{index}', role='reach',
                              selected=row['candidate_id'] == candidate_id, key=text))
    confirmed_drawn = False
    for row in native_candidates:
        key = row['candidate_id']
        selected = bool(native_outlet and key == selected_native_id)
        point = native_outlet if selected else row
        marks.append(dict(xy=(point['longitude'], point['latitude']), label=key, role='native',
                          selected=selected, key=_native_key(point, selected)))
        confirmed_drawn |= selected
    if native_outlet and not confirmed_drawn:
        marks.append(dict(xy=(native_outlet['longitude'], native_outlet['latitude']),
                          label=selected_native_id or 'D8', role='native', selected=True,
                          key=_native_key(native_outlet, True)))

    # Coincident symbols share a leader line; circles and triangles retain their respective original coordinates.
    grouped = {}
    for mark in marks:
        grouped.setdefault(tuple(round(x, 8) for x in mark['xy']), []).append(mark)
    groups = [(items[0]['xy'], items) for items in grouped.values()]
    groups.sort(key=lambda group: not any(mark['selected'] for mark in group[1]))
    points = [point['xy'] for point in marks]
    detail_bounds = _bounds([] if points else selected_lines or parent, points, .20)
    west, south, east, north = detail_bounds
    overview_bounds = _bounds(parent, [*points, (west, south), (east, north)], .05)
    reference_latitude = (south + north) / 2

    figure = Figure(figsize=(14.5, 7.1), dpi=140, facecolor='white')
    FigureCanvasAgg(figure)
    overview, detail, key_axes = figure.subplots(1, 3, gridspec_kw={'width_ratios': (1, 1.16, .66)})
    figure.subplots_adjust(left=.07, right=.98, top=.85, bottom=.16, wspace=.34)
    title = f'MERIT candidate reaches · suggested COMID {chosen["comid"]}' if proposed else f'MERIT COMID {chosen["comid"]}'
    figure.suptitle(title, x=.07, y=.961, ha='left', color=TEXT,
                    fontsize=19, fontweight='bold')
    fallback = [shape(feature['geometry']) for feature in reaches.values()]
    # Draw inset river lines with widths that remain legible when reduced.
    for ax, bounds, widths in ((overview, overview_bounds, (.55, .65, 1.5)),
                               (detail, detail_bounds, (1.2, 1.35, 1.85))):
        outside_width, inside_width, selected_width = widths
        ax.set(xlim=(bounds[0], bounds[2]), ylim=(bounds[1], bounds[3]),
               aspect=1 / max(.1, cos(radians(reference_latitude))),
               xlabel='Longitude (WGS84)', ylabel='Latitude (WGS84)')
        ax.set_anchor('N')
        ax.set_facecolor('#f7f9fc')
        ax.set_axisbelow(True)
        ax.grid(color='#dde6ef', linewidth=.55)
        ax.tick_params(colors='#405a73', labelsize=8, length=3)
        ax.xaxis.set_major_locator(MaxNLocator(nbins=4))
        ax.yaxis.set_major_locator(MaxNLocator(nbins=5))
        ax.ticklabel_format(useOffset=False, style='plain')
        for spine in ax.spines.values():
            spine.set_color('#b7c7d6')

        _boundary(ax, parent, facecolor='#e7f4fd', edgecolor='none')
        rivers = list(river_loader(bounds)) if river_loader is not None else fallback
        _river_layer(ax, difference(rivers, basin), RIVER_OUTSIDE, outside_width, 2)
        _river_layer(ax, intersection(rivers, basin), RIVER_INSIDE, inside_width, 2)
        _boundary(ax, parent, facecolor='none', edgecolor=BASIN, zorder=3)
        _boundary(ax, station, facecolor='none', edgecolor=D8_BOUNDARY, linestyle='dashed', zorder=4)
        _river_layer(ax, selected_lines, SNAPPED, selected_width, 5)

        for _, group in groups:
            layered = sorted(group, key=lambda mark: ('station', 'reach', 'native').index(mark['role']))
            for index, mark in enumerate(layered):
                role = mark['role']
                color = STATION if role == 'station' else SNAPPED if mark['selected'] or role == 'native' else UNSELECTED
                filled = mark['selected']
                ax.scatter(*mark['xy'], marker='^' if role == 'native' else 'o',
                           s=(68 if filled else 49) + 47 * (len(layered) - index - 1),
                           facecolors=color if filled else 'none', edgecolors='white' if filled else color,
                           linewidths=1.2, zorder=6 + index)

    overview.set_title('River network overview' if proposed else 'Basin overview', loc='left', color=TEXT, fontsize=13, fontweight='bold', pad=10)
    detail.set_title('MERIT snapping points' if proposed else 'Outlet review' if points else 'Selected reach', loc='left', color=TEXT,
                     fontsize=13, fontweight='bold', pad=10)
    overview.add_patch(Rectangle((west, south), east - west, north - south, fill=False,
                                 edgecolor='#304966', linestyle='dashed', linewidth=1, zorder=9))

    key_axes.set_axis_off()
    rows = [point for point in marks if point['role'] != 'station']
    if rows:
        key_axes.text(0, .97, 'Review points', transform=key_axes.transAxes, color=TEXT,
                      fontsize=12, fontweight='bold', va='top')
        y = .88
        if reference_area_km2 is not None:
            key_axes.text(0, y, f'Reference: {_area_km2(reference_area_km2)}',
                          transform=key_axes.transAxes, color=TEXT, fontsize=9, va='top')
            y -= .075
        for row in rows:
            color = '#9d421a' if row['selected'] else TEXT
            key_axes.text(0, y, row['label'], transform=key_axes.transAxes, color=color,
                          fontsize=9, fontweight='bold', va='top')
            key_axes.text(.14, y, row['key'], transform=key_axes.transAxes, color=color,
                          fontsize=9, va='top', linespacing=1.35)
            y -= .041 * (row['key'].count('\n') + 1) + .023
        if not native_outlet and (proposed or native_candidates):
            key_axes.text(0, y, 'D8 outlet pending', transform=key_axes.transAxes,
                          color=TEXT, fontsize=9, va='top')

    legend = [Line2D([], [], color=RIVER_OUTSIDE, label='Surrounding river'),
              Line2D([], [], color=SNAPPED, label='Suggested reach' if proposed else 'Selected reach')]
    if parent:
        legend[:0] = [Patch(facecolor='#e7f4fd', edgecolor=BASIN, label='MERIT watershed'),
                      Line2D([], [], color=RIVER_INSIDE, label='River within watershed')]
    if station:
        legend.append(Line2D([], [], color=D8_BOUNDARY, linestyle='dashed', label='D8 station watershed'))
    if requested:
        legend.append(Line2D([], [], marker='o', markerfacecolor=STATION, markeredgecolor='white',
                             linestyle='', label='Original location'))
    if native_outlet or native_candidates:
        legend.append(Line2D([], [], marker='^', markerfacecolor=SNAPPED if native_outlet else 'none',
                             markeredgecolor=SNAPPED, linestyle='', label='D8 outlet' if native_outlet else 'D8 candidate'))
    figure.legend(handles=legend, loc='lower center', ncol=4, frameon=False, fontsize=9,
                  labelcolor=TEXT, bbox_to_anchor=(.5, .03))
    figure.canvas.draw()
    _label_points(overview, [(((west + east) / 2, (south + north) / 2),
                              [dict(label='Detail', role='window')])])
    _label_points(detail, groups)
    figure.savefig(path)
