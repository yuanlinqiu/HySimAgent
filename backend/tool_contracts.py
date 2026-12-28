"""Default fixed basin tool contracts shared by web and command-line clients."""

def tool(name, description, properties=None, required=None):
    return dict(type='function', name=name, description=description,
                inputSchema=dict(type='object', properties=properties or {},
                                 required=required or [], additionalProperties=False))


TOOLS = [
    tool('basin_simulation_plan', 'Read the saved engineering or calibration configuration for the current record. For calibration, check the bound discharge observations first. Create or retrieve the fixed run plan without starting any model.'),
    tool('basin_simulation_start', 'Start a returned engineering or calibration plan only when the user explicitly asks to run the currently saved purpose. The backend uses the existing reach or custom-station workflow bound to the extraction record. Return the run ID immediately; execution continues independently in the background. Repeated calls reuse the same task.',
         {'run_id': {'type': 'string'}}, ['run_id']),
    tool('basin_simulation_status', 'Read the structured status, current stage, errors, and exact result paths of a fixed task. Do not retry, rerun, or cancel the task.',
         {'run_id': {'type': 'string'}}, ['run_id']),
]

