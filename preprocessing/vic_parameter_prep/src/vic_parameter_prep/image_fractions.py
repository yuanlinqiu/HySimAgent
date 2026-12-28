"""Active-profile checks for VIC Image 5.1.0 (vic_init.c, calc_root_fraction.c)."""
import numpy as np


def mapped_root_sums(fractions, zone_depths, soil_depths):
    """Sum the root fractions VIC keeps after distributing zones over soil layers.

    Rows are occupied vegetation profiles. VIC includes roots below the soil
    column in the deepest layer and drops layer shares below 1e-4 before summing.
    """
    zone_end = zone_depths.cumsum(axis=1)
    zone_start = zone_end - zone_depths
    density = np.divide(fractions, zone_depths, out=np.zeros_like(fractions, dtype=float),
                        where=zone_depths > 0)
    total = np.zeros(len(fractions))
    start = np.zeros(len(fractions))
    for i in range(soil_depths.shape[1]):
        end = start + soil_depths[:, i]
        if i == soil_depths.shape[1] - 1:
            end = np.maximum(end, zone_end[:, -1])
        overlap = np.maximum(0., np.minimum(end[:, None], zone_end) -
                             np.maximum(start[:, None], zone_start))
        share = (density * overlap).sum(axis=1)
        total += np.where(share >= 1e-4, share, 0.)
        start = end
    return total
