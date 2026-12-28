'use strict';

// Workbench services also store these messages in existing run and extraction records.
// Match complete messages so paths, user labels and third-party diagnostics keep their text.
(() => {
  const english = {
    // Maps, reach selection and native outlet checks.
    '放大地图以显示单元面': 'Zoom in to see catchment polygons.',
    '坐标无效，请使用 WGS84 经度与纬度。': 'Enter valid WGS84 longitude and latitude.',
    '请输入有效的 MERIT COMID。': 'Enter a valid MERIT COMID.',
    '地图范围无效。': 'The map bounds are invalid.',
    '缩放级别无效。': 'The map zoom level is invalid.',
    '正在准备地图数据': 'Preparing map data',
    '已有提取任务正在进行。': 'A basin delineation is already in progress.',
    '提取记录不可用。': 'This delineation record is unavailable.',
    '旧汇流点复核已停用，请改选 MERIT 河段后重新提取。': 'To review the outlet again, select a MERIT reach and delineate its upstream basin.',
    '所选河段无法完成出口核验，请核对资料或改选 MERIT 河段后重验。': 'The outlet on this reach could not be verified. Check the reference data or select another MERIT reach.',
    '空间复核图不可用。': 'The basin and outlet review map is unavailable.',
    '空间复核图已经改变，请重新提取。': 'The basin and outlet review map has changed. Delineate the basin again.',
    '请选择 MERIT 河段，或核对站点位置、参考面积后重新检索。': 'Select a MERIT reach, or check the station coordinates and reference area before searching again.',
    'MERIT 河段或拓扑来源已经改变，请重新检索空间候选。': 'The MERIT reach or topology source changed. Search for candidates again.',
    '参考面积或来源已经变化，请重新准备空间证据。': 'The reference area or its source changed. Prepare the spatial evidence again.',
    '请登记 MERIT Hydro 官方上游汇水面积（upa）栅格。': 'Register the official MERIT Hydro upstream drainage area (upa) raster.',
    '请使用 MERIT Hydro 官方上游汇水面积（upa）重新提取站点。': 'Delineate the station catchment again using the official MERIT Hydro upstream drainage area (upa) raster.',
    '参考面积或来源已经变化，请重新检索候选。': 'The reference area or its source changed. Search for candidates again.',
    '流域提取记录不可用。': 'This basin delineation record is unavailable.',
    '请选择当前提取记录中的待复核汇流点。': 'Select an outlet that is awaiting review in this delineation record.',
    '任务不存在。': 'The requested task could not be found.',
    '提取尚未完成。': 'Basin delineation is still in progress.',
    '数据查询失败，请检查服务日志。': 'The data query failed. Check the service log.',
    '未找到配对的 MERIT 河网与单元面文件。': 'No matching MERIT reach and catchment polygon files were found.',
    'data_cache_root 须为绝对路径；不设置时沿用工作台缓存目录。': 'Use an absolute path for data_cache_root, or omit it to use the workbench cache.',
    'display_cache_root 须为绝对路径；不设置时沿用数据缓存目录。': 'Use an absolute path for display_cache_root, or omit it to use the data cache.',
    '河网缺少坐标系，请依据源资料登记 crs_if_missing。': 'The river network has no coordinate reference system (CRS). Set crs_if_missing from the source metadata.',
    '河网坐标系不是 WGS84。': 'The river network must use WGS84.',
    'COMID 与本地分区编号不一致。': 'The COMID does not match the local partition ID.',
    '河网含空几何。': 'The river network contains an empty geometry.',
    '源数据在索引期间发生变化，请重试。': 'The source data changed during indexing. Try again.',
    '源数据在分区准备后发生变化，请重新构建显示缓存。': 'The source data changed after partition preparation. Rebuild the display cache.',
    '源数据在全球概览构建期间发生变化，请重试。': 'The source data changed while building the global overview. Try again.',
    '本地精确矢量缓存发生变化，请重新准备该分区。': 'The local full-resolution vector cache changed. Prepare the partition again.',
    '源数据在暂存期间发生变化。': 'The source data changed during staging.',
    '上游单元超过当前交互提取上限。': 'The number of upstream catchments exceeds the interactive delineation limit.',
    '上游单元超过当前交互提取上限，请选择更上游河段。': 'The number of upstream catchments exceeds the interactive delineation limit. Select a reach farther upstream.',
    '流域提取方式或汇流位置无效。': 'The delineation method or routing outlet is invalid.',
    '选定点模式需要站点坐标；河段出口模式不接受站点参数。': 'Enter station coordinates for a selected point. Omit station parameters for a reach outlet.',
    '自定义站点参数不完整。': 'Some custom station parameters are missing.',
    '站点名称须为不超过 80 字的单行文本。': 'Enter a station name on one line, up to 80 characters.',
    'GRDC 站号无效。': 'Enter a valid GRDC station ID.',
    'GRDC 站号未唯一对应本地目录。': 'The GRDC station ID must match exactly one entry in the local catalog.',
    '选点坐标与 GRDC 站点目录不一致，请重新选择该站点。': 'The selected coordinates differ from the GRDC station catalog. Select the station again.',
    '本地 GRDC 站点目录尚未登记。': 'The local GRDC station catalog has not been registered.',
    '参考上游面积须为大于 0 的有限数值，单位 km²；不填写时请省略。': 'Enter a finite reference drainage area greater than zero (km²), or leave it blank.',
    '参考上游面积须为大于 0 的有限数值，单位 km²。': 'Enter a finite reference drainage area greater than zero (km²).',
    'MERIT 建模流域与所选河段不一致，已停止提取。': 'Delineation stopped because the MERIT model basin does not match the selected reach.',
    'MERIT 建模流域缺少所选河段的完整几何标识。': 'The MERIT model basin lacks a complete geometry identifier for the selected reach.',
    'MERIT 建模流域或所选河段几何无效。': 'The MERIT model basin or selected reach has invalid geometry.',
    'MERIT 建模流域标识无效，请重新提取。': 'The MERIT model basin ID is invalid. Delineate the basin again.',
    'MERIT 建模流域不属于本次站点提取。': 'The MERIT model basin belongs to a different station delineation.',
    'MERIT 建模流域产物已经改变，请重新提取。': 'The MERIT model basin outputs have changed. Delineate the basin again.',
    'MERIT 建模流域与所选河段不一致，请重新提取。': 'The MERIT model basin does not match the selected reach. Delineate it again.',
    'MERIT 建模流域上游单元记录与所选河段不一致，请重新提取。': 'The upstream catchment records do not match the selected reach. Delineate the basin again.',
    '最终原生汇流点不在所选 MERIT 建模流域内，请复核候选河段。': 'The final native-grid outlet lies outside the selected MERIT model basin. Review the candidate reaches.',
    '所选河段的原始几何或 COMID 不完整，已停止提取。': 'Delineation stopped because the selected reach lacks its full source geometry or COMID.',
    '所选河段不是有效的单一线段，无法核验原生河道归属。': 'The selected reach must be a single valid line to verify its native channel.',
    '所选河段的两端落在同一原生像元，无法唯一核验 D8 河道链。': 'Both ends of the selected reach lie in the same native cell. A unique D8 channel cannot be verified.',
    '所选河段两端不能确定唯一、连续的原生 D8 河道链，已停止提取。': 'Delineation stopped because the reach endpoints do not identify a single continuous native D8 channel.',
    '已吸附出口不是原生像元中心，无法核验所选河段。': 'The snapped outlet must be at the center of a native grid cell to verify the selected reach.',
    '所选河段下游端点的原生邻域不完整，无法排除其他河道汇入。': 'The native cells around the downstream endpoint are incomplete. Another channel may join the reach there.',
    '所选河段下游端点同时接收另一条河道来流，不能作为该河段的独立站点出口；已停止提取。': 'Delineation stopped because another channel joins the downstream endpoint. This endpoint cannot serve as an independent station outlet.',
    '所选河段与坐标不一致，请重新选点。': 'The selected reach does not match the coordinates. Select a new point.',
    '所选河段的矢量吸附点超过原始站点的吸附半径，请复核候选河段或半径。': 'The vector snap point on the reach is outside the station snap radius. Check the candidate reach or radius.',
    '参考河段或建模边界已发生变化，请重新检索空间候选。': 'The reference reach or modelling boundary changed. Search for candidates again.',
    '最终原生汇流点超过原始站点的吸附半径，请复核候选河段或半径。': 'The final native-grid outlet is outside the station snap radius. Check the candidate reach or radius.',
    '最终汇流点超过所设吸附半径，请重新选点。': 'The final outlet exceeds the snap radius. Select another point.',
    '最终原生汇流点不在所选 MERIT 建模流域内，已在划域前停止；请复核候选河段。': 'The final native-grid outlet lies outside the selected MERIT model basin. Review the candidate reach before delineating.',
    'D8 划域改变了已核验的河段出口，已停止提取。': 'Delineation stopped because the D8 basin changed the verified reach outlet.',
    '站点标识无效。': 'The station identifier is invalid.',
    '站点提取记录不属于当前工作台。': 'This station delineation record belongs to another workbench.',
    '站点提取产物已经改变，请重新提取。': 'The station delineation outputs have changed. Delineate the basin again.',
    '站点汇流点与已接受的提取结果不一致。': 'The station outlet does not match the accepted delineation result.',
    '河段出口仅支持 MERIT 单元提取；D8 流向提取请使用选定点。': 'Reach outlets use MERIT unit catchments. Select a point for D8 delineation.',
    '河段候选已经变化，请重新检索并选择。': 'The reach candidates have changed. Search again and select a reach.',
    '待复核汇流点与当前提取记录不一致。': 'The outlet awaiting review does not match the current delineation record.',
    '请在原生汇流点复核记录中明确选择一个候选。': 'Select one candidate when reviewing the outlet on the native grid.',
    '待复核候选的空间证据或数据登记已经改变，请重新检索候选。': 'The spatial evidence or registered data for these candidates has changed. Search again.',
    '原生吸附配置或窗口已改变，请重新准备候选。': 'The native snapping settings or window have changed. Prepare the candidates again.',
    '建模登记在空间复核期间发生变化，请重新检索候选。': 'The model registration changed during spatial review. Search again.',
    '建模登记在空间准备期间发生变化，请重新检索候选。': 'The model registration changed during spatial preparation. Search again.',
    'MERIT-Basins 源分区已经改变，请重新准备空间证据。': 'The MERIT-Basins source partition changed. Prepare the spatial evidence again.',
    'MERIT-Basins 源分区不可用，请重新准备空间证据。': 'The MERIT-Basins source partition is unavailable. Prepare the spatial evidence again.',
    '空间记录编号无效。': 'The spatial record ID is invalid.',
    '无法读取指定空间记录，请核对编号。': 'The spatial record could not be read. Check its ID.',
    '空间记录身份或版本不一致。': 'The spatial record identifier or version does not match.',
    '空间记录的内容已改变，请重新提取。': 'The spatial record has changed. Delineate the basin again.',
    '空间配置包含无法识别的字段。': 'The spatial settings contain an unrecognised field.',
    '请明确流域提取方式和汇流位置。': 'Select a basin delineation method and routing outlet.',
    '请从已记录的空间候选列表明确选择一个候选。': 'Select a candidate from the saved list.',
    '候选河段与明确指定的 COMID 不一致，请修订空间设置。': 'The candidate reach differs from the specified COMID. Update the spatial settings.',
    '空间复核图已经改变，请重新准备空间证据。': 'The basin and outlet review map has changed. Prepare the spatial evidence again.',
    '建模登记已经改变，请重新准备空间证据。': 'The model registration changed. Prepare the spatial evidence again.',
    'GRDC 参考汇水面积已经改变，请重新准备空间证据。': 'The GRDC reference drainage area changed. Prepare the spatial evidence again.',
    '请明确站点位置、名称、吸附半径和最小成河面积。默认名称可用空字符串表示。': 'Enter the station location, name, snap radius and minimum drainage area for a channel. Leave the name blank to use the default.',
    '请明确参考汇水面积，未提供时填 null。': 'Specify the reference drainage area or enter null if unavailable.',
    '站点名称、参考面积和吸附设置仅用于选定点。': 'Station name, reference area and snap settings apply only to a selected point.',
    '指定 COMID 不在原始位置的候选河段中，请复核位置。': 'The specified COMID is not a candidate at the original location. Check the location.',
    'GRDC 参考面积已经变化，请重新检索并选择。': 'The GRDC reference drainage area has changed. Search again and select the station.',
    'GRDC 参考面积由站点目录登记，请去掉自定义参考面积。': 'Remove the custom reference area. The GRDC station catalog supplies the drainage area for this station.',
    'GRDC 汇水面积与候选记录不一致，请重新准备空间证据。': 'The GRDC drainage area differs from the candidate record. Prepare the spatial evidence again.',
    '吸附半径内没有达到最小成河面积的原生河道像元': 'No native-grid channel cell within the snap radius meets the minimum drainage area threshold',
    '吸附半径内没有符合面积条件的原生河道像元': 'No native channel cell within the snap radius meets the area criterion',
    '附近有多条距离相近的原生河道，无法唯一确定汇流点': 'Several native channels are at similar distances, so the outlet is ambiguous',
    '吸附搜索范围内存在无效或缺失数据': 'The snap search area contains invalid or missing data',
    '候选河道周围的原生数据不完整': 'Native data around the candidate channel are incomplete',
    '候选河道存在 D8 流向环路': 'The candidate channel contains a D8 flow cycle',
    '候选河道的上游面积沿下游异常减小': 'The upstream area of the candidate channel decreases downstream',
    '原生河道吸附未通过，需复核选点与数据': 'Native channel snapping failed. Check the selected point and data',
    '已停止提取': 'Delineation stopped',
    '已停止提取，请复核站点坐标、上游面积和所选河段': 'Delineation stopped. Check the station coordinates, upstream area and selected reach',
    '保留选定点作为汇流位置，需要为完整流域配置足够的资源': 'To keep the selected point as the outlet, allocate sufficient resources for the entire basin',
    '若只需查看 MERIT 单元边界，可选择“河段出口”后提取': 'To view only MERIT catchment boundaries, select Reach outlet and delineate again',

    // Configuration, calibration and run control.
    '请在模拟配置中填写起止日期。': 'Enter the simulation start and end dates.',
    '模拟起止日期无效。': 'Enter valid simulation start and end dates.',
    '模拟至少包含两天，结束日期须晚于开始日期。': 'The simulation requires at least two days. The end date must follow the start date.',
    '工程试运行时段不得超过三年。': 'Test runs can span up to three years.',
    '模拟与观测评价入口已移除。请选择试运行或率定。': 'Select Test run or Calibration. Simulation with separate observation evaluation is no longer available.',
    '请选择试运行或率定。': 'Select Test run or Calibration.',
    '请先提取选定流域。': 'Delineate the selected basin first.',
    '模拟配置与当前流域不一致，请重新配置模拟。': 'The simulation settings do not match the current basin. Configure the simulation again.',
    '试运行和率定配置不接受独立观测评价配置。': 'Remove the separate observation evaluation settings from the test run or calibration.',
    '模拟配置与站点汇流位置不一致，请重新保存配置。': 'The configured outlet differs from the station outlet. Save the settings again.',
    '河段记录不能使用另一条记录的站点。': 'The selected station belongs to a different reach record.',
    '运行记录中的任务配置无效。': 'The task configuration saved in this run record is invalid.',
    '模拟任务不属于这条提取记录。': 'This simulation belongs to a different delineation record.',
    '任务请求或本地配置无效，请检查配置和执行记录。': 'Check the task request, local settings and execution record.',
    '任务服务操作失败，请检查本地执行记录。': 'The task service operation failed. Check the local execution record.',
    'URL 与请求中的提取记录不一致。': 'The URL and request refer to different delineation records.',
    '请先登记 config/tasks/workbench-workflow.local.json 中的本地建模数据。': 'Register the local model data in config/tasks/workbench-workflow.local.json first.',
    '本地固定建模入口尚未启用。': 'The local modelling workflow is disabled.',
    '找不到该流域任务。': 'This basin task could not be found.',
    '运行索引编号不一致。': 'The run index ID does not match the run record.',
    '本次提交的总墙钟预算已耗尽。': 'This submission has reached its wall-clock time limit.',
    '原任务的总墙钟预算已耗尽。': 'The original run has reached its wall-clock time limit.',
    '本次模拟的总墙钟时限已耗尽。': 'This simulation has reached its wall-clock time limit.',
    '独立执行宿主尚未运行，请从宿主终端启动执行服务。': 'Start the execution service in a terminal on the workbench host before launching a run.',
    '当前任务不能终止；请查看任务状态。': 'This task cannot be stopped in its current state. Check the run status.',
    '旧版本任务不支持安全终止，请使用原执行终端停止。': 'Stop this legacy task from its original execution terminal.',
    '本地数据登记已变更，请重新生成计划。': 'The local data registration has changed. Generate a new plan.',
    '准备配置已变更，请重新生成计划。': 'The preparation settings have changed. Generate a new plan.',
    '当前任务不能新建尝试。': 'A new attempt cannot be created in the current task state.',
    '本次运行尚无已验收的结果报告。': 'This run has no accepted results report yet.',
    '模型任务仍在运行，不能清除结果。': 'Wait for the model run to finish before clearing its results.',
    '结果清除未完成，请检查文件权限后重试；原运行回执已保留。': 'Some results could not be cleared. Check file permissions and try again. The original run receipt was retained.',
    '用户已终止模拟，运行产物和日志已保留。': 'The user stopped the simulation. Outputs and logs were retained.',
    '率定累计时限耗尽。': 'Calibration reached its cumulative time limit.',
    '数值命令超过执行时限。': 'The numerical computation exceeded its time limit.',
    '自定义站点模拟未完成': 'The simulation for the custom station did not finish.',
    '输入准备未完成': 'Input preparation did not finish.',
    '率定配置无效。': 'The calibration configuration is invalid.',
    '率定配置的流域信息无效。': 'The basin information in the calibration configuration is invalid.',
    '率定配置与提取记录或汇流位置不一致。': 'The calibration settings do not match the delineation record or outlet.',
    '请先选择率定用途。': 'Select Calibration as the run purpose first.',
    '请选择可读取的日流量 CSV 文件。': 'Select a readable daily discharge CSV file.',
    '流量文件须使用 WSL 绝对路径或 Windows 盘符路径。': 'Enter an absolute WSL path or a Windows drive path for the discharge file.',
    '率定配置包含不支持的字段。': 'The calibration configuration contains unsupported fields.',
    '请选择自定义流量或 GRDC 观测。': 'Select custom discharge data or GRDC observations.',
    '自定义日流量须为 CSV 文件。': 'Custom daily discharge data must be a CSV file.',
    '自定义站点不能使用 GRDC 站号。': 'A custom station must not use a GRDC station ID.',
    '请填写明确的 GRDC 站号。': 'Enter the GRDC station ID.',
    'GRDC 观测路径由本地站点目录确定。': 'The local station catalog determines the path to the GRDC observations.',
    '请完整填写率定期，验证期可同时留空。': 'Enter both calibration dates. Both validation dates may be left blank.',
    '验证期起止日期必须同时填写或同时留空。': 'Enter both validation dates or leave both blank.',
    '率定参数修改须为按参数名称组织的对象。': 'Group calibration parameter changes by parameter name in an object.',
    '率定参数名称须为文本。': 'Calibration parameter names must be text.',
    '已提取点站的 GRDC 检查需要独立出口绑定文件。': 'A GRDC check at a delineated station requires a separate file that links the station to its outlet.',
    '请选择 CMA-ES 或 SCE-UA。': 'Select CMA-ES or SCE-UA.',
    '流量文件不存在、不是普通文件或大于 64 MiB。': 'Choose an existing, regular discharge file no larger than 64 MiB.',
    'GRDC 站号须唯一对应本地目录中的一条记录。': 'The GRDC station ID must match exactly one entry in the local catalog.',
    'GRDC 站点目录存在元数据冲突，请先核实。': 'Resolve the conflicting metadata in the GRDC station catalog first.',
    'GRDC 观测路径不在登记的数据目录内。': 'The GRDC observation file is outside the registered data directory.',
    '自定义流量须绑定已提取的自定义站点，请先按站点坐标提取流域。': 'To use custom discharge data, first delineate the catchment at the custom station coordinates, then link that station to the data.',
    '流量文件在检查期间发生变化，请重新检查。': 'The discharge file changed during the check. Check it again.',
    'KGE 需要至少两天有变化且均值为正的有效流量。': 'KGE requires at least two days of valid discharge with nonzero variation and a positive mean.',
    '此提取记录已绑定 GRDC 站点，必须使用该站点的日流量序列。': 'This record is linked to a GRDC station. Use its daily discharge series.',
    '流量文件已改变，请重新检查并创建新计划。': 'The discharge file changed. Check it again and create a new plan.',
    'GRDC 站点目录已改变，请创建新计划。': 'The GRDC station catalog has changed. Create a new plan.',
    '至少需要启用一个率定参数。': 'Enable at least one calibration parameter.',
    '结果文件编号无效。': 'The result file ID is invalid.',
    '该文件未登记在本次分析结果中。': 'This file is not listed in the analysis results for this run.',
    '命令未返回结构化结果。': 'The command returned no structured result.',
    '总时限登记须提供 UTC 起点、正整数秒数和授权依据。': 'Specify the UTC start time, the duration in positive whole seconds, and authorization for the total time limit.',
    '总时限起点须为已发生的 UTC 时间。': 'The total time limit must start at a UTC time in the past.',
    '总时限的 UTC 起点或秒数无效。': 'The start time or duration for the total time limit is invalid.',
    '未知工具或额外参数；不能提交命令、路径或配置覆盖。': 'Unknown tool or arguments. Commands, paths and configuration overrides cannot be submitted here.',
    '运行结果路径与原计划绑定不一致，或原准备配置已改变；拒绝清除或访问。': 'Results cannot be accessed or cleared because the path differs from the original plan or the preparation settings have changed.',
    '工具参数必须是对象。': 'Tool arguments must be an object.',
    'MERIT-Basins 源分区在准备计划时已变更，请重新准备空间证据。': 'The MERIT-Basins source partition changed during planning. Prepare the spatial evidence again.',
    '运行产物须写入登记的数据盘独立目录。': 'Write run outputs to a separate directory on the registered data drive.',
    '提交键须为 1–128 个字母、数字或 ._:- 字符。': 'Use 1–128 letters, digits or ._:- characters for the submission key.',
    'VICGlobal 选源证据缺失，请重新生成计划。': 'The VICGlobal source-selection evidence is missing. Generate a new plan.',
    'VICGlobal 选源证据已变更，请重新生成计划。': 'The VICGlobal source-selection evidence has changed. Generate a new plan.',
    '请提供不超过 2048 字的实际助手交付摘要。': 'Summarize what the assistant delivered, using up to 2,048 characters.',
    '本地数据登记在启动前变更，请重新生成计划。': 'The local data registration changed before launch. Generate a new plan.',
    '任务与本轮提交的流域或时段不一致。': 'The task does not match the basin or period submitted for this turn.',
    '请先登记本项目的 calibration_python Conda 解释器。': 'Register the project Conda interpreter for calibration_python first.',
    '率定须使用本项目 .venv/ 下独立且可执行的 Conda 解释器。': 'Calibration requires a dedicated executable Conda interpreter in the project .venv/ directory.',
    '本地数据登记在准备计划时已变更，请重新生成计划。': 'The local data registration changed during planning. Generate a new plan.',
    '提交的计划摘要与已保存计划不一致。': 'The submitted plan digest differs from the saved plan.',
    '仅可登记已结束的尝试及其实际助手交付。': 'Only finished attempts and their actual assistant deliveries can be registered.',
    '新尝试必须沿用原总墙钟截止时间。': 'A new attempt must keep the original wall-clock deadline.',
    '该计划已有提交记录，请用原提交键或 Run ID 查询。': 'This plan was already submitted. Look it up with the original submission key or run ID.',
    '同一控制目录已有独立执行宿主。': 'An execution host is already using this control directory.',
    '本次尝试已有交付记录。': 'A delivery has already been recorded for this attempt.',
    '运行索引编号不一致，拒绝清除。': 'Results cannot be cleared because the run index ID does not match.',
    '提交键已绑定不同计划或预算。': 'This submission key is linked to a different plan or budget.',
    '取消收尾记录与本次执行尝试不符。': 'The cancellation record does not match this execution attempt.',
    '仍有活动的数值执行进程，底层记录留待核查。': 'Numerical processes are still running. Their execution records are available for review.',
    '率定 Run 的最佳参数需单独核验。': 'The best parameters from this calibration run need an independent check.',
    '该 Run 的参数阶段尚未完成。': 'The parameter stage for this run is incomplete.',
    '读取期间参数阶段记录已更新。': 'The parameter stage record changed while it was being read.',
    '参数阶段缺少已登记的参数、domain 或产物指纹。': 'The parameter stage is missing its registered parameters, domain or output fingerprint.',
    '参数或 domain 与验收时的指纹不一致。': 'The parameter or domain fingerprint differs from the accepted fingerprint.',
    '结果索引超出读取上限。': 'The results index exceeds the read limit.',
    '结果索引格式无效。': 'The results index has an invalid format.',
    '结果路径不属于当前任务，或包含符号链接。': 'The result path is outside this task or contains a symbolic link.',
    '结果文件不存在或超出读取上限。': 'The result file is missing or exceeds the read limit.',
    '本次运行的结果已清除或正在清除。': 'The results for this run have been cleared or are being cleared.',
    '率定报告缺少匹配的最优复跑核验。': 'The calibration report lacks a matching verification of the best-parameter rerun.',
    '该阶段缺少结果报告的验收指纹。': 'This stage lacks an accepted fingerprint for the results report.',
    '结果报告与验收时的指纹不一致。': 'The results report differs from its accepted fingerprint.',
    '报告的流量单位或时段与本次运行不一致。': 'The discharge units or dates in the report differ from this run.',
    '补绘目录与本次已验收的模拟不一致。': 'The additional plots directory does not match the accepted simulation.',
    '补绘分析报告未登记。': 'The additional analysis report is not registered.',
    '补绘文件路径或文件名无效。': 'An additional plot has an invalid file path or name.',
    '补绘产物与登记指纹不一致。': 'The additional plot outputs differ from their registered fingerprints.',
    '补绘日历、站点或观测评分与本次结果不一致。': 'The dates, station or observation scores for the additional plots differ from this run.',
    '补绘降水未登记。': 'Precipitation data for the additional plots are not registered.',
    '率定最优复跑与独立核验记录不一致。': 'The best-parameter rerun differs from the independent verification record.',
    '率定结果路径不属于当前任务。': 'The calibration results path does not belong to this task.',
    '固定分析尚未完成。': 'The fixed analysis is still incomplete.',
    '分析报告与当前模型回执不一致。': 'The analysis report does not match the current model run receipt.',
    '流量评价尚无完整的结果回执。': 'The discharge evaluation does not yet have a complete results receipt.',
    '评价产物未完整登记在本次分析清单中。': 'The analysis manifest does not list all evaluation outputs.',
    '分析产物指向另一个运行目录。': 'The analysis output points to a different run directory.',
    '率定分析产物与独立核验指纹不一致。': 'The calibration analysis output differs from the independent verification fingerprint.',
    '分析文件清单未登记报告。': 'The analysis file manifest does not list the report.',
    '逐日观测配对表未登记在本次分析清单中。': 'The analysis manifest does not list the daily observation pairs table.',
    '日降水表未登记在本次分析清单中。': 'The analysis manifest does not list the daily precipitation table.',
    '本次分析回执或登记结果不可读取，请检查该运行的产物。': 'Could not read the analysis receipt or registered results. Check the outputs for this run.',
    '流量评价与本次模拟出口不一致。': 'The discharge evaluation uses a different outlet from this simulation.',
    '逐日观测配对表缺少必要列。': 'Required columns are missing from the daily observation pairs table.',
    '逐日观测配对表日期重复、未排序或超出模拟时段。': 'Dates in the daily observation pairs table are duplicated, unsorted or outside the simulation period.',
    '逐日观测配对表的模拟值与当前流量结果不一致。': 'Simulated values in the daily observation pairs table differ from the current discharge results.',
    '逐日观测配对表包含无效观测流量。': 'The daily observation pairs table contains invalid observed discharge.',
    '逐日观测配对表未覆盖完整模拟日历；缺测观测也须保留日期。': 'The daily observation pairs table must include all simulation dates, including days with missing observations.',
    '日降水的单位或面积口径无效。': 'The daily precipitation units or area basis are invalid.',
    '日降水表缺少所需字段。': 'Required fields are missing from the daily precipitation table.',
    '降水日期与流量日期不一致。': 'Precipitation and discharge dates do not match.',
    '日降水包含无效值。': 'Daily precipitation contains invalid values.',
    '日降水超出流量日历。': 'Daily precipitation extends beyond the discharge dates.',
    '流量单位不是已支持的 m3/s。': 'Discharge must be in m³/s.',
    '本次结果需要唯一的流量出口。': 'These results require exactly one discharge outlet.',
    '本次分析未登记唯一逐日流量表。': 'The analysis must register exactly one daily discharge table.',
    '流量表与报告中的站点不一致。': 'The discharge table and report refer to different stations.',
    '流量表日期重复或未按日期排序。': 'Discharge dates are duplicated or unsorted.',
    '逐日流量表超出读取上限，请读取原始结果。': 'The daily discharge table exceeds the read limit. Open the original results.',
    // Meteorology and parameter readiness.
    '气象来源根目录须使用登记的绝对路径': 'Use the registered absolute path for the meteorological data root.',
    '气象文件格式必须位于登记目录内': 'Meteorological file patterns must resolve within the registered directory.',
    'MSWEP/MSWX 须为每个变量、每一天登记独立原始文件': 'Register a separate MSWEP/MSWX source file for each variable and day.',
    '文件没有时间坐标': 'The file has no time coordinate.',
    '时间坐标超过轻量检查范围': 'The time coordinate is too large for the quick check.',
    '原始变量或时间坐标缺失': 'The source variable or time coordinate is missing.',
    '原始变量单位与 MSWEP/MSWX 产品不符': 'The source variable units do not match the MSWEP/MSWX product.',
    '日记录须使用公历': 'Daily records must use the Gregorian calendar.',
    '原始逐日时间须标记当日 00:00 UTC': 'Daily source records must be timestamped at 00:00 UTC.',
    '年文件须按顺序覆盖完整日历年': 'Annual files must cover a complete calendar year in order.',
    '日时间边界须与时间轴逐日对应': 'Each day on the time axis must have matching time bounds.',
    '日时间边界须从当日 UTC 午夜到次日午夜': 'Daily time bounds must run from one UTC midnight to the next.',
    '原始文件时区与 UTC 日界冲突': 'The source time zone is inconsistent with UTC day boundaries.',
    '原始文件日界与 UTC 午夜冲突': 'The source day boundary differs from midnight UTC.',
    '原始变量日统计方式与产品角色不符': 'The source daily statistic does not match the intended product variable.',
    'MSWX 风速须为 10 m 高度': 'MSWX wind speed must be referenced to a height of 10 m.',
    'VICGlobal 分区提示须将分区映射到区域名。': 'Map each VICGlobal partition hint to a region name.',
    'VICGlobal 区域原始目录须统一登记在 vicglobal_sources。': 'Register the regional VICGlobal source directories in vicglobal_sources.',
    '尚未登记 VICGlobal 区域原始目录。': 'Register the regional VICGlobal source directories.',
    'VICGlobal 源需登记区域名称及绝对目录。': 'Register the region name and an absolute directory for each VICGlobal source.',
    '缺少实际建模范围，请先核对流域空间证据。': 'The model extent is missing. Check the spatial evidence for this basin.',
    '流域经度范围跨 180°、超出常规经度或不连续，当前参数构建需要单一连续经度网格，请复核建模边界。': 'The basin crosses 180°, exceeds the longitude range or has a gap. Check the boundary. Parameter preparation requires a continuous longitude grid.',
    '流域纬度范围无效。': 'The latitude range for this basin is invalid.',
    '流域内部参考点或已确认出口与建模范围不一致，请复核。': 'Check the reference point or confirmed outlet against the model extent.',
    '缺少流域内部参考点或已确认出口，无法核验局部活动掩膜。': 'An interior basin reference point or confirmed outlet is required to check the local active-cell mask.',
    '没有单一 VICGlobal 区域覆盖完整建模范围，请复核流域边界。': 'No single VICGlobal region covers the full model extent. Check the basin boundary.',

    // Chat, saved settings and record management.
    '界面语言无效。': 'Select a supported interface language.',
    '共用 chat 目录不能是符号链接。': 'The shared chat directory cannot be a symbolic link.',
    'model_auto_compact_token_limit 应小于 model_context_window，留出回复空间。': 'Set model_auto_compact_token_limit below model_context_window to leave room for the response.',
    'base_url 应填写 API 基础地址，例如 https://服务商/v1。': 'Set base_url to the API base address, such as https://provider/v1.',
    'api_key 不能包含换行。': 'Remove the line break from api_key.',
    '工具请求不属于当前对话轮次。': 'The tool request belongs to a different conversation turn.',
    '计划中的观测或评价数据与当前确认配置不一致，请重新保存并生成计划。': 'The planned observation or evaluation data differ from the confirmed configuration. Save it again and generate a new plan.',
    '任务不属于这条提取记录。': 'This task belongs to a different delineation record.',
    '该 Run 不属于这条提取记录。': 'This run belongs to a different delineation record.',
    '请指定 Run 编号、模型阶段及可选的配置文件编号。': 'Specify the run ID, model stage and optional configuration file ID.',
    '请指定运行编号和支持的 VIC 参数名。': 'Specify the run ID and a supported VIC parameter name.',
    'Codex 连接已断开。': 'Codex disconnected.',
    'Codex 连接已断开，请重新连接。': 'Codex disconnected. Reconnect to continue.',
    'Codex 进程已退出，请重新连接。': 'The Codex process exited. Reconnect to continue.',
    'Codex 响应超时，请重新连接。': 'Codex timed out. Reconnect to continue.',
    'Codex 请求失败': 'The Codex request failed.',
    'Harness 请求失败': 'The harness request failed.',
    '工具调用异常，模型仅返回了未执行的工具文本。': 'The model returned tool-call text without executing the tool.',
    '请在当前配置中登记独立 Codex CLI 的 codex_executable。': 'Set codex_executable to the standalone Codex CLI in the current profile.',
    '登记的独立 Codex CLI 不可执行，请核对 codex_executable。': 'Check codex_executable. The registered Codex CLI cannot be executed.',
    '无法读取助手系统提示词。': 'The assistant system instructions could not be read.',
    '助手系统提示词不能为空。': 'The assistant system instructions are empty.',
    '当前记录已绑定持续对话；需要独立对话时请创建新会话。': 'This record already has a conversation. Create a new session for a separate conversation.',
    '请先停止当前回复。': 'Stop the current response first.',
    '请等待当前回复完成。': 'Wait for the current response to finish.',
    '本地会话记录不可用，已有消息已保留；请创建新会话。': 'The local session record is unavailable. Your messages have been retained. Create a new session.',
    '消息需为 1–16000 个字符。': 'Enter a message between 1 and 16,000 characters.',
    '请先连接 Codex，或等待当前回复完成。': 'Connect to Codex or wait for the current response to finish.',
    '请先连接助手，或等待当前回复完成。': 'Connect to the assistant or wait for the current response to finish.',
    '模型未返回可显示的回复，请重试。': 'The model returned no displayable response. Try again.',
    'API 请求失败，请检查地址、密钥、模型及 Responses API 支持。': 'The API request failed. Check the URL, API key, model and Responses API support.',
    'Harness 回复超时，已保留本轮记录。': 'The harness timed out. The conversation turn was retained.',
    'Harness 输出超过本轮日志预算。': 'Harness output exceeded the log limit for this turn.',
    'Harness 未返回完整回复，请检查本轮执行记录。': 'The harness returned an incomplete response. Check the execution record for this turn.',
    '保存的助手配置无效。': 'The saved assistant settings are invalid.',
    '请检查 config/harness/launcher.local.json 中所选配置的模型、协议和凭据。': 'Check the model, protocol and credentials for the selected profile in config/harness/launcher.local.json.',
    '请等待当前回复结束后切换 harness 或模型。': 'Wait for the current response to finish before switching the harness or model.',
    'profile 必须是已登记的配置名，或 null。': 'Use a registered profile name or null.',
    '所选 harness 配置无效，请修改配置后重新连接。': 'The selected harness profile is invalid. Update the profile and reconnect.',
    '提取记录编号无效。': 'The delineation record ID is invalid.',
    '请先选择一条已完成的提取记录。': 'Select a completed delineation record first.',
    '当前服务未启用 harness 配置选择。': 'Harness profile selection is disabled for this service.',
    '这条记录正在处理模型任务，请稍后修改配置。': 'Wait for the model task to finish before changing the settings.',
    '配置已在其他窗口更新，请重新打开配置。': 'The settings were updated in another window. Reopen the configuration.',
    '请等待当前回复结束后修改配置。': 'Wait for the current response to finish before changing the settings.',
    '模拟配置无效。': 'The simulation configuration is invalid.',
    '模拟配置的流域信息无效。': 'The basin information in the simulation configuration is invalid.',
    '模拟配置与提取记录不一致。': 'The simulation settings do not match the delineation record.',
    '配置已变更，请重新载入这条提取记录。': 'The settings have changed. Reload this delineation record.',
    '这条记录正在处理模型任务，请稍后删除。': 'Wait for the model task to finish before deleting this record.',
    '这条记录正在对话，请等待回复结束。': 'Wait for the current response to finish.',
    '这条记录仍有模型任务运行中，暂时不能删除。': 'Wait for the model run to finish before deleting this record.',
    '正在准备或提交模型任务，暂时不能清除结果。': 'Wait for task preparation or submission to finish before clearing results.',
    '运行结果已变更，请重新打开删除窗口。': 'The run results have changed. Reopen the deletion dialog.',
    '没有可清除的结果，或结果仍被其他提取记录使用。': 'There are no results to clear, or another delineation record still uses them.',
  };

  // These messages originate in the HTTP service or the browser.
  const chinese = {
    'Failed to fetch': '无法连接工作台服务，请检查连接后重试。',
    'NetworkError when attempting to fetch resource.': '无法连接工作台服务，请检查连接后重试。',
    'Load failed': '无法加载工作台数据，请检查连接后重试。',
    'Unknown endpoint': '工作台服务不支持此请求，请核对前后端版本。',
    'Invalid saved extraction job': '保存的流域提取记录无效。',
    'Invalid basin context': '流域信息无效。',
    'Invalid COMID': 'MERIT COMID 无效。',
    'Invalid simulation draft': '模拟配置草稿无效。',
    'Localhost only': '请通过本机地址访问工作台。',
    'Origin rejected': '服务不接受此页面来源的请求。',
    'Expected application/json': '请求须使用 application/json 格式。',
    'Invalid request size': '请求大小超出允许范围。',
    'Expected a JSON object': '请求内容须为 JSON 对象。',
    'Expected run action and extraction record ID': '请求须包含运行操作和提取记录编号。',
    'Unknown run action': '无法识别运行操作。',
    'Invalid cleanup option': '结果清除选项无效。',
    'Unknown action or invalid fields': '操作或请求字段无效。',
    'Expected a positive integer COMID': 'COMID 须为正整数。',
    'Expected record, message and configuration revision': '请提供提取记录、消息和配置版本。',
    'Expected extraction record ID and optional profile': '请提供提取记录编号，可选填助手配置名。',
    'profile must name a configured profile or be null': 'profile 须为已登记的配置名或 null。',
    'Expected extraction record ID': '请提供提取记录编号。',
    'Unknown harness profile': '未找到该助手配置。',
    'Unsupported harness': '不支持该 Harness。',
    'Cannot read profile TOML configuration': '无法读取 TOML 格式的助手配置。',
    'Unknown launcher configuration fields': '任务启动器配置包含未识别的字段。',
    'Unsupported launcher schema_version': '当前服务不支持启动器配置的 schema_version。',
    'profiles must be a nonempty object': 'profiles 配置须为非空对象。',
    'Invalid profile name or configuration': '助手配置名或配置内容无效。',
    'default_profile must name a configured profile': 'default_profile 须使用已登记的助手配置名。',
    'Unknown harness profile fields': '助手配置包含未识别的字段。',
    'Harness profile must be an object': '助手配置须为对象。',
    'Unsupported harness; choose codex, claude, opencode or deepseek': '请选择 codex、claude、opencode 或 deepseek。',
    'base_url must be an HTTP(S) endpoint without credentials, query or fragment': 'base_url 须使用 HTTP(S) 地址，不含凭据、查询参数或片段。',
    'executable must be an absolute path': 'executable 须填写可执行文件的绝对路径。',
    'Unsupported model options': '当前模型选项不受支持。',
    'Codex model options apply only to the codex harness': 'Codex 模型选项仅适用于 codex。',
    'timeout_seconds must be a positive integer': 'timeout_seconds 须为正整数。',
    'model must be a nonempty string or list of model names': 'model 须填写模型名称或非空的模型名称列表。',
    'model list contains duplicate names': 'model 列表中有重复的模型名称。',
  };

  const patterns = [
    [/^已有 (\d+) 个流域提取任务正在运行或排队。$/, '$1 basin delineation jobs are running or queued.'],
    [/^流域并发已达上限（(\d+)），请在有空闲席位后提交。$/, 'All $1 basin run slots are occupied. Submit when a slot is available.'],
    [/^附近 ([\d.e+-]+) km 内没有 MERIT 河段，请靠近河网选点。$/, 'No MERIT reach was found within $1 km. Select a point closer to the river network.'],
    [/^缺少 COMID (\d+) 的源分区。$/, 'The source partition for COMID $1 is missing.'],
    [/^源分区中没有 COMID (\d+)。$/, 'COMID $1 is missing from the source partition.'],
    [/^最终原生汇流点不在所选 COMID (\d+) 对应的 D8 河道链上，已停止提取；请复核候选河段。$/, 'Delineation stopped because the native outlet is outside the D8 channel for COMID $1. Review the candidate reaches.'],
    [/^自定义站点参数无效：(\w+)$/, 'Invalid custom station parameter: $1.'],
    [/^无法在有效原生窗口内核验所选 COMID (\d+) 两端的连续 D8 河道$/, 'A continuous D8 channel could not be verified between the endpoints of COMID $1 within the native grid window'],
    [/^目标上游面积 ([+\-\d.e]+) km²，允许面积偏差 ([\d.]+%)$/, 'Target upstream area: $1 km², allowed deviation: $2'],
    [/^目标上游面积 ([+\-\d.e]+) km²，允许面积偏差 ([\d.]+%)，允许范围 ([+\-\d,.e]+)–([+\-\d,.e]+) km²$/, 'Target upstream area: $1 km², allowed deviation: $2 (range $3–$4 km²)'],
    [/^半径内面积最接近的像元为 ([\d,.]+) km²，偏差 ([+-][\d.]+%)，距吸附参考点 ([\d.]+) m$/, 'The closest area match within the radius is $1 km² ($2), at a distance of $3 m from the snap reference point'],
    [/^距吸附参考点 ([\d.]+) m、上游面积 ([\d.]+) km²$/, '$1 m from the snap reference point, with an upstream area of $2 km²'],
    [/^需要 ([\d,]+) 个像元，预计占用 ([\d.e+-]+) GiB，当前上限为 ([\d,]+) 个像元、([\d.e+-]+) GiB$/, 'The basin requires $1 cells and an estimated $2 GiB. The limits are $3 cells and $4 GiB'],
    [/^完整上游原生窗口超过像元预算$/, 'The full native upstream window exceeds the cell limit'],
    [/^完整上游原生窗口超过内存预算$/, 'The full native upstream window exceeds the memory limit'],
    [/^完整上游原生窗口超过像元和内存预算$/, 'The full native upstream window exceeds the cell and memory limits'],
    [/^(.+?) 已通过建模范围和局部活动掩膜核验$/, '$1 passed the modelling extent and local active-cell mask checks.'],
    [/^(\d{4}-\d\d-\d\d)–(\d{4}-\d\d-\d\d)（含 MetSim 历史）$/, '$1–$2 (including MetSim history)'],
    [/^(\d{4}-\d\d-\d\d)–(\d{4}-\d\d-\d\d)（含 MetSim 历史）；(\d+) 个年文件的完整日序列、单位和日界已核对$/, '$1–$2 (including MetSim history). Daily coverage, units and day boundaries were checked in all $3 annual files.'],
    [/^(\d{4}-\d\d-\d\d)–(\d{4}-\d\d-\d\d)（含 MetSim 历史）；(\d+) 个逐日文件名齐备，各变量首末文件的单位、日界已核对；逐日数据由正式准备核验$/, '$1–$2 (including MetSim history). All $3 daily files were found. Units and day boundaries were checked in the first and last file for each variable. Daily data are verified during preparation.'],
    [/^缺少 (\d+) 个气象文件：(.+)$/, 'Missing meteorological files ($1): $2'],
    [/^(.+) 缺少所需时间记录：(\d{4}-\d\d-\d\d(?:T\d\d)?)$/, '$1 is missing a required time record: $2'],
    [/^气象文件须含 (\d+) 个日记录和 lat\/lon 维度$/, 'The meteorological file must have $1 daily records and lat/lon dimensions.'],
    [/^文件已找到，时间坐标待正式准备确认：(.+)$/, 'Files found. Preparation will verify their time coordinates: $1'],
    [/^请登记明确的版本快照：(.+)$/, 'Register a specific version snapshot for $1.'],
    [/^MSWEP：(.+)；MSWX：(.+)$/, 'MSWEP: $1, MSWX: $2'],
    [/^站点汇流范围在 0\.1° 网格上仅 (\d+) 列，当前 RVIC 参数生成至少需要 2 列$/, 'Grid columns covering the station catchment at 0.1°: $1. RVIC needs at least 2 columns to generate routing parameters.'],
    [/^0\.1° 范围为 (\d+) 列；有效网格由汇流构建确认$/, 'The 0.1° grid spans $1 columns. The routing step will check which cells are active.'],
    [/^已构建：(\d+) 个有效网格（0\.1°）$/, 'Built $1 active cells on the 0.1° grid.'],
    [/^(.+) 的 (lat|lon) 轴维度无效。$/, 'The $2 axis in $1 has invalid dimensions.'],
    [/^(.+) 的 (lat|lon) 轴需核验。$/, 'Check the $2 axis in $1.'],
    [/^(.+) 的活动掩膜维度需核验。$/, 'Check the active-cell mask dimensions in $1.'],
    [/^计划所用 VICGlobal 文件 (.+) 不可读，请重新核验。$/, 'Verify the planned VICGlobal file $1. It could not be read.'],
    [/^计划所用 VICGlobal 文件 (.+) 已改变，请重新核验并生成计划。$/, 'The planned VICGlobal file $1 changed. Verify it and generate a new plan.'],
    [/^(.+) 参数文件和 domain 的网格坐标不一致。$/, 'The parameter file and domain grid coordinates differ for $1.'],
    [/^VICGlobal (.+) 缺少或无法核验 (.+)，请检查区域文件和坐标／掩膜。$/, 'VICGlobal region $1 is missing $2 or it could not be verified. Check the regional files, coordinates and mask.'],
    [/^多个 VICGlobal 区域同时支持该流域（(.+)），请复核。$/, 'Multiple VICGlobal regions cover this basin ($1). Check the selection.'],
    [/^已覆盖流域范围的区域（(.+)）未通过局部活动掩膜核验，请复核。$/, 'The regions covering the basin ($1) failed the local active-cell mask check. Review the selection.'],
    [/^最大评估次数须为 (\d+) 至 (\d+) 的整数。$/, 'Enter a whole number from $1 to $2 for the maximum number of evaluations.'],
    [/^最低有效观测比例须大于 ([\d.]+) 且不超过 ([\d.]+)。$/, 'The minimum fraction of valid observations must be greater than $1 and at most $2.'],
    [/^(\w+) 须为正整数。$/, '$1 must be a positive integer.'],
    [/^率定期 (\d+)\/(\d+) 天有效，覆盖率低于设定比例 ([\d.]+)。$/, 'Only $1 of $2 calibration days have valid observations. Coverage is below the configured fraction of $3.'],
    [/^率定期 (\d+)\/(\d+) 天有效（([\d.]+)%）；缺测不补零。$/, '$1 of $2 calibration days have valid observations ($3% coverage). Missing values remain missing.'],
    [/^(\d+)\/(\d+) 日有效（([\d.]+)%）；不足覆盖率的指标将标为不可计算。$/, '$1 of $2 days have valid observations ($3% coverage). Metrics with insufficient coverage will be marked unavailable.'],
    [/^未登记可率定参数：(.+)$/, 'Unregistered calibration parameter: $1'],
    [/^(.+) 仅接受 lower、upper 和 enabled 参数修改。$/, 'Only lower, upper and enabled can be changed for $1.'],
    [/^(.+\.enabled) 须为布尔值。$/, '$1 must be true or false.'],
    [/^(.+\.(?:lower|upper)) 须为有限数值。$/, '$1 must be a finite number.'],
    [/^(\w+) 应为正整数（token 数）。$/, '$1 must be a positive token count.'],
    [/^(\w+) 应为 true 或 false。$/, '$1 must be true or false.'],
    [/^(\w+) 应为：(.+)$/, 'Select one of the following for $1: $2'],
    [/^请填写共享模型配置 (.+)。$/, 'Complete the shared model configuration in $1.'],
    [/^共享模型配置 (.+) 格式错误。$/, 'The shared model configuration in $1 has an invalid format.'],
    [/^(.+) 的 model 列表无效。$/, 'The model list in $1 is invalid.'],
    [/^请填写 ([^\n]+\.toml) 中的 ([A-Za-z_]+(?:、[A-Za-z_]+)*)$/, 'Set $2 in $1.'],
    [/^已有流域任务运行中：(.+)$/, 'A basin task is already running: $1'],
    [/^(\w+) 超过执行时限$/, 'Stage $1 exceeded its time limit.'],
    [/^(\w+) 已退出，但仍有未结束的下属进程。$/, 'Stage $1 exited with child processes still running.'],
    [/^([\w-]+) 退出码 (-?\d+): (.+)$/s, '$1 exited with code $2: $3'],
  ];

  function known(source) {
    if (Object.hasOwn(english, source)) return english[source];
    if (window.vicEnglish && Object.hasOwn(window.vicEnglish, source)) return window.vicEnglish[source];
    for (const [pattern, translation] of patterns) {
      if (pattern.test(source)) return source.replace(pattern, translation);
    }
  }

  function toEnglish(source) {
    if (!/\p{Script=Han}/u.test(source)) {
      // Released services and older saved records use different source languages.
      // Share the display text only for complete, cataloged service messages.
      const legacy = releaseRuntimeChinese[source];
      return Object.hasOwn(english, legacy) ? english[legacy] : source;
    }
    const match = known(source);
    if (match !== undefined) return match;
    // Native snapping diagnostics combine a fixed set of reasons, candidates and
    // numeric evidence. Translate only a fully recognised set of clauses.
    if (source.endsWith('已停止提取。') || source.endsWith('已停止提取，请复核站点坐标、上游面积和所选河段。')
        || source.endsWith('若只需查看 MERIT 单元边界，可选择“河段出口”后提取。')) {
      const parts = source.slice(0, -1).split(/[。；]/).map(part => {
        if (part.startsWith('候选：')) {
          const candidate = known(part.slice(3));
          return candidate && 'Candidates: ' + candidate;
        }
        return known(part);
      });
      if (parts.every(Boolean)) return parts.join('. ') + '.';
    }
    const distance = /^(.+。) 实际偏移 ([\d.]+) m，设定上限 ([\d.e+-]+) m。$/.exec(source);
    if (distance) {
      const reason = known(distance[1]);
      if (reason) return reason + ' Actual distance: ' + distance[2] + ' m. Limit: ' + distance[3] + ' m.';
    }
    const fileIssue = /^(.+\.nc4?)：(.+)$/.exec(source);
    if (fileIssue) {
      const reason = known(fileIssue[2]);
      if (reason) return fileIssue[1] + ': ' + reason;
    }
    if (source.startsWith('暂不能运行：')) {
      const detail = source.slice('暂不能运行：'.length);
      return 'Run blocked: ' + (known(detail) ?? detail.split('；').map(item => known(item) ?? item).join('; '));
    }
    for (const [prefix, translated] of diagnosticPrefixes) {
      if (source.startsWith(prefix)) {
        const detail = source.slice(prefix.length);
        return translated + (known(detail) ?? detail);
      }
    }
    return source;
  }

  const diagnosticPrefixes = [
    ['连接失败：', 'Connection failed: '],
    ['气象来源登记无效：', 'Invalid meteorological source registration: '],
    ['所选河段无法在本次原生窗口中完成 D8 链核验，已停止提取：', 'Delineation stopped. The D8 channel could not be verified in the native window: '],
    ['所选河段出口未通过原生 D8 核验：', 'The selected reach outlet failed the native D8 check: '],
    ['任务配置不可执行：', 'The task configuration cannot run: '],
    ['模型任务未完成：', 'The model task did not finish: '],
  ];

  // English runtime messages retain Chinese presentation in the workbench.
  const releaseRuntimeChinese = {
    'HySimAgent · Workbench': 'HySimAgent · 工作台',
    'Supported hydrological model': '支持的水文模型',
    'HySimAgent home': 'HySimAgent 首页',
    'Workbench': '工作台',
    'Map': '地图',
    'No GRDC station catalog is available on this workbench.': '此工作台未提供 GRDC 站点目录，站点图层不可用。',
    'Settings': '设置',
    'Close settings': '关闭设置',
    'Settings sections': '设置栏目',
    'Connections': '连接',
    'Model API': '模型 API',
    'Model settings': '模型设置',
    'User guide': '使用手册',
    'Choose your CLI and model in the conversation.': '在对话中选择 CLI 和模型。',
    'Default from configuration file': '配置文件指定的默认连接',
    'Provider': '服务商',
    'Custom API': '自定义 API',
    'Model IDs': '模型 ID',
    'Enter one ID per line. The connection test sends up to three short requests using only the first model to check API compatibility.': '每行填写一个模型 ID。连接测试仅使用第一个模型，最多发送三条简短请求来确认支持的 API 协议。',
    'API base URL': 'API 基础地址',
    'API key': 'API 密钥',
    'Install a CLI to start a conversation.': '请先安装 CLI，再开始对话。',
    'Open the installation guide': '查看安装说明',
    'Test connection': '测试连接',
    'Save connection': '保存连接',
    'Cancel': '取消',
    'Retry': '重试',
    'Restore default from configuration file': '恢复配置文件指定的默认连接',
    'CLIs on this host': '主机上的 CLI',
    'These guides are available offline.': '这些指南可离线阅读。',
    'Guide topics': '手册主题',
    'Getting started': '首次使用',
    'Model setup': '模型配置',
    'BLUMENAU case': 'BLUMENAU 示例',
    'Using the workbench': '工作台操作',
    'Reading results': '结果解读',
    'Leave blank to use the saved key for this endpoint.': '留空以继续使用此地址已保存的密钥。',
    'Key accepted for this test.': '本次测试已通过密钥验证。',
    'Saving stores the key on the workbench host.': '保存后，密钥存放在工作台所在主机。',
    'Unavailable': '不可用',
    'No model configured': '未配置模型',
    'Edit API connection': '编辑 API 连接',
    'Add API connection': '添加 API 连接',
    'Installed': '已安装',
    'Not detected': '未检测到',
    'Checking local configuration…': '正在检查本机配置…',
    'Sending a short request to the selected provider…': '正在向所选服务商发送简短测试请求…',
    'Connection test did not complete.': '连接测试未完成。',
    'Connection verified. Ready to save.': '连接测试通过，可以保存。',
    'Saved for new conversations.': '已保存为新会话的默认连接。',
    'Configuration file default restored.': '已恢复配置文件指定的默认连接。',
    'Loading guide…': '正在加载使用手册…',
    'Check again': '重新检测',
    'Unexpected response for the selected protocol.': '服务商响应与所选协议不符。',
    'Authentication failed (HTTP 401). Check that this API key was issued for the configured endpoint.': '身份验证失败（HTTP 401）。请核对密钥是否由当前 API 地址对应的平台签发。',
    'Access denied (HTTP 403). The request was refused. Check provider access and network restrictions.': '访问被拒绝（HTTP 403）。请检查服务商的访问权限和网络限制。',
    "Payment required (HTTP 402). Check the provider account's billing status or available balance.": '需要付款（HTTP 402）。请查看服务商账户的计费状态或可用余额。',
    'The provider rate limit or quota was reached.': '已达到服务商的请求频率或配额上限。',
    'Use the final provider endpoint. Redirects are disabled.': '请填写最终 API 地址，模型请求不跟随重定向。',
    'The provider rejected the test. Check the endpoint, model and protocol.': '服务商拒绝了测试请求，请核对地址、模型和协议。',
    'The provider could not be reached. Check the endpoint and network.': '无法连接服务商，请检查地址和网络。',
    'The private connection directory is unavailable.': '无法访问本机私有的连接配置目录。',
    'Set XDG_CONFIG_HOME outside the checkout before saving a workbench connection.': '请先将 XDG_CONFIG_HOME 指向项目目录之外，再保存工作台连接。',
    'Enter a valid API base URL.': '请输入有效的 API 基础地址。',
    'Enter a valid API base URL without credentials, query or fragment.': '请输入有效的 API 基础地址，不要附带凭据、查询参数或片段。',
    'Use HTTPS for remote providers or HTTP on loopback.': '远程服务须使用 HTTPS，本机回环地址可以使用 HTTP。',
    'Unsupported connection fields.': '连接表单中包含不支持的字段。',
    'Select a CLI compatible with the API protocol.': '请选择与 API 协议兼容的 CLI。',
    'Enter a valid model ID.': '请输入有效的模型名称。',
    'Enter a list of unique model IDs.': '请填写模型 ID 列表，每个 ID 只填写一次。',
    'Enter an API key for this endpoint and protocol.': '请输入此地址和协议对应的 API 密钥。',
    'The selected CLI is unavailable on the workbench host.': '工作台主机无法使用所选的 CLI。',
    'Test the connection before saving.': '保存前请先测试连接。',
    'The connection test expired. Test the connection again.': '连接测试结果已过期，请重新测试连接。',
    'Connection settings changed. Refresh and test again.': '连接配置已变更，请重新检测并测试连接。',
    'The installed CLI changed. Refresh and test again.': '检测到本机 CLI 已变更，请重新检测并测试连接。',
    'A file-managed default is required to restore this setting.': '没有可以从配置文件恢复的默认连接。',
  "# Batch station snapping review": "# 批次站点吸附复核",
  "| GRDC station ID | Draft revision | Status | COMID | Original station coordinates | D8 outlet | Snapping distance m | GRDC area km² | D8 station basin area km² | Area difference | Figure |": "| GRDC 站号 | 草稿修订 | 状态 | COMID | 原站坐标 | D8 出口 | 吸附距离 m | GRDC 面积 km² | D8 站域面积 km² | 面积偏差 | 图件 |",
  "The operator directory must be a real path separate from the execution registry directory.": "操作员目录须为独立于执行登记目录的真实路径。",
  "Provide a dedicated directory owned by the actual operator with permissions 0700.": "请提供实际操作员所有、权限为 0700 的专用目录。",
  "Invalid batch review ID.": "批次复核编号无效。",
  "The batch review directory must not be accessed through a symbolic link.": "批次复核目录不应通过符号链接访问。",
  "Ready for confirmation": "可确认",
  "Candidate selection required": "待选候选",
  "New extraction required": "待重新提取",
  "Awaiting spatial evidence": "待空间证据",
  "Awaiting draft": "待草稿",
  "Configuration incomplete": "待补配置",
  "Explicitly confirm the acceptable GRDC station IDs and the displayed configuration revision for each. For stations awaiting selection, regenerate the review figures before confirmation.": "请明确确认可接受的 GRDC 站号及其同版配置。待选站重新出图后再确认。",
  "The computation budget requires separate authorization.": "计算预算另行授权。",
  "The shared review list must contain 1 to 5 distinct GRDC stations.": "共用复核清单须含 1 至 5 个不同的 GRDC 站点。",
  "User confirmation must be bound to the displayed batch review ID and digest.": "用户确认须绑定所展示的批次复核编号和摘要。",
  "Only distinct GRDC station IDs that are ready for confirmation in this review revision may be confirmed.": "只可确认本版复核中可确认的唯一 GRDC 站号。",
  "The batch review file must not be accessed through a symbolic link.": "批次复核文件不应通过符号链接访问。",
  "The batch review content, control directory, or current registration does not match. Present the review again.": "批次复核内容、控制目录或当前登记不一致，请重新展示复核。",
  "The user confirmation ledger must not be accessed through a symbolic link.": "用户确认账本不应通过符号链接访问。",
  "The user confirmation receipt must not be accessed through a symbolic link.": "用户确认回执不应通过符号链接访问。",
  "Private directory dedicated to the operator": "操作员专用的私有目录",
  "List of stations to review, or an operator confirmation record containing the original message": "待复核站点列表或带原始消息的操作员确认记录",
  "Each station must provide a unique GRDC station ID and may provide the current draft and spatial record IDs.": "每站须提供唯一 GRDC 站号和可选的本次草稿、空间记录编号。",
  "Preserve the source, message ID, and original text of the actual user confirmation.": "请保留实际用户确认的来源、消息编号及原文。",
  "This user message has already been used for another review scope. Record a separate user confirmation.": "这条用户消息已用于其他复核范围，请记录独立的用户确认。",
  "The operator must save the human confirmation input in the dedicated directory.": "真人确认输入须由操作员存入专用目录。",
  "Invalid calibration evaluation limit.": "率定评估上限无效。",
  "The calibration stage record is missing.": "缺少率定阶段记录。",
  "The calibration directory does not match the current Run's stage record.": "率定目录与当前 Run 的阶段记录不一致。",
  "The calibration artifact registration does not match the current attempt.": "率定产物登记与当前尝试不一致。",
  "The calibration evaluation count does not match the registered limit.": "率定评估次数与登记上限不一致。",
  "The trial ledger is missing the calibration input identity.": "试次账本缺少率定输入标识。",
  "The best-parameter rerun directory does not match the registered location for this attempt.": "最优复算目录与本次尝试的登记位置不一致。",
  "The active records for search trials and the best-parameter rerun are inconsistent; progress needs verification.": "搜索试次和最优复算的活动记录不一致，进度待核实。",
  "The calibration progress file does not match the registered location for this attempt.": "率定进度文件与本次尝试的登记位置不一致。",
  "The calibration progress file must be a JSON object.": "率定进度文件应为 JSON 对象。",
  "The trial does not match the current calibration inputs or evaluation type.": "试次与当前率定输入或评估类型不一致。",
  "Invalid calibration trial status.": "率定试次状态无效。",
  "The cache-hit record does not match the current calibration.": "缓存命中记录与当前率定不一致。",
  "The calibration trial ledger is being updated.": "率定试次账本正在更新。",
  "Select a readable daily discharge CSV file.": "请选择可读取的日流量 CSV 文件。",
  "Enter an absolute WSL path or a Windows drive path for the discharge file.": "流量文件须使用 WSL 绝对路径或 Windows 盘符路径。",
  "The calibration configuration contains unsupported fields.": "率定配置包含不支持的字段。",
  "Select custom discharge data or GRDC observations.": "请选择自定义流量或 GRDC 观测。",
  "Enter both validation dates or leave both blank.": "验证期起止日期必须同时填写或同时留空。",
  "Group calibration parameter changes by parameter name in an object.": "率定参数修改须为按参数名称组织的对象。",
  "Select CMA-ES or SCE-UA.": "请选择 CMA-ES 或 SCE-UA。",
  "The discharge file is missing, is not a regular file, or exceeds 64 MiB.": "流量文件不存在、不是普通文件或大于 64 MiB。",
  "The local GRDC station catalogue has not been registered.": "本地 GRDC 站点目录尚未登记。",
  "The GRDC station ID must match exactly one local catalogue entry.": "GRDC 站号须唯一对应本地目录中的一条记录。",
  "Resolve the conflicting metadata in the GRDC station catalogue first.": "GRDC 站点目录存在元数据冲突，请先核实。",
  "No daily discharge file is registered for this GRDC station.": "该 GRDC 站点没有登记日流量文件。",
  "The GRDC observation file is outside the registered data directory.": "GRDC 观测路径不在登记的数据目录内。",
  "This record is linked to a GRDC station. Use its daily discharge series.": "此提取记录已绑定 GRDC 站点，必须使用该站点的日流量序列。",
  "The discharge file changed. Check it again and create a new plan.": "流量文件已改变，请重新检查并创建新计划。",
  "The GRDC station catalogue changed. Create a new plan.": "GRDC 站点目录已改变，请创建新计划。",
  "Enable at least one calibration parameter.": "至少需要启用一个率定参数。",
  "Custom daily discharge data must be a CSV file.": "自定义日流量须为 CSV 文件。",
  "A custom station must not use a GRDC station ID.": "自定义站点不能使用 GRDC 站号。",
  "Enter the GRDC station ID.": "请填写明确的 GRDC 站号。",
  "The local station catalogue determines the GRDC observation path.": "GRDC 观测路径由本地站点目录确定。",
  "Enter both calibration dates. Both validation dates may be left blank.": "请完整填写率定期，验证期可同时留空。",
  "The discharge file changed during the check. Check it again.": "流量文件在检查期间发生变化，请重新检查。",
  "Calibration parameter names must be text.": "率定参数名称须为文本。",
  "A GRDC check for a delineated station requires a separate outlet binding file.": "已提取点站的 GRDC 检查需要独立出口绑定文件。",
  "Custom discharge data must be bound to an extracted custom station. Delineate the basin at the station coordinates first.": "自定义流量须绑定已提取的自定义站点，请先按站点坐标提取流域。",
  "Discharge data": "流量数据",
  "The minimum valid observation fraction must be greater than {exclusiveMinimum} and no greater than {maximum}.": "最低有效观测比例须大于 {exclusiveMinimum} 且不超过 {maximum}。",
  "KGE requires at least two days of valid discharge with nonzero variation and a positive mean.": "KGE 需要至少两天有变化且均值为正的有效流量。",
  "Resume the same calibration search; the existing entry point verifies fingerprints of code, configuration, observations, artifacts, and environment.": "恢复同一率定搜索；既有入口会核对代码、配置、观测、产物与环境指纹。",
  "The routing outlet selected by the GRDC check differs from the extracted station. Extract again for this GRDC station; the outlet will not be moved automatically.": "GRDC 检查选定的汇流点与已提取站点不同，请按该 GRDC 站点重新提取；不会自动移动出口。",
  "The calibration search has no recovery record yet. A new attempt can be created; existing files are retained.": "率定搜索尚无恢复记录；可以新建尝试，原文件保留。",
  "Upstream inputs for calibration have not been fully prepared.": "率定的上游输入尚未准备完成。",
  "Calibration recovery inputs, configuration, code, or environment have changed. Create a new attempt.": "率定恢复输入、配置、代码或环境发生变化，请新建尝试。",
  "Strict CLI recovery requires explicit native-session mode.": "CLI 严格恢复需要显式原生会话模式。",
  "This record already has a conversation. Create a new session for a separate conversation.": "当前记录已绑定持续对话；需要独立对话时请创建新会话。",
  "Enter a message between 1 and 16,000 characters.": "消息需为 1–16000 个字符。",
  "The saved assistant settings are invalid.": "保存的助手配置无效。",
  "Wait for the current response to finish before switching the harness or model.": "请等待当前回复结束后切换 harness 或模型。",
  "The native-session configuration or fixed workspace has changed.": "原生会话的配置或固定工作区已变化。",
  "The saved native session ID does not match the requested recovery ID.": "保存的原生会话ID与指定恢复ID不一致。",
  "An existing delivery has no verified native session ID; recovery by creating a new session is prohibited.": "已有投递缺少真实原生会话ID，禁止新建会话恢复。",
  "Delivery of the previous turn is uncertain. Check the native events before proceeding; do not resend.": "上一轮送达状态不明，须先核对原生事件，禁止重发。",
  "Stop the current response first.": "请先停止当前回复。",
  "Connect to the assistant or wait for the current response to finish.": "请先连接助手，或等待当前回复完成。",
  "Check the model, protocol and credentials for the selected profile in config/harness/launcher.local.json.": "请检查 config/harness/launcher.local.json 中所选配置的模型、协议和凭据。",
  "Use a registered profile name or null.": "profile 必须是已登记的配置名，或 null。",
  "Wait for the current response to finish.": "请等待当前回复完成。",
  "The native delivery key is invalid or has already been sent; do not resend.": "原生投递键无效或已发送，禁止重发。",
  "The harness returned an incomplete response. Check the execution record for this turn.": "Harness 未返回完整回复，请检查本轮执行记录。",
  "Basin assistant": "流域助手",
  "This native-trial protocol requires a fixed Codex thread.": "此原生试验协议要求固定 Codex 线程。",
  "Strict recovery must be enabled to verify the original thread.": "核对原线程需要启用严格恢复。",
  "A native-trial session requires explicit verification of its thread binding.": "原生试验会话必须显式核对线程绑定。",
  "Connection failed: ": "连接失败：",
  "The selected harness profile is invalid. Update the profile and reconnect.": "所选 harness 配置无效，请修改配置后重新连接。",
  "The harness timed out. The conversation turn was retained.": "Harness 回复超时，已保留本轮记录。",
  "Stopped": "已停止",
  "Harness output exceeded the log limit for this turn.": "Harness 输出超过本轮日志预算。",
  "The native CLI reused a previous turn ID.": "原生CLI重复使用旧回合ID。",
  "The harness request failed.": "Harness 请求失败",
  "Calling project tools...": "正在调用项目工具…",
  "Calling the basin workflow...": "正在调用流域任务…",
  "The model returned tool-call text without executing the tool.": "工具调用异常，模型仅返回了未执行的工具文本。",
  "Check codex_executable. The registered Codex CLI cannot be executed.": "登记的独立 Codex CLI 不可执行，请核对 codex_executable。",
  "Set model_auto_compact_token_limit below model_context_window to leave room for the response.": "model_auto_compact_token_limit 应小于 model_context_window，留出回复空间。",
  "Set codex_executable to the standalone Codex CLI in the current profile.": "请在当前配置中登记独立 Codex CLI 的 codex_executable。",
  "The Codex process exited. Reconnect to continue.": "Codex 进程已退出，请重新连接。",
  "Set base_url to the API base address, such as https://provider/v1.": "base_url 应填写 API 基础地址，例如 https://服务商/v1。",
  "Remove the line break from api_key.": "api_key 不能包含换行。",
  "The assistant system instructions are empty.": "助手系统提示词不能为空。",
  "A native trial requires an independent record and a valid original-thread binding.": "原生试验需要独立记录及有效的原线程绑定。",
  "The native trial received an inconsistent turn identifier.": "原生试验收到不一致的回合标识。",
  "Codex timed out. Reconnect to continue.": "Codex 响应超时，请重新连接。",
  "The assistant system instructions could not be read.": "无法读取助手系统提示词。",
  "Task conversation archival failed; the original session was retained: ": "任务对话归档失败，原会话已保留：",
  " runtime telemetry archival failed: ": " 运行计量归档失败：",
  "Connect to Codex or wait for the current response to finish.": "请先连接 Codex，或等待当前回复完成。",
  "Codex disconnected. Reconnect to continue.": "Codex 连接已断开，请重新连接。",
  "The thread returned by Codex does not match this trial's binding.": "Codex 返回的线程与本次试验绑定不一致。",
  "Runtime telemetry for the current turn cannot be written yet: ": "当前轮次运行计量暂不可写：",
  "A native trial requires a unique turn key that has not been submitted.": "原生试验需要尚未投递的唯一回合键。",
  "Codex disconnected.": "Codex 连接已断开。",
  "Creating the first native-trial thread requires a new session and a new native-record directory.": "原生试验首次建线程需要全新的会话和原生记录目录。",
  "The native-trial thread, model configuration or tool contract differs from the frozen record.": "原生试验线程、模型配置或工具契约与冻结记录不符。",
  "The tool request belongs to a different conversation turn.": "工具请求不属于当前对话轮次。",
  "The local session record is unavailable. Your messages have been retained. Create a new session.": "本地会话记录不可用，已有消息已保留；请创建新会话。",
  "The Codex request failed.": "Codex 请求失败",
  "Reading project files or calculating...": "正在读取项目或计算…",
  "The model returned no displayable response. Try again.": "模型未返回可显示的回复，请重试。",
  "The API request failed. Check the URL, API key, model and Responses API support.": "API 请求失败，请检查地址、密钥、模型及 Responses API 支持。",
  "The scientific index is not bound to a unique task archive.": "科学索引未绑定唯一的任务归档。",
  "The selected Run has no formal archive record.": "选定 Run 的正式归档记录缺失。",
  "The scientific catalog and formal archive disagree on the Run, task or artifacts.": "科学目录和正式归档的 Run、任务或产物不一致。",
  "This Run's artifacts have been cleared, or cleanup is incomplete.": "该 Run 的产物已清理或清理未完成。",
  "The analysis ID is invalid.": "分析编号无效。",
  "Specify analysis_id when reading a file.": "读取文件须同时指定 analysis_id。",
  "This analysis is not in the selected Run or comparison group.": "所选 Run 或比较组中没有该分析。",
  "offset must be a nonnegative integer.": "offset 需要非负整数。",
  "Provide the name of a text, CSV, JSON or script file registered in the analysis.": "请提供分析中登记的文本、CSV、JSON 或脚本文件名。",
  "The analysis-file pagination range is invalid.": "分析文件分页范围无效。",
  "The selected analysis file is missing or points to another location.": "所选分析文件缺失或指向其他位置。",
  "No Harness/LLM is bound to the current session.": "当前会话没有已绑定的 Harness/LLM。",
  "Other basins or unbound evidence require an explicit user request and allow_cross_basin.": "其他流域或未绑定证据须用户明确要求并声明 allow_cross_basin。",
  "The Run does not belong to the currently bound record.": "Run 不属于本次已绑定记录。",
  "Provide a station ID, station name or COMID.": "请提供站号、站名或 COMID。",
  "Cross-basin analysis requires an explicit user request.": "跨流域分析需用户明确要求。",
  "The analysis file does not match the delivery manifest.": "分析文件与交付清单不一致。",
  "The selected Run's current attempt differs from the attempt bound to this session. Verify the historical attempt.": "所选 Run 的当前尝试与会话绑定的尝试不同，请核实历史尝试。",
  "The postprocessing output directory points to another location.": "补算结果目录指向其他位置。",
  "The evaluation configuration must contain only the config path.": "评价配置须且仅须包含 config 路径。",
  "Provide the absolute path to the evaluation configuration JSON.": "请填写评价配置 JSON 的绝对路径。",
  "The evaluation configuration must use an absolute WSL path or a Windows drive-letter path.": "评价配置须使用 WSL 绝对路径或 Windows 盘符路径。",
  "The evaluation configuration must be a readable JSON file no larger than 1 MiB.": "评价配置须为可读取且不超过 1 MiB 的 JSON 文件。",
  "The first evaluation day must be after the simulation start date, with at least one calendar year of warm-up.": "首个评价日必须晚于模拟开始日期，并保留至少一个日历年的预热。",
  "The warmup period in the evaluation JSON must run from the simulation start through the day before evaluation begins.": "评价 JSON 中的 warmup 须与模拟开始至首个评价日前一天一致。",
  "The evaluation observation file exceeds 64 MiB.": "评价观测文件超过 64 MiB。",
  "Evaluation inputs changed during the check. Check them again.": "评价输入在检查期间发生变化，请重新检查。",
  "The extraction record is missing an accepted station identity.": "提取记录缺少已接受的站点标识。",
  "The evaluation outlet must exactly match the current routing location: ": "评价出口须精确匹配当前汇流位置：",
  "The evaluation configuration or observation file changed. Check again and create a new plan.": "评价配置或观测文件已改变，请重新检查并创建新计划。",
  "Evaluation observations must correspond to the GRDC station bound to the extraction record.": "评价观测须对应提取记录绑定的 GRDC 站点。",
  "Evaluation observations must correspond to the current independent station identity.": "评价观测须对应当前独立站点标识。",
  "Observation location": "观测位置",
  "Explicitly bound to the reach outlet; spatial consistency between the observation station and this outlet has not been separately verified.": "已显式绑定河段出口；观测站与该出口的空间一致性未另行核验。",
  "Evaluation configuration": "评价配置",
  "Evaluation observations: ": "评价观测 ",
  "No task archive location has been registered.": "尚未登记任务归档位置。",
  "No unique registered batch matched. Check the batch ID.": "没有找到唯一匹配的已登记批次。请核对批次号。",
  "Specify a file path relative to this batch.": "请指定本批文件相对路径。",
  "Specify a file path.": "请指定文件路径。",
  "The selected file is not among this batch's readable deliverables.": "所选文件不属于本批可读交付材料。",
  "The diagnostic archive directory is outside this task.": "诊断归档目录超出本任务。",
  "Diagnostic artifact archival failed (": "诊断产物归档失败（",
  "Coverage uses the complete calendar between the file's start and end dates; missing observations are not filled with zeros.": "覆盖率按文件起止日期内的完整日历计算，缺测不补零。",
  "The local daily discharge file contains no dated records.": "本地日流量文件没有日期记录。",
  "Enter a valid GRDC station ID.": "GRDC 站号无效。",
  "The selected coordinates differ from the GRDC catalogue. Select the station again.": "选点坐标与 GRDC 站点目录不一致，请重新选择该站点。",
  "The observation file has just changed. Open the station again.": "观测文件刚刚发生变化，请重新打开站点。",
  "The local discharge file cannot be read. Check the data registration and access permissions.": "本地流量文件不可读取，请检查数据登记和访问权限。",
  "This module is for internal use by chat or expert diagnostics only.": "此模块仅供聊天或专家诊断内部调用。",
  "The cancellation finalization start time is invalid.": "取消收尾的开始时间无效。",
  "The cancellation finalization file is outside this task directory.": "取消收尾文件不在本次任务目录。",
  "Invalid cancellation finalization state format.": "取消收尾状态格式无效。",
  "The cancellation finalization lock is outside this task directory.": "取消收尾锁不在本次任务目录。",
  "The calibration directory does not match this task record.": "率定目录与本次任务记录不符。",
  "The calibration manifest does not match this attempt.": "率定清单与本次尝试不符。",
  "The calibration trial ledger does not match the input identity in this manifest.": "率定试次账本与本次清单的输入标识不符。",
  "The cancellation finalization start time is missing a time zone.": "取消收尾的开始时间缺少时区。",
  "Invalid task stage format for cancellation finalization.": "取消收尾的任务阶段格式无效。",
  "The calibration trial has no valid process group record.": "率定试次没有有效的进程组记录。",
  "Calibration model process groups are still active; the underlying records are retained for verification.": "仍有活动的率定模型进程组，底层记录留待核查。",
  "Reading the extraction cache": "读取提取缓存",
  "Tracing the upstream river network": "追踪上游河网",
  "Merging source basin boundaries": "合并原始流域边界",
  "Preparing display results": "整理显示结果",
  "No matching MERIT reach and catchment polygon files were found.": "未找到配对的 MERIT 河网与单元面文件。",
  "The source data changed after partition preparation. Rebuild the display cache.": "源数据在分区准备后发生变化，请重新构建显示缓存。",
  "Zoom in to see catchment polygons.": "放大地图以显示单元面",
  "The source data changed during the search. Search again.": "源数据在检索期间发生变化，请重新检索。",
  "The reference drainage area must be positive.": "参考汇水面积须为正数。",
  "The MERIT river network source changed during topology verification. Search again.": "MERIT 河网源在拓扑核验期间发生变化，请重新检索。",
  "The downstream MERIT reach does not refer back uniquely to the selected reach.": "下游 MERIT 河段未唯一回指所选河段。",
  "The source reach records are incomplete. Search again.": "原始河段记录不完整，请重新检索。",
  "The partition containing the adjacent MERIT reach is not registered.": "相邻 MERIT 河段所在分区未登记。",
  "The adjacent MERIT reach is missing from the registered topology.": "相邻 MERIT 河段在登记拓扑中缺失。",
  "The adjacent MERIT reach is missing from the source index.": "相邻 MERIT 河段在原始索引中缺失。",
  "The source geometry of the adjacent MERIT reach does not match the registered topology.": "相邻 MERIT 河段的原始几何与登记拓扑不一致。",
  "The source reach data at the confluence changed during verification.": "汇合点原始河段在核验期间发生变化。",
  "The local full-resolution vector cache changed. Prepare the partition again.": "本地精确矢量缓存发生变化，请重新准备该分区。",
  "The number of upstream catchments exceeds the interactive delineation limit. Select a reach farther upstream.": "上游单元超过当前交互提取上限，请选择更上游河段。",
  "The river network has no coordinate system. Set crs_if_missing using the source metadata.": "河网缺少坐标系，请依据源资料登记 crs_if_missing。",
  "The river network must use WGS84.": "河网坐标系不是 WGS84。",
  "The COMID does not match the local partition ID.": "COMID 与本地分区编号不一致。",
  "The river network contains empty geometry.": "河网含空几何。",
  "The source data changed during indexing. Try again.": "源数据在索引期间发生变化，请重试。",
  "The source data changed while building the global overview. Try again.": "源数据在全球概览构建期间发生变化，请重试。",
  "The adjacent MERIT tributary does not refer back to the same confluence reach.": "相邻 MERIT 支流未回指同一汇合河段。",
  "The source data changed during staging.": "源数据在暂存期间发生变化。",
  "The number of upstream catchments exceeds the interactive delineation limit.": "上游单元超过当前交互提取上限。",
  "Preparing local data": "准备本地数据",
  "Request": "需求",
  "New tasks must use merit extraction (the complete MERIT upstream basin).": "新任务的流域提取方式须为 merit（MERIT 完整上游）。",
  "Select a reach outlet (reach) or a selected point (point).": "请选择河段出口 reach 或选定点 point。",
  "COMID must be a valid integer MERIT reach identifier.": "COMID 须为有效的 MERIT 河段整数标识。",
  "Calibration settings require the calibration purpose.": "率定配置须对应率定用途。",
  "Reach outlets use MERIT extraction; specify a COMID or search for a reach by coordinates.": "河段出口使用 MERIT 提取，可用明确 COMID 或坐标检索河段。",
  "The GRDC station ID must be an explicit numeric string.": "GRDC 站号须为明确的数字字符串。",
  "GRDC coordinates and reference area are resolved from the registered catalogue.": "GRDC 坐标和参考面积由登记目录解析。",
  "The task name must contain 1 to 80 characters.": "任务名称须为 1 至 80 字。",
  "The calibration observation source must be grdc or custom.": "率定观测来源须为 grdc 或 custom。",
  "Provide both validation start and end dates, or leave both empty.": "验证起止日期须同时填写或同时留空。",
  "No task directory is configured in the current execution registry.": "当前执行登记未配置任务目录。",
  "The original task description must contain 1–16000 characters.": "原始任务说明需为 1–16000 个字符。",
  "The draft record has changed. Save revisions through draft.": "草稿记录已改变，请通过 draft 保存修订。",
  "The draft has changed. Read the latest revision.": "草稿已变更，请读取最新修订。",
  "The spatial evidence belongs to another request or to spatial settings that have changed.": "空间证据对应另一份需求或已经变更的空间设置。",
  "Record evidence that the user explicitly confirmed this configuration; include point-selection confirmation when spatial review is required (up to 1000 characters).": "须记录用户明确确认本次配置的依据；需要空间复核时须包含选点确认（最多 1000 字）。",
  "The spatial evidence digest has changed. Show the basin map and outlet again.": "空间证据摘要已变更，请重新展示流域图和出口。",
  "Provide separate evidence that the user confirmed this reach and outlet (up to 1000 characters).": "请单独提供用户确认本次河段及出口的依据（最多 1000 字）。",
  "This revision is already confirmed. Create a new revision if the configuration, spatial settings, or data change.": "此修订已确认；配置、空间或数据发生变化时请创建新修订。",
  "The current draft has not been confirmed.": "当前草稿尚未确认。",
  "The official configuration digest does not match.": "正式配置摘要不一致。",
  "The submission token does not match the plan digest.": "提交凭据与计划摘要不一致。",
  ". Available fields: ": "。可用字段：",
  "Missing spatial selections: ": "缺少空间选择：",
  "First resolve the missing configuration fields and display the current draft summary: ": "请先解决配置缺项并展示当前草稿摘要：",
  "Specify the draft ID when revising an existing draft.": "修订既有草稿时须同时指定草稿 ID。",
  "This task already has a draft. Specify the existing draft and revision number.": "此任务已有草稿，请指定现有草稿及修订号。",
  "The task directory of an existing draft cannot be rebound.": "既有草稿的任务目录不可重新绑定。",
  "Specify the current revision number when revising an existing draft.": "修订既有草稿时须指定当前修订号。",
  "Task registrations from another control directory cannot be used.": "不能使用其他控制目录的任务登记。",
  "Resume the prepared simulation; the existing execution entry point will verify input and artifact fingerprints.": "恢复已准备好的模拟；输入和产物指纹将由既有执行入口核对。",
  "The point basin has no complete simulation recovery record yet. A new attempt can be created; existing files are retained.": "点流域尚无完整的模拟恢复记录；可以新建尝试，原文件保留。",
  "The simulation receipt is incomplete; the original task cannot be resumed.": "模拟回执不完整，不能恢复原任务。",
  "Upstream stages are not complete. A new attempt can be created; existing files are retained.": "上游阶段尚未完成；可以新建尝试，原文件保留。",
  "Recovery inputs, code, or environment have changed. Create a new attempt": "恢复输入、代码或环境发生变化，请新建尝试",
  "The spatial registration is missing merit_root.": "空间登记缺少 merit_root。",
  "display_cache_root requires a valid data_cache_root.": "display_cache_root 依赖有效的 data_cache_root。",
  "Select a registered diagnostic tool and provide JSON arguments.": "请选择登记的诊断工具和 JSON 参数。",
  "The spatial evidence has changed. Review and confirm it again.": "空间证据已改变，请重新复核并确认。",
  "The local workflow or spatial registration has changed. Create and confirm a new revision.": "本地工作流或空间登记已变更，请创建新修订并确认。",
  "The data or observations used by the plan have changed. Create and confirm a new revision.": "计划使用的数据或观测已变更，请创建新修订并确认。",
  "Record evidence that the user authorized a new attempt (up to 1000 characters).": "请记录用户授权新建尝试的依据（最多 1000 字）。",
  "Spatial confirmation and total time-limit authorization used the same evidence. Display this draft and the spatial review map, then save a new revision after explicit user confirmation.": "空间确认与总时限授权共用了同一依据。请展示本次草稿和空间复核图，收到用户明确确认后保存新修订。",
  "The new attempt retains the original total wall-clock deadline; omit --budget.": "新尝试沿用原总墙钟截止时间；请省略 --budget。",
  "The results index exceeds the read limit.": "结果索引超出读取上限。",
  "The results index has an invalid format.": "结果索引格式无效。",
  "The result path is outside this task or contains a symbolic link.": "结果路径不属于当前任务，或包含符号链接。",
  "The result file is missing or exceeds the read limit.": "结果文件不存在或超出读取上限。",
  "The historical run archive switch receipt does not match this finished task.": "历史运行归档切换回执与本次已结束的任务不一致。",
  "The historical run archive directory is unavailable.": "历史运行的归档目录不可用。",
  "The run index ID does not match the run record.": "运行索引编号不一致。",
  "The results for this run have been cleared or are being cleared.": "本次运行的结果已清除或正在清除。",
  "This run has no accepted results report yet.": "本次运行尚无已验收的结果报告。",
  "The calibration report lacks a matching verification of the best-parameter rerun.": "率定报告缺少匹配的最优复跑核验。",
  "This stage lacks an accepted fingerprint for the results report.": "该阶段缺少结果报告的验收指纹。",
  "The results report differs from its accepted fingerprint.": "结果报告与验收时的指纹不一致。",
  "The additional plots directory does not match the accepted simulation.": "补绘目录与本次已验收的模拟不一致。",
  "The additional analysis report is not registered.": "补绘分析报告未登记。",
  "The dates, station or observation scores for the additional plots differ from this run.": "补绘日历、站点或观测评分与本次结果不一致。",
  "Precipitation data for the additional plots are not registered.": "补绘降水未登记。",
  "The fixed analysis is still incomplete.": "固定分析尚未完成。",
  "The analysis report does not match the current model run receipt.": "分析报告与当前模型回执不一致。",
  "The analysis file manifest does not list the report.": "分析文件清单未登记报告。",
  "The discharge evaluation uses a different outlet from this simulation.": "流量评价与本次模拟出口不一致。",
  "The analysis manifest does not list the daily observation pairs table.": "逐日观测配对表未登记在本次分析清单中。",
  "The daily observation pairs table must include all simulation dates, including days with missing observations.": "逐日观测配对表未覆盖完整模拟日历；缺测观测也须保留日期。",
  "The daily precipitation units or area basis are invalid.": "日降水的单位或面积口径无效。",
  "The analysis manifest does not list the daily precipitation table.": "日降水表未登记在本次分析清单中。",
  "Discharge must be in m³/s.": "流量单位不是已支持的 m3/s。",
  "These results require exactly one discharge outlet.": "本次结果需要唯一的流量出口。",
  "The analysis must register exactly one daily discharge table.": "本次分析未登记唯一逐日流量表。",
  "The discharge units or dates in the report differ from this run.": "报告的流量单位或时段与本次运行不一致。",
  "An additional plot has an invalid file path or name.": "补绘文件路径或文件名无效。",
  "The additional plot outputs differ from their registered fingerprints.": "补绘产物与登记指纹不一致。",
  "The best-parameter rerun differs from the independent verification record.": "率定最优复跑与独立核验记录不一致。",
  "The discharge evaluation does not yet have a complete results receipt.": "流量评价尚无完整的结果回执。",
  "The analysis manifest does not list all evaluation outputs.": "评价产物未完整登记在本次分析清单中。",
  "The analysis output points to a different run directory.": "分析产物指向另一个运行目录。",
  "The analysis receipt or registered results could not be read. Check the outputs for this run.": "本次分析回执或登记结果不可读取，请检查该运行的产物。",
  "Required columns are missing from the daily observation pairs table.": "逐日观测配对表缺少必要列。",
  "Required fields are missing from the daily precipitation table.": "日降水表缺少所需字段。",
  "Daily precipitation extends beyond the discharge dates.": "日降水超出流量日历。",
  "The discharge table and report refer to different stations.": "流量表与报告中的站点不一致。",
  "The calibration results path does not belong to this task.": "率定结果路径不属于当前任务。",
  "The calibration analysis output differs from the independent verification fingerprint.": "率定分析产物与独立核验指纹不一致。",
  "Dates in the daily observation pairs table are duplicated, unsorted or outside the simulation period.": "逐日观测配对表日期重复、未排序或超出模拟时段。",
  "Simulated values in the daily observation pairs table differ from the current discharge results.": "逐日观测配对表的模拟值与当前流量结果不一致。",
  "The daily observation pairs table contains invalid observed discharge.": "逐日观测配对表包含无效观测流量。",
  "Precipitation and discharge dates do not match.": "降水日期与流量日期不一致。",
  "Daily precipitation contains invalid values.": "日降水包含无效值。",
  "Discharge dates are duplicated or unsorted.": "流量表日期重复或未按日期排序。",
  "The daily discharge table exceeds the read limit. Open the original results.": "逐日流量表超出读取上限，请读取原始结果。",
  "The session ID must be the 32-character ID of an existing standalone backend session.": "会话编号须为已有独立后端会话的 32 位 ID。",
  "The standalone backend session was not found; this entry point does not read web records.": "找不到独立后端会话；此入口不读取网页记录。",
  "This tool does not belong to the current session.": "该工具不属于当前会话。",
  "Sessions bound to legacy tasks only support viewing historical messages.": "旧任务绑定会话仅支持查看历史消息。",
  "The session metadata is invalid or does not belong to the current project.": "会话元数据无效，或不属于当前项目。",
  "The task path bound to this session is invalid.": "会话绑定的任务路径无效。",
  "Another backend process has opened this session. Close the original connection first.": "该会话已由另一个后端进程打开，请先关闭原连接。",
  "The workflow profile_overrides must be a JSON object.": "工作流 profile_overrides 须为 JSON 对象。",
  "Enter a valid MERIT COMID.": "请输入有效的 MERIT COMID。",
  "The MERIT reach or topology source changed. Search for candidates again.": "MERIT 河段或拓扑来源已经改变，请重新检索空间候选。",
  "The native flow direction or drainage area source changed. Prepare the spatial evidence again.": "原生流向或汇水面积来源已经改变，请重新准备空间证据。",
  "The spatial data registration changed. Prepare the spatial evidence again.": "空间数据登记已经变化，请重新准备空间证据。",
  "Select a MERIT reach, or check the station coordinates and reference area before searching again.": "请选择 MERIT 河段，或核对站点位置、参考面积后重新检索。",
  "The spatial data registration changed. Restart the workbench and review the extraction.": "空间数据登记已经变化，请重新启动工作台并复核提取。",
  "Enter valid WGS84 longitude and latitude.": "坐标无效，请使用 WGS84 经度与纬度。",
  "The MERIT-Basins source partition changed. Prepare the spatial evidence again.": "MERIT-Basins 源分区已经改变，请重新准备空间证据。",
  "The reference area or its source changed. Prepare the spatial evidence again.": "参考面积或来源已经变化，请重新准备空间证据。",
  "New tasks support MERIT basin delineation only. Native D8 data verify the selected routing outlet.": "新任务只支持 MERIT 流域提取。原生 D8 用于核验所选汇流点。",
  "The specified COMID is not a candidate at the original location. Check the location.": "指定 COMID 不在原始位置的候选河段中，请复核位置。",
  "The spatial settings contain an unrecognised field.": "空间配置包含无法识别的字段。",
  "Select a basin delineation method and routing outlet.": "请明确流域提取方式和汇流位置。",
  "The candidate record was not prepared under the current MERIT policy. Search again.": "候选记录尚未按当前 MERIT 策略准备，请重新检索。",
  "The modelling registration changed. Search for candidates again.": "建模登记已经变化，请重新检索候选。",
  "The reference area or its source changed. Search for candidates again.": "参考面积或来源已经变化，请重新检索候选。",
  "The reach candidates have changed. Search again and select a reach.": "河段候选已经变化，请重新检索并选择。",
  "Explicitly select a reach from the recorded spatial candidates.": "请从已记录的空间候选列表明确选择一个河段。",
  "The candidate reach differs from the specified COMID. Update the spatial settings.": "候选河段与明确指定的 COMID 不一致，请修订空间设置。",
  "The spatial record ID is invalid.": "空间记录编号无效。",
  "The spatial record could not be read. Check its ID.": "无法读取指定空间记录，请核对编号。",
  "The spatial record identifier or version does not match.": "空间记录身份或版本不一致。",
  "The spatial record has changed. Delineate the basin again.": "空间记录的内容已改变，请重新提取。",
  "The spatial review map changed. Prepare the spatial evidence again.": "空间复核图已经改变，请重新准备空间证据。",
  "The model registration changed. Prepare the spatial evidence again.": "建模登记已经改变，请重新准备空间证据。",
  "The spatial data registration could not be read. Check the local configuration.": "无法读取空间数据登记，请核对本机配置。",
  "The MERIT-Basins source partition is unavailable. Prepare the spatial evidence again.": "MERIT-Basins 源分区不可用，请重新准备空间证据。",
  "The GRDC reference drainage area changed. Prepare the spatial evidence again.": "GRDC 参考汇水面积已经改变，请重新准备空间证据。",
  "The candidate coordinates do not match the station settings.": "候选坐标与站点设置不一致。",
  "Enter the station location, name, snap radius and minimum channel area. Leave the name blank to use the default.": "请明确站点位置、名称、吸附半径和最小成河面积。默认名称可用空字符串表示。",
  "Specify the reference drainage area or enter null if unavailable.": "请明确参考汇水面积，未提供时填 null。",
  "Station name, reference area and snap settings apply only to a selected point.": "站点名称、参考面积和吸附设置仅用于选定点。",
  "The MERIT candidate record changed. Prepare the spatial evidence again.": "MERIT 候选记录已经改变，请重新准备空间证据。",
  "Remove the custom reference area. The GRDC station catalogue supplies the registered area.": "GRDC 参考面积由站点目录登记，请去掉自定义参考面积。",
  "The native data sources changed during reach fallback. Prepare the spatial evidence again.": "原生数据来源在河段回退期间发生变化，请重新准备空间证据。",
  "The GRDC drainage area differs from the candidate record. Prepare the spatial evidence again.": "GRDC 汇水面积与候选记录不一致，请重新准备空间证据。",
  "The native flow direction or drainage area source changed during verification. Prepare the spatial evidence again.": "原生流向或汇水面积来源在检验期间发生变化，请重新准备空间证据。",
  "The spatial approval record is invalid. Prepare the spatial evidence again.": "空间放行记录无效，请重新准备空间证据。",
  "The spatial evidence must be checked again. Review the reference area or select another reach before rechecking.": "空间证据须重新核验，请核对参考面积或改选河段后重验。",
  "The custom station reference area registration must point to a readable local absolute path.": "自定义站参考面积登记须指向可读取的本地绝对路径。",
  "The custom station reference area registration must provide a stations list.": "自定义站参考面积登记须提供 stations 列表。",
  "The custom station has multiple matching entries in the reference area catalogue. Check the registration.": "自定义站点在参考面积目录中有多条匹配记录，请核对登记。",
  "The custom station reference area must be positive (km²) and cite an independent source.": "自定义站参考面积须为正数（km²），并注明独立来源。",
  "The entered reference area differs from the independent area registered for this station. Check it and search again.": "填写的参考面积与此站独立面积登记不一致，请核对后重新检索。",
  "The station drainage area difference exceeds the review threshold. Check the reference area or select another MERIT reach and delineate again.": "站点汇水面积偏差超出复核阈值，请核对参考面积或改选 MERIT 河段后重新提取。",
  "The selected MERIT reach has no acceptable native outlet within the original station radius": "所选 MERIT 河段在原始站点半径内没有可接受的原生汇流点",
  "No native channel cell within the snap radius meets the minimum channel area": "吸附半径内没有达到最小成河面积的原生河道像元",
  "No native channel cell within the snap radius meets the area criterion": "吸附半径内没有符合面积条件的原生河道像元",
  "Several native channels are at similar distances, so the outlet is ambiguous": "附近有多条距离相近的原生河道，无法唯一确定汇流点",
  "The snap search area contains invalid or missing data": "吸附搜索范围内存在无效或缺失数据",
  "Native data around the candidate channel are incomplete": "候选河道周围的原生数据不完整",
  "The candidate channel contains a D8 flow cycle": "候选河道存在 D8 流向环路",
  "The upstream area of the candidate channel decreases downstream": "候选河道的上游面积沿下游异常减小",
  "Native channel snapping failed. Check the selected point and data": "原生河道吸附未通过，需复核选点与数据",
  ". Another channel enters the shared downstream endpoint of the selected reach; that cell was excluded": "。所选河段共同下游端点另有河道汇入，已排除该像元",
  ". The native neighbourhood of the shared downstream endpoint is incomplete; that cell was excluded": "。所选河段共同下游端点的原生邻域不完整，已排除该像元",
  ". Delineation stopped.": "。已停止提取。",
  "The delineation method or routing outlet is invalid.": "流域提取方式或汇流位置无效。",
  "Enter station coordinates for a selected point. Omit station parameters for a reach outlet.": "选定点模式需要站点坐标；河段出口模式不接受站点参数。",
  "Some custom station parameters are missing.": "自定义站点参数不完整。",
  "Enter a station name on one line, up to 80 characters.": "站点名称须为不超过 80 字的单行文本。",
  "Delineation stopped because the MERIT modelling basin does not match the selected reach.": "MERIT 建模流域与所选河段不一致，已停止提取。",
  "The MERIT modelling basin ID is invalid. Delineate it again.": "MERIT 建模流域标识无效，请重新提取。",
  ". Candidates: ": "。候选：",
  "Delineation stopped because the selected reach lacks its full source geometry or COMID.": "所选河段的原始几何或 COMID 不完整，已停止提取。",
  "The selected reach must be a single valid line to verify its native channel.": "所选河段不是有效的单一线段，无法核验原生河道归属。",
  "Preparing the native station window": "准备站点原生窗口",
  "Snapping to the MERIT Hydro channel": "吸附 MERIT Hydro 河道",
  "The final native-grid outlet is outside the station snap radius. Check the candidate reach or radius.": "最终原生汇流点超过原始站点的吸附半径，请复核候选河段或半径。",
  "Delineation stopped because the final native outlet lies outside the selected MERIT modelling basin. Review the candidate reaches.": "最终原生汇流点不在所选 MERIT 建模流域内，已停止划域。请复核候选河段。",
  "Verifying the drainage area of the selected outlet": "核验选定汇流点的汇水范围",
  "The final outlet exceeds the snap radius. Select another point.": "最终汇流点超过所设吸附半径，请重新选点。",
  "Enter a finite reference upstream area greater than zero in km², or leave it blank.": "参考上游面积须为大于 0 的有限数值，单位 km²；不填写时请省略。",
  "Enter a finite reference upstream area greater than zero in km².": "参考上游面积须为大于 0 的有限数值，单位 km²。",
  "The MERIT modelling basin lacks a complete geometry identifier for the selected reach.": "MERIT 建模流域缺少所选河段的完整几何标识。",
  "The geometry of the MERIT modelling basin or selected reach is invalid.": "MERIT 建模流域或所选河段几何无效。",
  "The MERIT modelling basin belongs to a different station extraction.": "MERIT 建模流域不属于本次站点提取。",
  "The MERIT modelling basin outputs have changed. Delineate the basin again.": "MERIT 建模流域产物已经改变，请重新提取。",
  "The MERIT modelling basin does not match the selected reach. Delineate it again.": "MERIT 建模流域与所选河段不一致，请重新提取。",
  "Both ends of the selected reach lie in the same native cell. A unique D8 channel cannot be verified.": "所选河段的两端落在同一原生像元，无法唯一核验 D8 河道链。",
  "Delineation stopped because the reach endpoints do not identify a single continuous native D8 channel.": "所选河段两端不能确定唯一、连续的原生 D8 河道链，已停止提取。",
  "The snapped outlet must be at a native cell centre to verify the selected reach.": "已吸附出口不是原生像元中心，无法核验所选河段。",
  "Locating the custom station": "定位自定义站点",
  "The vector snap point on the reach is outside the station snap radius. Check the candidate reach or radius.": "所选河段的矢量吸附点超过原始站点的吸附半径，请复核候选河段或半径。",
  "To view MERIT catchment boundaries only, select \"Reach outlet\" before delineation.": "若只需查看 MERIT 单元边界，可选择“河段出口”后提取。",
  "Verifying the MERIT reach outlet": "核验 MERIT 河段出口",
  "Delineation stopped because the D8 basin changed the verified reach outlet.": "D8 划域改变了已核验的河段出口，已停止提取。",
  "The station identifier is invalid.": "站点标识无效。",
  "This station extraction belongs to another workbench.": "站点提取记录不属于当前工作台。",
  "The station extraction outputs have changed. Delineate the basin again.": "站点提取产物已经改变，请重新提取。",
  "Extract the station again using the official MERIT Hydro upstream drainage area (upa).": "请使用 MERIT Hydro 官方上游汇水面积（upa）重新提取站点。",
  "The station outlet does not match the accepted extraction result.": "站点汇流点与已接受的提取结果不一致。",
  "Invalid custom station parameters: ": "自定义站点参数无效：",
  "The upstream catchment records do not match the selected reach. Delineate the basin again.": "MERIT 建模流域上游单元记录与所选河段不一致，请重新提取。",
  "The final native-grid outlet lies outside the selected MERIT modelling basin. Review the candidate reaches.": "最终原生汇流点不在所选 MERIT 建模流域内，请复核候选河段。",
  "The native cells around the downstream endpoint are incomplete. Another channel may join the reach there.": "所选河段下游端点的原生邻域不完整，无法排除其他河道汇入。",
  "Delineation stopped because another channel joins the downstream endpoint. This endpoint cannot serve as an independent station outlet.": "所选河段下游端点同时接收另一条河道来流，不能作为该河段的独立站点出口；已停止提取。",
  "Delineation stopped because the D8 chain of the selected reach could not be verified within this native window: ": "所选河段无法在本次原生窗口中完成 D8 链核验，已停止提取：",
  "The selected reach outlet failed native D8 verification: ": "所选河段出口未通过原生 D8 核验：",
  "The GRDC reference drainage area changed. Search for spatial candidates again.": "GRDC 参考汇水面积已经改变，请重新检索空间候选。",
  "The selected reach does not match the coordinates. Select a new point.": "所选河段与坐标不一致，请重新选点。",
  "The selected reach or modelling boundary changed. Search for spatial candidates again.": "所选河段或建模边界已改变，请重新检索空间候选。",
  "To retain the selected point as the routing outlet, provide enough resources for the complete basin. ": "保留选定点作为汇流位置，需要为完整流域配置足够的资源。",
  "pixel": "像元",
  "memory": "内存",
  " and ": "和",
  "The task or numerical Run ID must be a 32-character identifier registered by the server.": "任务或数值 Run ID 必须是服务端登记的 32 位标识。",
  "The task archive root must be registered as an absolute path.": "任务归档根目录须登记为绝对路径。",
  "The task archive directory or registration file points to another location.": "任务归档目录或登记文件指向了其他位置。",
  "The numerical execution directory points to another task.": "数值执行目录指向了其他任务。",
  "The task directory does not match the registered identity.": "任务目录与登记标识不一致。",
  "The registered task directory was not found.": "找不到已登记的任务目录。",
  "Query telemetry for earlier turns in the current session. The default is an overview; provide turn_id or request_id to expand tool, Skill and script execution details. Missing data means unknown.": "查询当前会话先前轮次的计量。默认返回概览，传 turn_id 或 request_id 的值可展开工具、Skill 和脚本执行明细。缺失表示未知。",
  "The session ID is invalid.": "会话编号无效。",
  "The session telemetry directory must be directly under its registered location.": "会话计量目录须直接位于登记位置。",
  "The telemetry query arguments are invalid.": "计量查询参数无效。",
  "The task telemetry directory cannot redirect to another location.": "任务计量目录不能重定向到其他位置。",
  "No single VICGlobal region covers the complete modelling extent. Check the basin boundary.": "没有单一 VICGlobal 区域覆盖完整建模范围，请复核流域边界。",
  "Map each VICGlobal partition hint to a region name.": "VICGlobal 分区提示须将分区映射到区域名。",
  "The workflow input_preparation must be a JSON object.": "工作流 input_preparation 须为 JSON 对象。",
  "The workflow input_preparation.sources must be a JSON object.": "工作流 input_preparation.sources 须为 JSON 对象。",
  "The workflow input_preparation.sources.vicglobal must be a JSON object.": "工作流 input_preparation.sources.vicglobal 须为 JSON 对象。",
  "Register the regional VICGlobal source directories in vicglobal_sources.": "VICGlobal 区域原始目录须统一登记在 vicglobal_sources。",
  "Register the regional VICGlobal source directories.": "尚未登记 VICGlobal 区域原始目录。",
  "The modelling extent is missing. Check the spatial evidence for the basin.": "缺少实际建模范围，请先核对流域空间证据。",
  "The basin crosses 180°, exceeds the longitude range or has a gap. Check the boundary. Parameter preparation requires a continuous longitude grid.": "流域经度范围跨 180°、超出常规经度或不连续，当前参数构建需要单一连续经度网格，请复核建模边界。",
  "The latitude range for this basin is invalid.": "流域纬度范围无效。",
  "An interior basin reference point or confirmed outlet is required to check the local active-cell mask.": "缺少流域内部参考点或已确认出口，无法核验局部活动掩膜。",
  "Register the region name and an absolute directory for each VICGlobal source.": "VICGlobal 源需登记区域名称及绝对目录。",
  "Check the reference point or confirmed outlet against the modelling extent.": "流域内部参考点或已确认出口与建模范围不一致，请复核。",
  "). Please review.": "），请复核。",
  ") failed the local active-cell mask check. Please review.": "）未通过局部活动掩膜核验，请复核。",
  "Multiple VICGlobal regions support this basin (": "多个 VICGlobal 区域同时支持该流域（",
  "Regions covering the basin extent (": "已覆盖流域范围的区域（",
  "The simulation configuration is invalid.": "模拟配置无效。",
  "The basin information in the simulation configuration is invalid.": "模拟配置的流域信息无效。",
  "The task name is invalid.": "任务名称无效。",
  "Enter a task name of no more than 80 characters.": "请填写不超过 80 字的任务名称。",
  "The model template or preprocessing configuration changed. Regenerate and review the plan.": "模型模板或预处理配置已变更，请重新生成并复核计划。",
  "The model template or preprocessing configuration registered in the plan is unreadable.": "计划登记的模型模板或预处理配置不可读取。",
  "The meteorological source registration is incomplete": "气象来源登记不完整",
  "Use the registered absolute path for the meteorological data root.": "气象来源根目录须使用登记的绝对路径",
  "Execution environment": "执行环境",
  "The fixed modelling entry point is not enabled": "固定建模入口尚未启用",
  "Register the official MERIT Hydro upstream drainage area (upa) raster.": "请登记 MERIT Hydro 官方上游汇水面积（upa）栅格。",
  "Regional parameters": "区域参数",
  "Model grid": "模型网格",
  "Valid 0.1° cells will be confirmed during routing preparation": "0.1° 有效网格由汇流构建确认",
  "Cannot run yet: ": "暂不能运行：",
  "The file has no time coordinate.": "文件没有时间坐标",
  "The time coordinate is too large for the quick check.": "时间坐标超过轻量检查范围",
  "The source variable or time coordinate is missing.": "原始变量或时间坐标缺失",
  "The source variable units do not match the MSWEP/MSWX product.": "原始变量单位与 MSWEP/MSWX 产品不符",
  "Daily records must use the Gregorian calendar.": "日记录须使用公历",
  "Daily source records must be timestamped at 00:00 UTC.": "原始逐日时间须标记当日 00:00 UTC",
  "Annual files must cover a complete calendar year in order.": "年文件须按顺序覆盖完整日历年",
  "Files were found; time coordinates will be confirmed during input preparation: ": "文件已找到，时间坐标待正式准备确认：",
  "Calibration environment": "率定环境",
  "Register an executable standalone Conda calibration interpreter in calibration_python": "请登记可执行的独立 Conda 率定解释器 calibration_python",
  "The standalone serial calibration environment is registered": "独立串行率定环境已登记",
  "Meteorological period": "气象时段",
  "Each day on the time axis must have matching time bounds.": "日时间边界须与时间轴逐日对应",
  "Daily time bounds must run from one UTC midnight to the next.": "日时间边界须从当日 UTC 午夜到次日午夜",
  "The source day boundary differs from midnight UTC.": "原始文件日界与 UTC 午夜冲突",
  "Snow bands and weather inputs require at least two rows and two columns. Choose an outlet farther downstream. You can still export the basin boundary.": "准备雪带和气象驱动至少需要两行、两列网格。请选择更下游的出口。当前流域仍可导出边界。",
  "The source daily statistic does not match the intended product variable.": "原始变量日统计方式与产品角色不符",
  "MSWX wind speed must be referenced to a height of 10 m.": "MSWX 风速须为 10 m 高度",
  "Invalid meteorological source registration: ": "气象来源登记无效：",
  "Explicitly select one meteorological source: ERA5-Land or MSWEP/MSWX": "请明确选择一种气象来源：ERA5-Land 或 MSWEP/MSWX",
  "The meteorological registration format requires confirmation": "气象登记格式待确认",
  "The source time zone is inconsistent with UTC day boundaries.": "原始文件时区与 UTC 日界冲突",
  "Meteorological file patterns must resolve within the registered directory.": "气象文件格式必须位于登记目录内",
  "Register a separate MSWEP/MSWX source file for each variable and day.": "MSWEP/MSWX 须为每个变量、每一天登记独立原始文件",
  "The meteorological source does not match the product identifier": "气象来源与产品标识不符",
  "Meteorological versions": "气象版本",
  "Complete the meteorological data version registration first": "请先补齐气象数据版本登记",
  "Register explicit version snapshots: ": "请登记明确的版本快照：",
  "use_registered_data_cache must be a boolean.": "use_registered_data_cache 须为布尔值。",
  "vicglobal_profile must be a path and cannot be combined with inline vicglobal_sources.": "vicglobal_profile 须为路径，并与内联 vicglobal_sources 二选一。",
  "The execution registration must use the fields in workbench-execution.example.json.": "执行登记须使用 workbench-execution.example.json 的字段。",
  "The workbench output_root must be a nonempty path.": "工作台 output_root 须为非空路径。",
  "The command returned no structured result.": "命令未返回结构化结果。",
  "Specify the UTC start, duration in whole positive seconds and authorisation for the total time limit.": "总时限登记须提供 UTC 起点、正整数秒数和授权依据。",
  "The start of the total time limit must be a UTC time in the past.": "总时限起点须为已发生的 UTC 时间。",
  "The total wall-clock limit must be a finite positive number.": "总墙钟时限必须是有限的正数。",
  "Total wall-clock limit for the confirmed simulation configuration": "已确认模拟配置的总墙钟时限",
  "Enter the simulation start and end dates.": "请在模拟配置中填写起止日期。",
  "The simulation requires at least two days. The end date must follow the start date.": "模拟至少包含两天，结束日期须晚于开始日期。",
  "Engineering trial runs are limited to three years.": "工程试运行时段不得超过三年。",
  "Select a trial run or calibration. The separate simulation and observation evaluation option has been removed.": "模拟与观测评价入口已移除。请选择试运行或率定。",
  "Select a trial run or calibration.": "请选择试运行或率定。",
  "New tasks only use the complete upstream basin of MERIT units. Extract the basin again before creating the task.": "新任务仅使用 MERIT 单元的完整上游，请重新提取后创建任务。",
  "Delineate the selected basin first.": "请先提取选定流域。",
  "The simulation settings do not match the current basin. Configure the simulation again.": "模拟配置与当前流域不一致，请重新配置模拟。",
  "Remove the separate observation evaluation settings from the trial run or calibration.": "试运行和率定配置不接受独立观测评价配置。",
  "The task configuration saved in this run record is invalid.": "运行记录中的任务配置无效。",
  "Unknown tool or arguments. Commands, paths and configuration overrides cannot be submitted here.": "未知工具或额外参数；不能提交命令、路径或配置覆盖。",
  "The task has not finished yet.": "任务尚未结束。",
  "The current state does not require recovery.": "当前状态无需恢复。",
  "Hydrological accuracy": "水文精度",
  "Warm-up adequacy": "预热充分性",
  "Archived Run dispatch is not bound to the registered control directory and archive root.": "归档 Run 的派发未绑定登记控制目录和归档根目录。",
  "The UTC start time or duration in seconds for the total time limit is invalid.": "总时限的 UTC 起点或秒数无效。",
  "Results cannot be accessed or cleared because the path differs from the original plan or the preparation settings have changed.": "运行结果路径与原计划绑定不一致，或原准备配置已改变；拒绝清除或访问。",
  "Enter valid simulation start and end dates.": "模拟起止日期无效。",
  "The configured outlet differs from the station outlet. Save the settings again.": "模拟配置与站点汇流位置不一致，请重新保存配置。",
  "The selected station belongs to a different reach record.": "河段记录不能使用另一条记录的站点。",
  "The current execution entry point has no task archive registration.": "当前运行入口尚未登记任务归档。",
  "The numerical Run archive index does not match the current registration.": "数值 Run 的归档索引与当前登记不一致。",
  "The numerical Run archive index has an invalid format.": "数值 Run 的归档索引格式不正确。",
  "The numerical Run archive control record is missing or points to another location.": "数值 Run 的归档控制记录缺失或指向其他位置。",
  "The numerical Run archive control record does not match the index.": "数值 Run 的归档控制记录与索引不一致。",
  "This basin task could not be found.": "找不到该流域任务。",
  "Tool arguments must be an object.": "工具参数必须是对象。",
  "Register the local model data in config/tasks/workbench-workflow.local.json first.": "请先登记 config/tasks/workbench-workflow.local.json 中的本地建模数据。",
  "The local modelling workflow is disabled.": "本地固定建模入口尚未启用。",
  "Register the workbench output_root or config/tasks/storage.local.json.": "请登记工作台的 output_root 或 config/tasks/storage.local.json。",
  "The MERIT-Basins source partition changed during planning. Prepare the spatial evidence again.": "MERIT-Basins 源分区在准备计划时已变更，请重新准备空间证据。",
  "Write run outputs to a separate directory on the registered data drive.": "运行产物须写入登记的数据盘独立目录。",
  "Use 1–128 letters, digits or ._:- characters for the submission key.": "提交键须为 1–128 个字母、数字或 ._:- 字符。",
  "This submission has reached its wall-clock time limit.": "本次提交的总墙钟预算已耗尽。",
  "Start the execution service in its host terminal before launching a run.": "独立执行宿主尚未运行，请从宿主终端启动执行服务。",
  "The local data registration has changed. Generate a new plan.": "本地数据登记已变更，请重新生成计划。",
  "The preparation settings have changed. Generate a new plan.": "准备配置已变更，请重新生成计划。",
  "The VICGlobal source-selection evidence is missing. Generate a new plan.": "VICGlobal 选源证据缺失，请重新生成计划。",
  "The VICGlobal source-selection evidence has changed. Generate a new plan.": "VICGlobal 选源证据已变更，请重新生成计划。",
  "Provide the actual assistant delivery summary, up to 2048 characters.": "请提供不超过 2048 字的实际助手交付摘要。",
  "The user stopped the simulation. Outputs and logs were retained.": "用户已终止模拟，运行产物和日志已保留。",
  "The archived Run does not match the numerical execution index.": "归档 Run 与数值执行索引不一致。",
  "The local data registration changed before launch. Generate a new plan.": "本地数据登记在启动前变更，请重新生成计划。",
  "Input preparation did not finish.": "输入准备未完成",
  "The task does not match the basin or period submitted for this turn.": "任务与本轮提交的流域或时段不一致。",
  "Register the project Conda interpreter for calibration_python first.": "请先登记本项目的 calibration_python Conda 解释器。",
  "Calibration requires a dedicated executable Conda interpreter in the project .venv/ directory.": "率定须使用本项目 .venv/ 下独立且可执行的 Conda 解释器。",
  "The local data registration changed during planning. Generate a new plan.": "本地数据登记在准备计划时已变更，请重新生成计划。",
  "The submitted plan digest differs from the saved plan.": "提交的计划摘要与已保存计划不一致。",
  "This task cannot be stopped in its current state. Check the run status.": "当前任务不能终止；请查看任务状态。",
  "Legacy tasks do not support safe termination here. Stop the task from its original execution terminal.": "旧版本任务不支持安全终止，请使用原执行终端停止。",
  "A new attempt cannot be created in the current task state.": "当前任务不能新建尝试。",
  "The task execution process has exited; the original attempt is retained.": "任务执行进程已退出，保留原尝试。",
  "Only finished attempts and their actual assistant deliveries can be registered.": "仅可登记已结束的尝试及其实际助手交付。",
  "A different execution attempt is now active; this delivery cannot be registered.": "已切换到另一运行尝试，无法登记本次交付。",
  "The custom station simulation did not finish.": "自定义站点模拟未完成",
  "The task configuration cannot be executed: ": "任务配置不可执行：",
  "The model task did not complete: ": "模型任务未完成：",
  "A new attempt must keep the original wall-clock deadline.": "新尝试必须沿用原总墙钟截止时间。",
  "This plan was already submitted. Look it up with the original submission key or run ID.": "该计划已有提交记录，请用原提交键或 Run ID 查询。",
  "An execution host is already using this control directory.": "同一控制目录已有独立执行宿主。",
  "A delivery has already been recorded for this attempt.": "本次尝试已有交付记录。",
  "Results cannot be cleared because the run index ID does not match.": "运行索引编号不一致，拒绝清除。",
  "Wait for the model run to finish before clearing its results.": "模型任务仍在运行，不能清除结果。",
  "This historical task has been migrated. Result removal must use the archive maintenance workflow.": "该历史任务已迁移，须通过归档维护流程处理结果清除。",
  "This submission key is linked to a different plan or budget.": "提交键已绑定不同计划或预算。",
  "This basin task still has active execution processes: ": "该流域任务仍有活动执行进程：",
  "The original run has reached its wall-clock time limit.": "原任务的总墙钟预算已耗尽。",
  "The historical D8 task is archived. Extract again using MERIT before another execution.": "历史 D8 任务已归档；如需再次执行，请按 MERIT 重新提取。",
  "The historical task is archived. Create a new attempt if another execution is needed.": "历史任务已归档；如需再次执行，可新建尝试。",
  "Some results could not be cleared. Check file permissions and try again. The original run receipt was retained.": "结果清除未完成，请检查文件权限后重试；原运行回执已保留。",
  "This simulation has reached its wall-clock time limit.": "本次模拟的总墙钟时限已耗尽。",
  "The numerical computation exceeded its time limit.": "数值命令超过执行时限。",
  "The historical retry chain contains a cycle.": "历史重试链包含循环。",
  "The historical evaluation task has no recoverable point-basin computation state; existing files are retained.": "历史评价任务没有可恢复的点流域计算状态，原文件保留。",
  "The cancellation record does not match this execution attempt.": "取消收尾记录与本次执行尝试不符。",
  "Numerical processes are still running. Their execution records are available for review.": "仍有活动的数值执行进程，底层记录留待核查。",
  "The historical D8 task has no recoverable computation state. Extract again using MERIT.": "历史 D8 任务没有可恢复的计算状态，请按 MERIT 重新提取。",
  "The historical evaluation task has no recoverable computation state; existing files are retained.": "历史评价任务没有可恢复的计算状态，原文件保留。",
  "Input preparation is incomplete, so in-place recovery is unavailable. A new attempt can be created; existing files are retained.": "输入准备尚未完成，不能原位续跑；可以新建尝试，原文件保留。",
  "Resume using the saved task; the execution entry point will verify input and artifact fingerprints.": "使用已保存的任务恢复；执行入口会核对输入及产物指纹。",
  "The calibration configuration is invalid.": "率定配置无效。",
  "The basin information in the calibration configuration is invalid.": "率定配置的流域信息无效。",
  "The calibration settings do not match the extraction record or outlet.": "率定配置与提取记录或汇流位置不一致。",
  "Select calibration as the run purpose first.": "请先选择率定用途。",
  "No browsable discharge-file directory has been registered.": "未登记可浏览的流量文件目录。",
  "Select an absolute path within the data directory.": "请选择数据目录下的绝对路径。",
  "This path is outside the browsable data directories.": "该路径不在可浏览的数据目录中。",
  "The selected path is not a readable directory.": "所选路径不是可读取的目录。",
  "Cannot read this directory. Check its path and permissions.": "无法读取该目录，请检查路径和权限。",
  "The planned observation or evaluation data differ from the confirmed configuration. Save it again and generate a new plan.": "计划中的观测或评价数据与当前确认配置不一致，请重新保存并生成计划。",
  "The analysis directory does not match its record.": "分析目录不符合记录。",
  "The analysis file ID is invalid.": "分析文件编号无效。",
  "This analysis has not been delivered in the current conversation.": "本对话尚未交付该分析。",
  "The delivered file is missing or has changed. Read the analysis record again.": "交付文件不存在或已变更，请重新读取分析记录。",
  "The extraction record ID is invalid.": "提取记录编号无效。",
  "Select a completed extraction record first.": "请先选择一条已完成的提取记录。",
  "The settings have changed. Reload this extraction record.": "配置已变更，请重新载入这条提取记录。",
  "This task belongs to a different extraction record.": "任务不属于这条提取记录。",
  "The analysis file does not belong to this delivery.": "分析文件不属于该次交付。",
  "The scientific file does not belong to this delivery.": "科学文件不属于该次交付。",
  "The scientific file has changed since delivery.": "科学文件自交付后已变更。",
  "Harness profile selection is disabled for this service.": "当前服务未启用 harness 配置选择。",
  "Historical D8 configurations can be viewed and exported. Create a new configuration by delineating again with MERIT.": "历史 D8 配置可查看及导出。新配置请按 MERIT 重新提取。",
  "Wait for the model task to finish before changing the settings.": "这条记录正在处理模型任务，请稍后修改配置。",
  "The settings were updated in another window. Reopen the configuration.": "配置已在其他窗口更新，请重新打开配置。",
  "Wait for the current response to finish before changing the settings.": "请等待当前回复结束后修改配置。",
  "The simulation configuration does not match the extraction record.": "模拟配置与提取记录不一致。",
  "Task registration requires the current extraction record's saved configuration.": "任务登记需要当前提取记录的已保存配置。",
  "Wait for the model task to finish before deleting this record.": "这条记录正在处理模型任务，请稍后删除。",
  "Wait for task preparation or submission to finish before clearing results.": "正在准备或提交模型任务，暂时不能清除结果。",
  "This run belongs to a different extraction record.": "该 Run 不属于这条提取记录。",
  "Specify the run ID, model stage and optional configuration file ID.": "请指定 Run 编号、模型阶段及可选的配置文件编号。",
  "Specify the run ID and a supported VIC parameter name.": "请指定运行编号和支持的 VIC 参数名。",
  "Wait for the model run to finish before deleting this record.": "这条记录仍有模型任务运行中，暂时不能删除。",
  "The run results have changed. Reopen the deletion dialog.": "运行结果已变更，请重新打开删除窗口。",
  "No results can be cleared, or other extraction records still use these results.": "没有可清除的结果，或结果仍被其他提取记录使用。",
  "Querying this VIC parameter is unsupported.": "不支持查询该 VIC 参数。",
  "The parameters or domain are missing an active-cell mask.": "参数或 domain 缺少活动格掩膜。",
  "The parameter and domain spatial dimensions do not match.": "参数与 domain 的空间维度不一致。",
  "run_cell and the domain have different or empty active-cell sets.": "run_cell 与 domain 的活动格不一致或为空。",
  "The parameters or domain are missing spatial coordinates.": "参数或 domain 缺少空间坐标。",
  "The parameter and domain spatial coordinates do not match.": "参数与 domain 的空间坐标不一致。",
  "The configuration file has no fingerprint recorded at acceptance.": "配置文件缺少验收时的指纹。",
  "The configuration file does not match its acceptance fingerprint.": "配置文件与验收时的指纹不一致。",
  "Unknown model configuration stage.": "未知模型配置阶段。",
  "This file is not among the readable configurations registered for this Run.": "文件不属于本次运行已登记的可读配置。",
  "The current stage has no verifiable configuration receipt.": "当前阶段缺少可核验的配置回执。",
  "The configuration receipt does not match the run directory registered for this stage.": "配置回执与本阶段登记的运行目录不一致。",
  "The run configuration receipt changed while it was being read.": "读取期间运行配置回执已更新。",
  "Calibration period": "率定期",
  "Validation period": "验证期",
  "Evaluation period": "评价期",
  "No valid observation-paired days": "没有有效观测配对日",
  "Insufficient valid days or constant observed discharge": "有效日不足或观测流量无变化",
  "Insufficient discharge mean or variation; KGE is undefined": "流量均值或变异不足，KGE 无法定义",
  "Total observed discharge is zero": "观测总流量为零",
  "Mean observed discharge is zero": "观测平均流量为零",
  "The metric calculation did not produce a finite value": "指标计算未得到有限值",
  "Valid observation coverage is below the configured requirement": "有效观测覆盖率未达到配置要求",
  "Volume error (m3)": "水量误差（m³）",
  "The best parameters for this calibration run require a separate check.": "率定 Run 的最佳参数需单独核验。",
  "The parameter stage for this run is incomplete.": "该 Run 的参数阶段尚未完成。",
  "The parameter stage record changed while it was being read.": "读取期间参数阶段记录已更新。",
  "The result file ID is invalid.": "结果文件编号无效。",
  "This file is not listed in the analysis results for this run.": "该文件未登记在本次分析结果中。",
  "Simulation period": "模拟时段",
  "Daily records": "日记录",
  "Purpose": "用途",
  "Minimum daily discharge": "最小日流量",
  "Mean discharge": "平均流量",
  "Maximum daily discharge": "最大日流量",
  "Set the start and end dates first": "请先设置起止日期",
  "The parameter stage is missing its registered parameters, domain or output fingerprint.": "参数阶段缺少已登记的参数、domain 或产物指纹。",
  "The parameter or domain fingerprint differs from the accepted fingerprint.": "参数或 domain 与验收时的指纹不一致。",
  "All metrics use the same valid paired days within each period.": "各指标使用同一分期的有效配对日。",
  "Positive PBIAS means overestimation; negative PBIAS means underestimation; All metrics use the same valid paired days within each period.": "PBIAS 正值表示高估，负值表示低估；各指标使用同一分期的有效配对日。",
  "The observation day boundary has not been verified. Dates are paired as recorded; daily mean discharge has not been shifted.": "观测日界尚未核实；当前按原始日期配对，未平移日均流量。",
  "Trial simulation": "试运行",
  "Calibration": "率定",
  "Validation": "验证",
  "Verification scope": "核验范围",
  "Best-parameter rerun and metric recomputation passed; convergence and accuracy thresholds were not evaluated": "最优复跑与指标重算通过；收敛及精度达标未评价",
  "Peak date": "峰值日期",
  "Basin-mean daily precipitation": "流域平均日降水",
  "Local data": "本地数据",
  "Local modeling data have not been registered": "本地建模数据尚未登记",
  "Positive PBIAS means overestimation; negative PBIAS means underestimation; ": "PBIAS 正值表示高估，负值表示低估；",
  "Insufficient valid pairs or undefined metric": "有效配对不足或指标未定义",
  "This metric was not configured for this analysis": "本次未配置该指标",
  "Evaluation": "评价",
  "Valid days": "有效日数",
  "Discharge observations": "流量观测",
  "Unavailable": "不可计算",
  " PBIAS (positive means overestimation)": " PBIAS（正值高估）",
  "The shared chat directory cannot be a symbolic link.": "共用 chat 目录不能是符号链接。",
  "This simulation belongs to a different extraction record.": "模拟任务不属于这条提取记录。",
  "Select a MERIT reach and delineate the basin again to replace this outlet review.": "旧汇流点复核已停用，请改选 MERIT 河段后重新提取。",
  "This basin extraction record is unavailable.": "流域提取记录不可用。",
  "Select a supported interface language.": "界面语言无效。",
  "The data query failed. Check the service log.": "数据查询失败，请检查服务日志。",
  "The URL and request refer to different extraction records.": "URL 与请求中的提取记录不一致。",
  "The outlet on this reach could not be verified. Check the reference data or select another MERIT reach.": "所选河段无法完成出口核验，请核对资料或改选 MERIT 河段后重验。",
  "The model configuration is invalid. Check the local configuration.": "模型配置无效，请检查本地配置。",
  "Failed to read the model list. Check the service log.": "模型列表读取失败，请检查服务日志。",
  "Invalid analysis-file link.": "无效的分析文件链接。",
  "The map bounds are invalid.": "地图范围无效。",
  "The map zoom level is invalid.": "缩放级别无效。",
  "Preparing map data": "正在准备地图数据",
  "The requested task could not be found.": "任务不存在。",
  "The spatial review map is unavailable.": "空间复核图不可用。",
  "The spatial review map changed. Delineate the basin again.": "空间复核图已经改变，请重新提取。",
  "Basin delineation is still in progress.": "提取尚未完成。",
  "The selected reach and downstream MERIT reach do not meet in the same native cell.": "所选河段与下游 MERIT 河段未在同一原生像元汇合。",
  "The selected reach lacks native upstream area data within the valid snap range and cannot be verified.": "所选河段在有效吸附范围内缺少原生上游面积，无法核验。",
  "The native upstream area of the selected reach decreases abnormally along the D8 flow direction and cannot be verified.": "所选河段的原生上游面积沿 D8 流向异常减小，无法核验。",
  "Native D8 inflow reaches the selected endpoint, but MERIT tributary attribution evidence is missing.": "所选河段末端有原生 D8 来流，缺少 MERIT 支流归属证据。",
  "Experiment answers and acceptance archives must be read through the designated batch-review entrypoint.": "试验答卷和验收归档须从指定批次复核入口读取。",
  "The diagnostic archive directory points to another location.": "诊断归档目录指向其他位置。",
  "Choose one: new Python code, a project diagnostic/plotting script, or a script ID from an earlier analysis.": "请选择一项：新 Python 代码、项目诊断/绘图脚本，或此前分析的脚本编号。",
  "The Python script must contain 1-131072 bytes.": "Python 脚本需要 1–131072 字节。",
  "Assign short filenames to 1-32 registered inputs.": "请为 1–32 份已登记输入指定简短文件名。",
  "Declare at most 12 distinct output filenames for tables, plots or arrays.": "最多声明 12 个互异的表、图或数组输出文件名。",
  "The script command-line arguments are invalid.": "脚本命令行参数无效。",
  "Diagnostic scripts require working bwrap, prlimit and a registered scientific Conda environment.": "诊断脚本需要可用的 bwrap、prlimit 及登记的科学 Conda 环境。",
  "Each Run in the comparison must provide at least one script input.": "每个参与比较的 Run 都需要提供至少一个脚本输入。",
  "Each script input must specify a registered artifact and optionally run_id.": "脚本输入须指定已登记的 artifact 和可选的 run_id。",
  "Script inputs must come from the Runs selected for this analysis.": "脚本输入须来自本次所选的 Run。",
  "The analysis script is not available within this input scope.": "此输入范围中没有该分析脚本。",
  "Reusing a script requires selecting the original analysis's input Runs.": "复用脚本需选择原分析的输入 Run。",
  "The saved script's contents have changed.": "保存脚本的内容已改变。",
  "Select a Python script from the project's scripts/diagnostics or scripts/plotting directory.": "请选择项目 scripts/diagnostics 或 scripts/plotting 中的 Python 脚本。",
  "The script exceeded the 120-second runtime limit.": "脚本运行超过 120 秒。",
  "The historical Run ID registration is inconsistent.": "历史 Run ID 登记不一致。",
  "The historical task directory must not be a symbolic link.": "历史任务目录不能是符号链接。",
  "Experiment attachments must be a real experiment directory within the same project.": "试验附件必须是同一项目的真实试验目录。",
  "The experiment results do not match the actual binding to this numerical Run.": "试验结果与本数值 Run 的实际绑定不一致。",
  "The P5 receipt directory must not be a symbolic link.": "P5 回执目录不能是符号链接。",
  "The old and new P5 receipts conflict. Verify the originals.": "新旧 P5 回执冲突，必须核对原件。",
  "The historical migration manifest must not be a symbolic link.": "历史迁移清单不能是符号链接。",
  "The historical migration manifest does not match this Run.": "历史迁移清单与本次 Run 不一致。",
  "Registered historical experiment attachments cannot be replaced.": "已登记的历史试验附件不能更换。",
  "This Run's archive directory is incomplete. Check the archive.": "本 Run 的归档目录不完整，请检查档案。",
  "The original evidence or archived copy does not match the migration manifest.": "原始证据或归档副本与迁移清单不一致。",
  "The task state or official retrieval result differs before and after archiving.": "归档前后任务状态或正式取件结果不一致。",
  "Specify a registered control root directory.": "必须指定已登记的控制根目录。",
  "The historical retry record points to itself.": "历史重试记录指向自身。",
  "The Run ID in the historical retry record does not match the registration.": "历史重试记录的 Run ID 与登记不一致。",
  "The experiment receipt must not be a symbolic link.": "试验回执不能是符号链接。",
  "The P5 receipt must not be a symbolic link.": "P5 回执不能是符号链接。",
  "The P5 receipt file is invalid.": "P5 回执文件无效。",
  "The new P5 receipt does not match this Run and attempt.": "新增 P5 回执与本次 Run 和尝试不一致。",
  "The numerical copy remains, but there is no unique control staging tree. Retain the old path, the numerical copy, and all .migration-* entries; verify the manifest before recovery.": "数值副本仍在，但没有唯一的控制暂存树。保留旧路径、数值副本和所有 .migration-*，核对清单后再恢复。",
  "Historical control evidence in the migration manifest has changed. Verify the originals and copies.": "迁移清单中的历史控制证据已改变，请核对原件和副本。",
  "An existing P5 receipt in the migration manifest has changed.": "迁移清单中已有的 P5 回执已改变。",
  "The historical Run copy does not match the original.": "历史运行副本与原件不一致。",
  "The original experiment attachments or their copy do not match the migration manifest.": "原试验附件或其副本与迁移清单不一致。",
  "The historical Run changed before the switch.": "历史运行在切换前已变更。",
  "The P5 receipt changed after verification. Run stage and verify again.": "P5 回执在核验后发生变化，请重新执行 stage 和 verify。",
  "There is no historical archive switch to roll back.": "没有可回滚的历史归档切换。",
  "The historical switch receipt does not match the original Run registration.": "历史切换回执与原运行登记不一致。",
  "The archived P5 receipt cannot be verified. Restore the archive control directory first.": "无法确认归档 P5 回执，请先恢复归档控制目录。",
  "The P5 receipt changed during synchronization.": "P5 回执在同步时改变。",
  "The historical Run changed before restaging.": "历史运行在重新暂存前已变更。",
  "The experiment attachment copy does not match the original.": "试验附件副本与原件不一致。",
  "The historical Run registration changed during archiving.": "历史运行登记在归档期间发生变化。",
  "Calibration valid days": "率定有效日数",
  "Validation valid days": "验证有效日数"
};
  const releaseRuntimePatterns = [
  [
    "^Review ID `([\\s\\S]*?)`\\. Coordinate order is longitude, latitude\\.$",
    [
      "复核编号 `",
      1,
      "`。坐标顺序为经度、纬度。"
    ]
  ],
  [
    "^Review artifact cannot be read: ([\\s\\S]*?)$",
    [
      "复核产物不可读取：",
      1
    ]
  ],
  [
    "^Review artifact content has changed: ([\\s\\S]*?)$",
    [
      "复核产物内容已改变：",
      1
    ]
  ],
  [
    "^The draft's GRDC station ID does not match ([\\s\\S]*?)\\.$",
    [
      "草稿对应的 GRDC 站号与 ",
      1,
      " 不同。"
    ]
  ],
  [
    "^([\\s\\S]*?): choose either final spatial evidence or a pending candidate record\\.$",
    [
      1,
      " 请在最终空间证据和待选候选记录中选择一项。"
    ]
  ],
  [
    "^([\\s\\S]*?): the draft ID associated with the spatial evidence is missing\\.$",
    [
      1,
      " 缺少空间证据所属的草稿编号。"
    ]
  ],
  [
    "^([\\s\\S]*?): the final evidence does not match the GRDC station\\.$",
    [
      1,
      " 的最终证据与 GRDC 站点不一致。"
    ]
  ],
  [
    "^([\\s\\S]*?) \\(area warning\\)$",
    [
      1,
      "（面积告警）"
    ]
  ],
  [
    "^\\[Review figure\\]\\(([\\s\\S]*?)\\)$",
    [
      "[复核图](",
      1,
      ")"
    ]
  ],
  [
    "^\n\\*\\*([\\s\\S]*?) candidates\\*\\*$",
    [
      "\n**",
      1,
      " 候选**"
    ]
  ],
  [
    "^([\\s\\S]*?): the pending candidate record does not match this draft\\.$",
    [
      1,
      " 的待选候选记录不对应此草稿。"
    ]
  ],
  [
    "^([\\s\\S]*?): the candidate review figure path does not match\\.$",
    [
      1,
      " 的候选复核图路径不一致。"
    ]
  ],
  [
    "^\\*\\*([\\s\\S]*?) configuration at the reviewed revision\\*\\*$",
    [
      "**",
      1,
      " 同版配置**"
    ]
  ],
  [
    "^- ([\\s\\S]*?) · ([\\s\\S]*?) · ([\\s\\S]*?) m · Snapping candidate upstream area ([\\s\\S]*?) km²$",
    [
      "- ",
      1,
      " · ",
      2,
      " · ",
      3,
      " m · 吸附候选上游面积 ",
      4,
      " km²"
    ]
  ],
  [
    "^([\\s\\S]*?): the draft has changed\\. Present the review again\\.$",
    [
      1,
      " 草稿已改变，请重新展示复核。"
    ]
  ],
  [
    "^([\\s\\S]*?): the pending review record does not match this draft\\.$",
    [
      1,
      " 的待复核记录不对应此草稿。"
    ]
  ],
  [
    "^The calibration progress file is temporarily unreadable or incomplete \\(([\\s\\S]*?)\\)\\.$",
    [
      "率定进度文件暂不可读或不完整（",
      1,
      "）。"
    ]
  ],
  [
    "^The maximum evaluation count must be an integer from ([\\s\\S]*?) to ([\\s\\S]*?)\\.$",
    [
      "最大评估次数须为 ",
      1,
      " 至 ",
      2,
      " 的整数。"
    ]
  ],
  [
    "^([\\s\\S]*?) must be a positive integer\\.$",
    [
      1,
      " 须为正整数。"
    ]
  ],
  [
    "^([\\s\\S]*?) only accepts changes to lower, upper, and enabled\\.$",
    [
      1,
      " 仅接受 lower、upper 和 enabled 参数修改。"
    ]
  ],
  [
    "^The minimum valid observation fraction must be greater than ([\\s\\S]*?) and no greater than ([\\s\\S]*?)\\.$",
    [
      "最低有效观测比例须大于 ",
      1,
      " 且不超过 ",
      2,
      "。"
    ]
  ],
  [
    "^Calibration period: ([\\s\\S]*?)/([\\s\\S]*?) valid days \\(([\\s\\S]*?)\\); missing observations are not filled with zeros\\.$",
    [
      "率定期 ",
      1,
      "/",
      2,
      " 天有效（",
      3,
      "）；缺测不补零。"
    ]
  ],
  [
    "^No calibratable parameter is registered: ([\\s\\S]*?)$",
    [
      "未登记可率定参数：",
      1
    ]
  ],
  [
    "^Calibration period: ([\\s\\S]*?)/([\\s\\S]*?) valid days; coverage is below the configured fraction ([\\s\\S]*?)\\.$",
    [
      "率定期 ",
      1,
      "/",
      2,
      " 天有效，覆盖率低于设定比例 ",
      3,
      "。"
    ]
  ],
  [
    "^([\\s\\S]*?)\\.enabled must be a boolean\\.$",
    [
      1,
      ".enabled 须为布尔值。"
    ]
  ],
  [
    "^([\\s\\S]*?)\\.([\\s\\S]*?) must be a finite number\\.$",
    [
      1,
      ".",
      2,
      " 须为有限数值。"
    ]
  ],
  [
    "^([\\s\\S]*?) must be true or false\\.$",
    [
      1,
      " 应为 true 或 false。"
    ]
  ],
  [
    "^Complete the shared model configuration ([\\s\\S]*?)\\.$",
    [
      "请填写共享模型配置 ",
      1,
      "。"
    ]
  ],
  [
    "^([\\s\\S]*?) must be a positive integer \\(token count\\)\\.$",
    [
      1,
      " 应为正整数（token 数）。"
    ]
  ],
  [
    "^Shared model configuration ([\\s\\S]*?) has an invalid format\\.$",
    [
      "共享模型配置 ",
      1,
      " 格式错误。"
    ]
  ],
  [
    "^Complete ([\\s\\S]*?): $",
    [
      "请填写 ",
      1,
      " 中的 "
    ]
  ],
  [
    "^([\\s\\S]*?) must be one of: $",
    [
      1,
      " 应为："
    ]
  ],
  [
    "^([\\s\\S]*?) has an invalid model list\\.$",
    [
      1,
      " 的 model 列表无效。"
    ]
  ],
  [
    "^([\\s\\S]*?)/([\\s\\S]*?) valid days \\(([\\s\\S]*?)\\); metrics with insufficient coverage will be marked as not computable\\.$",
    [
      1,
      "/",
      2,
      " 日有效（",
      3,
      "）；不足覆盖率的指标将标为不可计算。"
    ]
  ],
  [
    "^([\\s\\S]*?) must be an absolute path\\.$",
    [
      1,
      " 须为绝对路径。"
    ]
  ],
  [
    "^No MERIT reach was found within ([\\s\\S]*?) km\\. Select a point closer to the river network\\.$",
    [
      "附近 ",
      1,
      " km 内没有 MERIT 河段，请靠近河网选点。"
    ]
  ],
  [
    "^The source partition is missing for COMID ([\\s\\S]*?)\\.$",
    [
      "缺少 COMID ",
      1,
      " 的源分区。"
    ]
  ],
  [
    "^The source partition does not contain COMID ([\\s\\S]*?)\\.$",
    [
      "源分区中没有 COMID ",
      1,
      "。"
    ]
  ],
  [
    "^([\\s\\S]*?) must be a JSON object\\.$",
    [
      1,
      " 须为 JSON 对象。"
    ]
  ],
  [
    "^([\\s\\S]*?) must use YYYY-MM-DD\\.$",
    [
      1,
      " 须为 YYYY-MM-DD。"
    ]
  ],
  [
    "^([\\s\\S]*?) identifier is invalid\\.$",
    [
      1,
      " 标识无效。"
    ]
  ],
  [
    "^Cannot find ([\\s\\S]*?) record ([\\s\\S]*?)\\.$",
    [
      "找不到 ",
      1,
      " 记录 ",
      2,
      "。"
    ]
  ],
  [
    "^([\\s\\S]*?) contains unsupported fields: $",
    [
      1,
      " 包含未支持的字段："
    ]
  ],
  [
    "^([\\s\\S]*?) Review the selected reach or native data\\.$",
    [
      1,
      " 请复核选定河段或原生数据。"
    ]
  ],
  [
    "^\\. A continuous native D8 channel between both endpoints of selected COMID ([\\s\\S]*?) could not be verified within the valid native window$",
    [
      "。无法在有效原生窗口内核验所选 COMID ",
      1,
      " 两端的连续 D8 河道"
    ]
  ],
  [
    "^\\. Target upstream area ([\\s\\S]*?) km²; allowed area difference ([\\s\\S]*?)$",
    [
      "。目标上游面积 ",
      1,
      " km²，允许面积偏差 ",
      2
    ]
  ],
  [
    "^; allowed range ([\\s\\S]*?)–([\\s\\S]*?) km²\\. The cell with the closest area within the radius has ([\\s\\S]*?) km² upstream area; difference ([\\s\\S]*?); distance from the snap reference point ([\\s\\S]*?) m\\. Delineation stopped\\. Review the station coordinates, upstream area and selected reach\\.$",
    [
      "，允许范围 ",
      1,
      "–",
      2,
      " km²。半径内面积最接近的像元为 ",
      3,
      " km²，偏差 ",
      4,
      "，距吸附参考点 ",
      5,
      " m。已停止提取，请复核站点坐标、上游面积和所选河段。"
    ]
  ],
  [
    "^Distance from the snap reference point ([\\s\\S]*?) m; upstream area ([\\s\\S]*?) km²$",
    [
      "距吸附参考点 ",
      1,
      " m、上游面积 ",
      2,
      " km²"
    ]
  ],
  [
    "^Delineation stopped because the final native outlet is not on the D8 channel chain for the selected COMID ([\\s\\S]*?)\\. Review the candidate reaches\\.$",
    [
      "最终原生汇流点不在所选 COMID ",
      1,
      " 对应的 D8 河道链上，已停止提取；请复核候选河段。"
    ]
  ],
  [
    "^Reach outlet ([\\s\\S]*?)$",
    [
      "河段出口 ",
      1
    ]
  ],
  [
    "^The complete upstream native window exceeds the ([\\s\\S]*?) budget\\. It requires ([\\s\\S]*?) pixels and an estimated ([\\s\\S]*?) GiB; the current limit is ([\\s\\S]*?) pixels and ([\\s\\S]*?) GiB\\.$",
    [
      "完整上游原生窗口超过",
      1,
      "预算。需要 ",
      2,
      " 个像元，预计占用 ",
      3,
      " GiB，当前上限为 ",
      4,
      " 个像元、",
      5,
      " GiB。"
    ]
  ],
  [
    "^Station ([\\s\\S]*?)$",
    [
      "站点 ",
      1
    ]
  ],
  [
    "^([\\s\\S]*?) has active-cell mask dimensions that require verification\\.$",
    [
      1,
      " 的活动掩膜维度需核验。"
    ]
  ],
  [
    "^The VICGlobal file used in the plan, ([\\s\\S]*?), changed\\. Verify it again and regenerate the plan\\.$",
    [
      "计划所用 VICGlobal 文件 ",
      1,
      " 已改变，请重新核验并生成计划。"
    ]
  ],
  [
    "^([\\s\\S]*?) has an invalid ([\\s\\S]*?) axis dimension\\.$",
    [
      1,
      " 的 ",
      2,
      " 轴维度无效。"
    ]
  ],
  [
    "^([\\s\\S]*?) requires verification of its ([\\s\\S]*?) axis\\.$",
    [
      1,
      " 的 ",
      2,
      " 轴需核验。"
    ]
  ],
  [
    "^The VICGlobal file used in the plan, ([\\s\\S]*?), is unreadable\\. Verify it again\\.$",
    [
      "计划所用 VICGlobal 文件 ",
      1,
      " 不可读，请重新核验。"
    ]
  ],
  [
    "^([\\s\\S]*?) has inconsistent grid coordinates between the parameter file and domain\\.$",
    [
      1,
      " 参数文件和 domain 的网格坐标不一致。"
    ]
  ],
  [
    "^VICGlobal ([\\s\\S]*?) is missing or cannot verify ([\\s\\S]*?)\\. Check the regional files and coordinates/mask\\.$",
    [
      "VICGlobal ",
      1,
      " 缺少或无法核验 ",
      2,
      "，请检查区域文件和坐标／掩膜。"
    ]
  ],
  [
    "^([\\s\\S]*?)–([\\s\\S]*?) \\(including MetSim history\\)$",
    [
      1,
      "–",
      2,
      "（含 MetSim 历史）"
    ]
  ],
  [
    "^([\\s\\S]*?)–([\\s\\S]*?) \\(including MetSim history\\)\\. Daily dates and units checked in (\\d+) annual files\\. UTC days are assumed where source intervals are missing\\.$",
    [
      1,
      "–",
      2,
      "（含 MetSim 历史）；",
      3,
      " 个年文件的逐日日期和单位已核对。未注明统计时段时，按 UTC 日界处理。"
    ]
  ],
  [
    "^([\\s\\S]*?)–([\\s\\S]*?) \\(including MetSim history\\)\\. Found (\\d+) daily filenames\\. Checked the first and last files for each variable\\. UTC days are assumed where source intervals are missing\\. All files are checked during preparation\\.$",
    [
      1,
      "–",
      2,
      "（含 MetSim 历史）；",
      3,
      " 个逐日文件名齐备，已核对各变量首末文件。未注明统计时段时，按 UTC 日界处理。准备输入时将检查全部文件。"
    ]
  ],
  [
    "^([\\s\\S]*?) passed modelling extent and local active-cell mask checks$",
    [
      1,
      " 已通过建模范围和局部活动掩膜核验"
    ]
  ],
  [
    "^The meteorological file must contain ([\\s\\S]*?) daily records and lat/lon dimensions$",
    [
      "气象文件须含 ",
      1,
      " 个日记录和 lat/lon 维度"
    ]
  ],
  [
    "^Missing (\\d+) meteorological files: ([\\s\\S]+)$",
    [
      "缺少 ",
      1,
      " 个气象文件：",
      2
    ]
  ],
  [
    "^The station routing extent has only ([\\s\\S]*?) columns on the 0\\.1° grid; current RVIC parameter generation requires at least 2 columns$",
    [
      "站点汇流范围在 0.1° 网格上仅 ",
      1,
      " 列，当前 RVIC 参数生成至少需要 2 列"
    ]
  ],
  [
    "^The 0\\.1° extent has ([\\s\\S]*?) columns; valid cells will be confirmed during routing preparation$",
    [
      "0.1° 范围为 ",
      1,
      " 列；有效网格由汇流构建确认"
    ]
  ],
  [
    "^([\\s\\S]*?) is missing required time records: ([\\s\\S]*?)$",
    [
      1,
      " 缺少所需时间记录：",
      2
    ]
  ],
  [
    "^The configuration must be smaller than 1 MiB: ([\\s\\S]*?)$",
    [
      "配置须小于 1 MiB：",
      1
    ]
  ],
  [
    "^The configuration must be a JSON object: ([\\s\\S]*?)$",
    [
      "配置须为 JSON 对象：",
      1
    ]
  ],
  [
    "^The execution registration field ([\\s\\S]*?) must be a path\\.$",
    [
      "执行登记中的 ",
      1,
      " 须为路径。"
    ]
  ],
  [
    "^The basin concurrency limit has been reached \\(([\\s\\S]*?)\\)\\. Submit when a slot becomes available\\.$",
    [
      "流域并发已达上限（",
      1,
      "），请在有空闲席位后提交。"
    ]
  ],
  [
    "^([\\s\\S]*?) has exited, but some child processes have not finished\\.$",
    [
      1,
      " 已退出，但仍有未结束的下属进程。"
    ]
  ],
  [
    "^([\\s\\S]*?) exit code ([\\s\\S]*?): $",
    [
      1,
      " 退出码 ",
      2,
      ": "
    ]
  ],
  [
    "^The shared queue cannot verify Run index ([\\s\\S]*?); the current number of running tasks needs verification\\.$",
    [
      "共享队列无法校验运行索引 ",
      1,
      "；当前运行数量待核查。"
    ]
  ],
  [
    "^The registered parameter file does not contain ([\\s\\S]*?)\\.$",
    [
      "已登记参数文件没有 ",
      1,
      "。"
    ]
  ],
  [
    "^([\\s\\S]*?) has spatial dimensions that do not match the active cells\\.$",
    [
      1,
      " 的空间维度与活动格不一致。"
    ]
  ],
  [
    "^([\\s\\S]*?) mm/day$",
    [
      1,
      " mm/日"
    ]
  ],
  [
    "^Built: ([\\s\\S]*?) active grid cells \\(0\\.1 degrees\\)$",
    [
      "已构建：",
      1,
      " 个有效网格（0.1°）"
    ]
  ],
  [
    "^There are already ([\\s\\S]*?) basin extraction tasks running or queued\\.$",
    [
      "已有 ",
      1,
      " 个流域提取任务正在运行或排队。"
    ]
  ],
  [
    "^MERIT tributary COMID ([\\s\\S]*?) does not share the native confluence cell of the selected reach\\.$",
    [
      "MERIT 支流 COMID ",
      1,
      " 未与所选河段共用原生汇合像元。"
    ]
  ],
  [
    "^MERIT tributary COMID ([\\s\\S]*?) does not have a unique, independent native D8 inflow edge\\.$",
    [
      "MERIT 支流 COMID ",
      1,
      " 没有唯一且独立的原生 D8 汇入边。"
    ]
  ],
  [
    "^The historical output directory is missing or contains symbolic links: ([\\s\\S]*?)$",
    [
      "缺失或存在符号链接的历史输出目录：",
      1
    ]
  ],
  [
    "^This archive operation is unavailable for the current historical Run: ([\\s\\S]*?)$",
    [
      "当前历史运行不可执行此归档操作：",
      1
    ]
  ],
  [
    "^Historical attachments must not contain symbolic links: ([\\s\\S]*?)$",
    [
      "历史附件不能包含符号链接：",
      1
    ]
  ],
  [
    "^Historical numerical results reference another directory: ([\\s\\S]*?)$",
    [
      "历史数值结果引用另一个目录：",
      1
    ]
  ],
  [
    "^Historical evidence contains a file that cannot be archived: ([\\s\\S]*?)$",
    [
      "历史证据含不能归档的文件：",
      1
    ]
  ],
  [
    "^The VICGlobal file must be within the registered root directory: ([\\s\\S]*?)$",
    [
      "VICGlobal 文件须位于登记根目录内：",
      1
    ]
  ],
  [
    "^The VICGlobal registration must include an absolute root directory and regional file pairs: ([\\s\\S]*?)$",
    [
      "VICGlobal 登记须包含绝对根目录和区域文件对：",
      1
    ]
  ],
  [
    "^The VICGlobal file path cannot be resolved: ([\\s\\S]*?)$",
    [
      "VICGlobal 文件路径无法解析：",
      1
    ]
  ],
  [
    "^Invalid VICGlobal region name: ([\\s\\S]*?)$",
    [
      "VICGlobal 区域名称无效：",
      1
    ]
  ],
  [
    "^VICGlobal ([\\s\\S]*?) requires parameters and domain registrations: ([\\s\\S]*?)$",
    [
      "VICGlobal ",
      1,
      " 须登记 parameters 和 domain：",
      2
    ]
  ],
  [
    "^VICGlobal ([\\s\\S]*?) file pairs must use standard filenames and be in the same directory: ([\\s\\S]*?)$",
    [
      "VICGlobal ",
      1,
      " 文件对须使用标准文件名并位于同一目录：",
      2
    ]
  ]
].map(([pattern, parts]) => [new RegExp(pattern), parts]);

  function toChinese(source) {
    if (Object.hasOwn(releaseRuntimeChinese, source)) return releaseRuntimeChinese[source];
    const fileIssue = /^((?:[A-Za-z]:)?[^:\r\n]+?\.nc4?): (.+)$/.exec(source);
    if (fileIssue) {
      const reason = Object.hasOwn(releaseRuntimeChinese, fileIssue[2]) && releaseRuntimeChinese[fileIssue[2]];
      if (reason) return fileIssue[1] + '：' + reason;
      const records = /^The meteorological file must contain (\d+) daily records and lat\/lon dimensions$/.exec(fileIssue[2]);
      if (records) return fileIssue[1] + '：气象文件须含 ' + records[1] + ' 个日记录和 lat/lon 维度';
    }
    // Translate a complete known spatial diagnostic; never reinterpret its data
    // as another message or partially translate an unrecognised reason.
    const distance = /^(.+\.) Actual displacement ([+\-\d.eE,]+) m; configured limit ([+\-\d.eE,]+) m\.$/.exec(source);
    if (distance) {
      const reason = Object.hasOwn(releaseRuntimeChinese, distance[1]) && releaseRuntimeChinese[distance[1]];
      return reason ? reason + ' 实际偏移 ' + distance[2] + ' m，设定上限 ' + distance[3] + ' m。' : source;
    }
    const area = /^(No native channel cell within the snap radius meets the (?:minimum channel area|area criterion))\. Target upstream area ([+\-\d.eE,]+) km²; allowed area difference ([+\-\d.eE]+%); allowed range ([+\-\d.eE,]+)–([+\-\d.eE,]+) km²\. The cell with the closest area within the radius has ([+\-\d.eE,]+) km² upstream area; difference ([+\-\d.eE]+%); distance from the snap reference point ([+\-\d.eE,]+) m\. Delineation stopped\. Review the station coordinates, upstream area and selected reach\.$/.exec(source);
    if (area) {
      return releaseRuntimeChinese[area[1]] + '。目标上游面积 ' + area[2] + ' km²，允许面积偏差 ' + area[3]
        + '，允许范围 ' + area[4] + '–' + area[5] + ' km²。半径内面积最接近的像元为 ' + area[6]
        + ' km²，偏差 ' + area[7] + '，距吸附参考点 ' + area[8] + ' m。已停止提取，请复核站点坐标、上游面积和所选河段。';
    }
    for (const [pattern, parts] of releaseRuntimePatterns) {
      const match = pattern.exec(source);
      if (match) return parts.map(part => typeof part === 'number' ? match[part] : part).join('');
    }
    if (Object.hasOwn(chinese, source)) return chinese[source];
    if (source.startsWith('连接失败：')) {
      const detail = source.slice('连接失败：'.length);
      if (Object.hasOwn(chinese, detail)) return '连接失败：' + chinese[detail];
    }
    return source;
  }

  window.vicServiceMessage = (source, locale) => locale === 'en' ? toEnglish(source) : toChinese(source);
})();
