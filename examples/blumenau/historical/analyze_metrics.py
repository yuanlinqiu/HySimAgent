"""Decompose the published historical KGE components; no observations or model runs."""
from pathlib import Path
import hashlib
import json
import math

source = Path(__file__).with_name("metrics.json")
metrics = json.loads(source.read_text())
result = {"source": source.name, "source_sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
          "scope": "Reconstruction from reported historical components, not independent rescoring", "periods": {}}
for period, values in metrics.items():
    assert values["definition"] == "KGE_2009"
    components = {"correlation": values["correlation"], "variability_ratio": values["alpha"], "mean_ratio": values["beta"]}
    squared = {name: (value - 1.0) ** 2 for name, value in components.items()}
    distance_squared = sum(squared.values())
    reconstructed = 1.0 - math.sqrt(distance_squared)
    assert math.isclose(reconstructed, values["kge"], rel_tol=0, abs_tol=1e-12)
    bias_percent = 100.0 * (values["beta"] - 1.0)
    assert math.isclose(bias_percent, values["auxiliary"]["volume_bias_percent"]["value"], rel_tol=0, abs_tol=1e-10)
    result["periods"][period] = {"kge_reconstructed": reconstructed, "squared_distance_components": squared,
        "squared_distance_share_percent": {name: 100.0 * value / distance_squared for name, value in squared.items()},
        "volume_bias_percent_from_beta": bias_percent}
context_file = source.with_name("parameter-context.json")
context = json.loads(context_file.read_text())
parameters = context["parameters"]
d3 = parameters["D3"]
lower, upper = d3["historical_search_bounds"]
result["parameter_context_sha256"] = hashlib.sha256(context_file.read_bytes()).hexdigest()
result["parameter_diagnostics"] = {
    "D3_above_lower_bound_m": d3["value"] - lower,
    "D3_position_within_search_interval_percent": 100.0 * (d3["value"] - lower) / (upper - lower),
    "ARNO_transition_potential_rate_mm_day": parameters["Ds"]["value"] * parameters["Dsmax"]["value"],
    "total_soil_thickness_m": context["soil_layers"]["D1"]["active_cell_min"] + parameters["D2"]["value"] + d3["value"]}
print(json.dumps(result, indent=2, allow_nan=False))
