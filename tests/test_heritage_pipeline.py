from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'pipeline'))
from common import load_story

def test_storyboard_contract_validates():
    story=load_story()
    assert 8 <= len(story['shots']) <= 12
    total=sum(float(s['duration_seconds']) for s in story['shots'])
    assert 60 <= total <= 90

def test_every_shot_has_production_contract():
    story=load_story()
    for shot in story['shots']:
        for field in ('shot_id','purpose','visual_prompt','motion_prompt','narration','subtitle_en','music_cue','seed'):
            assert shot.get(field) not in (None,'')

def test_narration_and_subtitle_are_present_in_selected_languages():
    story=load_story()
    assert story['narration']['language_code'] == 'am-ET'
    assert all(shot['narration'] and shot['subtitle_en'] for shot in story['shots'])
