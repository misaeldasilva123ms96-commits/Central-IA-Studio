"""Preflight diagnostics are explicitly distinct from generation benchmarks."""
import json
from pathlib import Path
import subprocess
import sys
import pytest
from backend.media_diagnostics import preflight

def test_preflight_never_claims_inference_or_hardware_certification(tmp_path):
    report=preflight(tmp_path)
    assert report['phase']=='preflight'
    assert report['inference_validated'] is False
    assert report['hardware']['hardware_certified'] is False
    assert report['engine'] is None and report['can_generate'] is False
    assert report['models'][0]['total_bytes']==4725021654
    assert report['models'][0]['installed'] is False
    assert report['profiles']['qualidade']['automatic_recommendation'] is False
    json.dumps(report,allow_nan=False)

def test_engine_execution_requires_explicit_permission(tmp_path):
    with pytest.raises(ValueError,match='autoriz'):
        preflight(tmp_path,executable=sys.executable)

def test_public_cli_preflight_does_not_start_server_or_create_database(tmp_path):
    root=Path(__file__).resolve().parents[1]
    data=tmp_path/'dados com espaços e acentuação'
    result=subprocess.run([sys.executable,str(root/'run.py'),'--media-diagnostic','--no-browser','--data-dir',str(data)],
                          cwd=root,capture_output=True,text=True,encoding='utf-8',timeout=30)
    assert result.returncode==0,result.stderr
    report=json.loads(result.stdout)
    assert report['can_generate'] is False
    assert report['build']['distribution']=='source'
    assert not data.exists()
