from backend.release_check import candidate


def test_only_newer_published_setup_in_selected_channel():
    asset = dict(name='CentralIAStudio-Setup-0.9.0-x64.exe', state='uploaded', size=123)
    row = dict(tag_name='v0.9.0', prerelease=True, assets=[asset])
    assert candidate([row], '0.8.0', False) is None
    assert candidate([row], '0.9.0', True) is None
    assert candidate([row], '0.10.0', True) is None
    assert candidate([dict(row, draft=True)], '0.8.0', True) is None
    assert candidate([dict(row, tag_name='v0.9.0/other')], '0.8.0', True) is None
    assert candidate([row], '0.8.0', True)['size'] == 123
