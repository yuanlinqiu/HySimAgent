"""Run evidence and scientific calculations launch no models; small saved NetCDF files verify numerical conventions."""
import json
import os
from pathlib import Path
import tempfile
import unittest
import numpy as np
from netCDF4 import Dataset
from unittest.mock import patch
from backend.diagnostic_tools import run_call
from backend.task_archive import TaskArchive
from scripts.diagnostics import catalog as C
from scripts.diagnostics.analysis import compute, expression, array
from scripts.diagnostics.tools import execute

class DiagnosticTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        self.task=self.root/'task'; self.task.mkdir()
        self.params=self.task/'params.nc'; self.domain=self.task/'domain.nc'
        for path in (self.params,self.domain):
            with Dataset(path,'w') as ds:
                for name,size in [('lat',2),('lon',3),('nlayer',2),('time',3),('nv',2)]: ds.createDimension(name,size)
                ds.createVariable('lat','f8',('lat',))[:]=[32,33]
                ds.createVariable('lon','f8',('lon',))[:]=[113,114,115]
                mask=ds.createVariable('run_cell' if path==self.params else 'mask','i4',('lat','lon'))
                mask[:]=[[1,1,0],[0,1,0]]
                if path==self.params:
                    ds.createVariable('infilt','f8',('lat','lon'),fill_value=-999)[:]=[[.2,.2,999],[999,.2,999]]
                    ds.createVariable('Dsmax','f8',('lat','lon'),fill_value=-999)[:]=[[1,3,999],[999,8,999]]
                    dep=ds.createVariable('depth','f8',('nlayer','lat','lon'));dep.units='m'
                    dep[:]=np.array([np.ones((2,3))*.1,np.ones((2,3))*.7])
                    t=ds.createVariable('time','f8',('time',));t.units='days since 2000-01-01';t.calendar='standard';t.bounds='time_bnds';t[:]=[30,31,32]
                    ds.createVariable('time_bnds','f8',('time','nv'))[:]=[[30,31],[31,32],[32,33]]
                    q=ds.createVariable('P','f8',('time','lat','lon'));q.units='mm';q.cell_methods='time: sum';q[:]=np.arange(1,4)[:,None,None]*np.ones((3,2,3))
        state=dict(status='complete',stages={'parameters':{'status':'accepted','outputs':{'parameters':str(self.params),'domain':str(self.domain)}}})
        C.write_json(self.task/'state.json',state)
        self.record=dict(id='run-a',task_dir=str(self.task),contract={'comid':1,'period':{'start':'2000-01-31','end':'2000-02-02'}})
        self.catalog=C.build(self.record,project=self.root)
        self.output=self.root/'analysis'
        self.params_id=next(k for k,v in self.catalog['artifacts'].items() if v['path']==str(self.params))
    def summary(self):
        return compute(self.catalog,dict(operation='summary',inputs={v:{'artifact':self.params_id,'variable':v} for v in ('infilt','Dsmax','depth')}),self.output)
    def test_calibration_parameter_schema_follows_verified_execution_not_parameter_alias(self):
        manifest = self.task / 'stages/calibration/work/manifest.json'
        parameters = [
            dict(name='D3', variable='depth', lower=.1, upper=1, layer=0),
            dict(name='root_multiplier', variable='root_depth', lower=.1, upper=2,
                 mode='scale', root_zone=2),
            dict(name='unmapped', variable='custom_field', lower=0, upper=1),
        ]
        C.write_json(manifest, dict(preflight=dict(status='preflight_passed', parameters=parameters)))
        from scripts.diagnostics.calibration_parameters import calibration_schema
        state = dict(stages=dict(calibration=dict(status='complete', artifacts={str(manifest):
                     dict(sha256=C.sha256(manifest), size=manifest.stat().st_size)})))
        C.write_json(self.task/'state.json', state)
        record = dict(self.record, contract=dict(purpose='calibration'))
        schema = C.listing(C.build(record, project=self.root))['calibration_parameters']
        fields = schema['parameters']
        self.assertEqual((fields['D3']['storage_layer_index'], fields['D3']['physical_soil_layer']), (0, 1))
        self.assertEqual(fields['D3']['value_unit'], 'm')
        self.assertEqual((fields['root_multiplier']['storage_root_zone_index'],
                          fields['root_multiplier']['physical_root_zone']), (2, 3))
        self.assertNotIn('physical_soil_layer', fields['root_multiplier'])
        self.assertEqual((fields['root_multiplier']['value_unit'],
                          fields['root_multiplier']['reference_variable_unit']), ('1', 'm'))
        self.assertNotIn('variable_definition', fields['unmapped'])
        relocated = self.root/'relocated'
        self.task.rename(relocated)
        self.assertEqual(calibration_schema(relocated, (self.task, relocated))['parameters'], fields)
        moved_manifest = relocated/manifest.relative_to(self.task)
        moved_manifest.write_bytes(moved_manifest.read_bytes() + b' ')
        self.assertIsNone(calibration_schema(relocated, (self.task, relocated)))
        moved_manifest.unlink()
        self.assertIsNone(calibration_schema(relocated, (self.task, relocated)))

    def test_task_bound_compute_stores_actual_report_in_logical_task(self):
        archive = TaskArchive(self.root/'runs')
        task = archive.reserve()
        run = '1'*32
        record = dict(self.record, id=run, _output_relocation=(self.root/'old', task/'numerical'))
        catalog = C.build(dict(self.record, id=run), project=self.root)
        artifact = next(key for key, value in catalog['artifacts'].items() if value['path'] == str(self.params))
        arguments = dict(run_id=run, request=dict(operation='summary',
                         inputs={'Dsmax': dict(artifact=artifact, variable='Dsmax')}))
        with patch('backend.diagnostic_tools.selected_record', return_value=record), \
                patch('backend.diagnostic_tools.publish', return_value=(catalog, None)):
            result = run_call(None, 'diagnostic_compute', arguments, {}, project=self.root)
        path = Path(result['report_path'])
        self.assertTrue(path.is_relative_to(task/'diagnostics/analyses'/run))
        self.assertEqual(json.loads(path.read_text())['statistics']['Dsmax']['median'], 3)

    def test_active_domain_layer_and_units(self):
        result=self.summary()
        self.assertEqual(result['statistics']['Dsmax']['median'],3)
        self.assertEqual(result['statistics']['Dsmax']['valid_count'],3)
        np.testing.assert_allclose(result['statistics']['depth']['mean'],[.1,.7])
        self.assertEqual(result['statistics']['depth']['remaining_dimensions'],['nlayer'])
        self.assertIsNone(result['inputs']['Dsmax']['units'])
        self.assertEqual(result['inputs']['depth']['units'],'m')
        self.assertTrue(Path(result['report_path']).is_file())
        self.assertEqual(result['inputs']['Dsmax']['source']['run_id'],'run-a')
        self.assertEqual(self.catalog['artifacts'][self.params_id]['module'],'parameters')
    def test_single_cell_summary_preserves_layers_and_time(self):
        for variable,dimension,expected in [('depth','nlayer',[.1,.7]),('P','time',[1,2,3])]:
            with self.subTest(variable=variable):
                result=compute(self.catalog,dict(operation='summary',inputs={variable:{
                    'artifact':self.params_id,'variable':variable,'selection':{'lat':0,'lon':0}}}),self.output)
                statistics=result['statistics'][variable]
                self.assertEqual(statistics['remaining_dimensions'],[dimension])
                for name in ('min','median','max','mean'):
                    np.testing.assert_allclose(statistics[name],expected)
                self.assertEqual(statistics['valid_count'],[1]*len(expected))
    def test_explicit_empty_reduction_preserves_values_and_missing_cells(self):
        result=compute(self.catalog,dict(operation='summary',reduce_dims=[],inputs={
            'D':{'artifact':self.params_id,'variable':'Dsmax'},
            'point':{'artifact':self.params_id,'variable':'depth','selection':{'nlayer':0,'lat':0,'lon':0}},
        }),self.output)
        grid=result['statistics']['D']
        self.assertEqual(grid['remaining_dimensions'],['lat','lon'])
        for name in ('min','median','max','mean'):
            self.assertEqual(grid[name],[[1,3,None],[None,8,None]])
        self.assertEqual(grid['valid_count'],[[1,1,0],[0,1,0]])
        point=result['statistics']['point']
        self.assertEqual(point['remaining_dimensions'],[])
        for name in ('min','median','max','mean'):
            self.assertAlmostEqual(point[name],.1)
        self.assertEqual(point['valid_count'],1)
    def test_mask_is_applied_after_indexing_a_spatial_axis(self):
        values,_=array(self.catalog,dict(artifact=self.params_id,variable='Dsmax',selection={'lat':1}))
        self.assertEqual(values.count(),1)
        self.assertEqual(float(values.mean()),8)
    def test_active_mask_follows_reordered_variable_dimensions(self):
        with Dataset(self.params,'a') as ds:
            ds.createVariable('Dsmax_lonlat','f8',('lon','lat'))[:]=[[1,999],[3,8],[999,999]]
            ds.createVariable('depth_lonlayerlat','f8',('lon','nlayer','lat'))[:]=[
                [[.1,.1],[.7,.7]],[[.1,.1],[.7,.7]],[[.1,.1],[.7,.7]]]
        self.catalog=C.build(self.record,project=self.root)
        cases=[
            ('Dsmax_lonlat',{},[[1,None],[3,8],[None,None]]),
            ('Dsmax_lonlat',{'lat':1},[None,8,None]),
            ('Dsmax_lonlat',{'lon':1},[3,8]),
            ('depth_lonlayerlat',{},[[[.1,None],[.7,None]],[[.1,.1],[.7,.7]],[[None,None],[None,None]]]),
            ('depth_lonlayerlat',{'lat':0},[[.1,.7],[.1,.7],[None,None]]),
            ('depth_lonlayerlat',{'lon':1},[[.1,.1],[.7,.7]]),
            ('depth_lonlayerlat',{'lat':1,'lon':1},[.1,.7]),
        ]
        for variable,selection,expected in cases:
            with self.subTest(variable=variable,selection=selection):
                values,metadata=array(self.catalog,dict(artifact=self.params_id,variable=variable,selection=selection))
                self.assertTrue(metadata['mask_applied'])
                self.assertEqual(values.tolist(),expected)
        result=compute(self.catalog,dict(operation='summary',inputs={
            'D':{'artifact':self.params_id,'variable':'Dsmax_lonlat'},
            'depth':{'artifact':self.params_id,'variable':'depth_lonlayerlat'},
            'P':{'artifact':self.params_id,'variable':'P'},
        }),self.output)
        self.assertEqual(result['statistics']['D']['mean'],4)
        self.assertEqual(result['statistics']['D']['valid_count'],3)
        self.assertEqual(result['statistics']['depth']['remaining_dimensions'],['nlayer'])
        np.testing.assert_allclose(result['statistics']['depth']['median'],[.1,.7])
        self.assertEqual(result['statistics']['P']['remaining_dimensions'],['time'])
        self.assertEqual(result['statistics']['P']['mean'],[1,2,3])
    def test_domain_disagreement_is_not_silently_accepted(self):
        with Dataset(self.domain,'a') as ds: ds['mask'][0,0]=0
        self.catalog=C.build(self.record,project=self.root)
        with self.assertRaisesRegex(ValueError,'mask differ'): self.summary()
    def test_changes_and_producer_hash_are_detected(self):
        self.record['artifacts']={str(self.params):{'sha256':C.sha256(self.params)}}
        frozen=C.build(self.record,project=self.root)
        before=self.params.stat()
        with Dataset(self.params,'a') as ds: ds['Dsmax'][0,0]=2
        os.utime(self.params,ns=(before.st_atime_ns,before.st_mtime_ns))
        with self.assertRaisesRegex(ValueError,'fingerprint'): C.artifact(frozen,self.params_id)
    def test_cleanup_missing_and_archive_statuses(self):
        missing=self.task/'gone.nc'
        C.write_json(self.task/'cleanup.json',{'removed':[str(missing)]})
        self.record['outputs']={'missing':str(missing)}
        archive=self.root/'archive';archive.mkdir();(archive/'saved.txt').write_text('saved')
        link=self.task/'archived.txt';link.symlink_to(archive/'saved.txt')
        self.record['outputs']['archive']=str(link)
        catalog=C.build(self.record,project=self.root)
        self.assertEqual(next(v['status'] for v in catalog['artifacts'].values() if v['path']==str(missing)),'cleaned')
        self.assertEqual(next(v['status'] for v in catalog['artifacts'].values() if v['path']==str(link)),'inaccessible')
        C.write_json(self.root/'config/diagnostics.local.json',{'archive_roots':[str(archive)]})
        catalog=C.build(self.record,project=self.root)
        self.assertEqual(next(v['status'] for v in catalog['artifacts'].values() if v['path']==str(link)),'archived')
    def test_catalog_version_and_no_latest_or_external_path(self):
        outside=self.root/'old.nc';outside.write_text('not evidence')
        self.record['outputs']={'old':str(outside)}
        catalog,path=C.publish(self.record,project=self.root,index_path=self.root/'index.json')
        self.assertNotIn(str(outside),[v['path'] for v in catalog['artifacts'].values()])
        self.assertEqual(C.load(self.root/'index.json','run-a')['version'],catalog['version'])
        with self.assertRaises(ValueError): C.load(self.root/'index.json','run-a','../../etc')
        value=json.loads(Path(path).read_text());value['identity']['comid']=2;C.write_json(path,value)
        with self.assertRaises(ValueError): C.load(self.root/'index.json','run-a')
    def test_manifest_relative_products_use_declared_run_directory(self):
        report=self.task/'reports/build_manifest.json'
        C.write_json(report,{'run_dir':str(self.task),'products':[{'path':'params.nc'}]})
        self.record['manifest']=str(report)
        catalog=C.build(self.record,project=self.root)
        self.assertFalse(any('/reports/params.nc' in v['path'] for v in catalog['artifacts'].values()))
        self.assertEqual(sum(v['path']==str(self.params) for v in catalog['artifacts'].values()),1)

    def test_aggregation_retains_statistic_and_partial_support(self):
        result=compute(self.catalog,dict(operation='aggregate',inputs={'P':{'artifact':self.params_id,'variable':'P'}},group='month',statistic='sum'),self.output)
        self.assertEqual(result['groups'],['2000-01','2000-02'])
        self.assertEqual(result['group_record_counts'],{'2000-01':1,'2000-02':2})
        self.assertEqual(result['values'][1][0][0],5)
        self.assertEqual(result['inputs']['P']['cell_methods'],'time: sum')
        self.assertIn('partial',result['coverage'])
    def test_calculation_provenance_and_no_source_write(self):
        before=C.sha256(self.params)
        result=compute(self.catalog,dict(operation='calculate',inputs={'D':{'artifact':self.params_id,'variable':'Dsmax'}},expression='mean(D)',units='mm/day'),self.output)
        self.assertEqual(result['values'],4)
        self.assertEqual(result['units_source'],'request_not_inferred')
        self.assertEqual(C.sha256(self.params),before)
        with self.assertRaises(ValueError):
            compute(self.catalog,dict(operation='summary',inputs={'D':{'artifact':self.params_id,'variable':'Dsmax'}}),self.task/'analysis')
    def test_array_plot_and_explicit_spatial_mean(self):
        result=compute(self.catalog,dict(operation='calculate',inputs={'P':{'artifact':self.params_id,'variable':'P'}},
            expression='mean(P,axis=(1,2))',units='mm',plot=True),self.output)
        self.assertEqual(result['values'],[1,2,3])
        self.assertTrue(Path(result['plot_path']).read_bytes().startswith(b'\x89PNG'))

    def test_expression_has_no_process_file_or_unbounded_broadcast(self):
        for text in ["__import__('os')","A.__class__","open('x')","[x for x in A]","diff(A,10000000)"]:
            with self.subTest(text=text),self.assertRaises(ValueError): expression(text,{'A':np.array([1,2])})
        with self.assertRaises(ValueError): expression('A+B',{'A':np.zeros((3000,1)),'B':np.zeros((1,3000))})
        with self.assertRaises(ValueError): execute('basin_simulation_start',{}, {},self.output)
    def test_cross_basin_requires_explicit_selection(self):
        other=C.build(dict(self.record,id='run-b',contract={'comid':2}),project=self.root)
        args=dict(run_id='run-a',comparison_run_ids=['run-b'],request={'operation':'summary','inputs':{'a':{'artifact':self.params_id,'variable':'Dsmax'},'b':{'artifact':self.params_id,'variable':'Dsmax','run_id':'run-b'}}})
        with self.assertRaisesRegex(ValueError,'explicit'): execute('diagnostic_compute',args,{'run-a':self.catalog,'run-b':other},self.output)
        result=execute('diagnostic_compute',dict(args,allow_cross_basin=True),{'run-a':self.catalog,'run-b':other},self.output)
        self.assertEqual(result['inputs']['b']['source']['identity']['comid'],2)

if __name__=='__main__': unittest.main()
