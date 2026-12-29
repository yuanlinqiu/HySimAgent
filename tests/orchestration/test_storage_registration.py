import json

import pytest

from scripts.orchestration.storage_registration import STORAGE_CONFIG, load_storage, storage_subdirectory


@pytest.fixture
def registration(tmp_path):
    project = tmp_path / 'checkout'
    root = tmp_path / 'disk' / 'project'
    root.mkdir(parents=True)
    path = project / STORAGE_CONFIG
    path.parent.mkdir(parents=True)
    config = dict(schema_version=1, storage_root=str(root), results_dir='result/numerical',
                  archives_dir='archives', cache_dir='cache', agent_runs_dir='agent_runs')
    path.write_text(json.dumps(config), encoding='utf-8')
    return project, root, path, config


def test_storage_paths_resolve_against_the_registered_root(registration, tmp_path, monkeypatch):
    project, root, _, _ = registration
    monkeypatch.chdir(tmp_path)
    assert load_storage(project) == dict(storage_root=root, results_dir=root/'result/numerical',
                                      archives_dir=root/'archives', cache_dir=root/'cache',
                                      agent_runs_dir=root/'agent_runs')
    assert list(root.iterdir()) == []


def test_live_directories_do_not_require_a_retired_task_bundle_root(registration):
    project, root, path, config = registration
    del config['agent_runs_dir']
    path.write_text(json.dumps(config))
    assert load_storage(project) == dict(storage_root=root, results_dir=root/'result/numerical',
                                        archives_dir=root/'archives', cache_dir=root/'cache')


def test_scoped_storage_checks_only_requested_directories(registration):
    project, root, path, config = registration
    config['archives_dir'] = '../outside'
    del config['cache_dir']
    path.write_text(json.dumps(config), encoding='utf-8')

    assert load_storage(project, directories=()) == {'storage_root': root}
    assert load_storage(project, directories=('results_dir',)) == {
        'storage_root': root, 'results_dir': root/'result/numerical',
    }
    with pytest.raises(ValueError, match='archives_dir must be a relative subdirectory'):
        load_storage(project, directories=('archives_dir',))
    with pytest.raises(ValueError, match='cache_dir must be a relative subdirectory'):
        load_storage(project, directories=('cache_dir',))
    with pytest.raises(ValueError, match='storage template fields'):
        load_storage(project)


def test_only_an_absent_default_is_optional(registration):
    project, _, path, _ = registration
    path.unlink()
    assert load_storage(project) is None
    with pytest.raises(FileNotFoundError):
        load_storage(project, config_path=path)
    path.symlink_to(path.with_name('missing.json'))
    with pytest.raises(FileNotFoundError):
        load_storage(project)


@pytest.mark.parametrize(('field', 'value', 'error'), [
    ('schema_version', True, 'schema_version=1'),
    ('extra', 'unused', 'storage template fields'),
    ('storage_root', 'relative', 'absolute path'),
    ('archives_dir', '../outside', 'relative subdirectory'),
    ('results_dir', '/tmp/results', 'relative subdirectory'),
    ('cache_dir', '.', 'relative subdirectory'),
    ('agent_runs_dir', None, 'relative subdirectory'),
])
def test_invalid_storage_fields_are_rejected(registration, field, value, error):
    project, _, path, config = registration
    config[field] = value
    path.write_text(json.dumps(config), encoding='utf-8')
    with pytest.raises(ValueError, match=error):
        load_storage(project)


def test_read_only_storage_root_is_rejected(registration, monkeypatch):
    project, root, _, _ = registration
    monkeypatch.setenv('HYSIMAGENT_READONLY_ROOTS', str(root))
    with pytest.raises(ValueError, match='read-only data source'):
        load_storage(project)


def test_nonexistent_registered_root_and_escaping_links_are_rejected(registration, tmp_path):
    project, root, path, config = registration
    config['storage_root'] = str(root/'unmounted')
    path.write_text(json.dumps(config), encoding='utf-8')
    with pytest.raises(ValueError, match='storage_root is not an available directory'):
        load_storage(project)
    config['storage_root'] = str(root)
    path.write_text(json.dumps(config), encoding='utf-8')
    (root/'result').symlink_to(tmp_path, target_is_directory=True)
    with pytest.raises(ValueError, match='results_dir: .* resolves outside registered directory'):
        load_storage(project)


def test_default_descendants_reject_redirected_or_unusable_paths(registration):
    project, root, _, _ = registration
    results = load_storage(project)['results_dir']
    results.mkdir(parents=True)
    # A sibling category is outside the selected result directory, even on the same disk.
    (results/'workbench').symlink_to(root, target_is_directory=True)
    with pytest.raises(ValueError, match='outside registered directory'):
        storage_subdirectory(results, 'workbench', 'case')
    (results/'file').write_text('occupied')
    (results/'dangling').symlink_to(results/'absent', target_is_directory=True)
    for invalid in ('file', 'dangling'):
        with pytest.raises(ValueError, match='not an available directory'):
            storage_subdirectory(results, invalid, 'case')
    assert storage_subdirectory(results, 'analysis', 'new') == results/'analysis/new'
    assert not (results/'analysis').exists()


def test_duplicate_storage_keys_are_rejected(registration):
    project, _, path, config = registration
    path.write_text('{"storage_root": "duplicate", ' + json.dumps(config)[1:], encoding='utf-8')
    with pytest.raises(ValueError, match='Duplicate JSON key: storage_root'):
        load_storage(project)
