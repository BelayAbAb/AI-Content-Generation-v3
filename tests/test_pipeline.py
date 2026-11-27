import pytest
from app.pipeline import new_stage_map, complete_stage, quality_gate_report

def test_pipeline_has_full_production_lifecycle():
    stages=new_stage_map()
    assert list(stages)==['concept','script','storyboard','characters','images','video','music_narration','multilingual','editing','quality_assurance','final_mp4']

def test_stage_order_is_enforced():
    stages=new_stage_map()
    with pytest.raises(ValueError): complete_stage(stages,'video')
    complete_stage(stages,'concept')
    complete_stage(stages,'script')
    assert stages['script']['status']=='completed'

def test_visual_gate_rejects_demo_or_unapproved_assets():
    stages=new_stage_map()
    report=quality_gate_report(2,stages,[{'kind':'image','simulated':True,'approved':True}])
    assert report['passed'] is False
    report=quality_gate_report(2,stages,[{'kind':'image','simulated':False,'approved':False}])
    assert report['passed'] is False
    report=quality_gate_report(2,stages,[{'kind':'image','simulated':False,'approved':True}])
    assert report['passed'] is True
