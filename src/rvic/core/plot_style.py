"""English labels for release figures; no changes to model data or units."""
import os
from pathlib import Path


def setup_plot_style():
    import matplotlib as mpl
    from matplotlib import font_manager

    requested = os.environ.get('VIC_PLOT_FONT')
    candidates = ([Path(requested)] if requested else []) + [
        Path('/mnt/c/Windows/Fonts/msyh.ttc'),
        Path('C:/Windows/Fonts/msyh.ttc'),
        Path('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'),
    ]
    family = None
    for path in candidates:
        if path.is_file():
            font_manager.fontManager.addfont(str(path))
            family = font_manager.FontProperties(fname=str(path)).get_name()
            break
    if family is None:
        installed = {font.name for font in font_manager.fontManager.ttflist}
        family = next((name for name in ('Noto Sans CJK SC', 'Microsoft YaHei',
                                        'Source Han Sans SC', 'SimHei') if name in installed), None)
    if family is None:
        family = 'DejaVu Sans'
    mpl.rcParams.update({'font.family': family, 'axes.unicode_minus': False,
                         'pdf.fonttype': 42, 'svg.fonttype': 'path'})
    return family


# Retain the former internal helper name for existing callers.
setup_chinese_font = setup_plot_style

ROUTING_TITLES = {
    'Domain Fractions': 'Basin grid area fractions',
    'Aggregated Fractions': 'Aggregated area fractions',
    'Ratio Fractions': 'Area-fraction adjustment ratios',
    'Adjusted Fractions': 'Adjusted area fractions',
    'Sum UH Before': 'Cumulative unit hydrograph before area weighting',
    'Sum UH Final': 'Final cumulative unit hydrograph',
    'UHS before subset': 'Unit hydrographs before truncation',
    'UHS after subset': 'Unit hydrographs after truncation',
}
