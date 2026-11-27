from __future__ import annotations
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "pipeline"))


def test_storyboard_has_consistent_sequential_timeline():
    from common import load_story
    story = load_story()
    total = sum(float(s["duration_seconds"]) for s in story["shots"])
    assert story["timeline"]["mode"] == "sequential"
    assert story["timeline"]["total_duration_seconds"] == total
    assert story["timeline"]["allow_gaps"] is False
    assert story["timeline"]["allow_overlaps"] is False


def test_storyboard_rejects_unknown_character_reference(tmp_path, monkeypatch):
    import common
    story = json.loads((ROOT / "storyboard.json").read_text(encoding="utf-8"))
    story["shots"][0]["characters"] = ["missing-character"]
    story_file = tmp_path / "storyboard.json"
    story_file.write_text(json.dumps(story), encoding="utf-8")
    monkeypatch.setattr(common, "STORY", story_file)
    with __import__("pytest").raises(ValueError, match="unknown character_id"):
        common.load_story()


def test_storyboard_rejects_timeline_duration_mismatch(tmp_path, monkeypatch):
    import common
    story = json.loads((ROOT / "storyboard.json").read_text(encoding="utf-8"))
    story["timeline"]["total_duration_seconds"] = 999
    story_file = tmp_path / "storyboard.json"
    story_file.write_text(json.dumps(story), encoding="utf-8")
    monkeypatch.setattr(common, "STORY", story_file)
    with __import__("pytest").raises(ValueError, match="does not match"):
        common.load_story()


def test_force_regenerate_bypasses_cache(tmp_path, monkeypatch):
    import common
    monkeypatch.setattr(common, "CACHE", tmp_path)
    cache_file = tmp_path / "keyframes" / "abc.json"
    cache_file.parent.mkdir(parents=True)
    output_file = tmp_path / "sample.png"
    output_file.write_bytes(b"demo")
    cache_file.write_text(json.dumps({"outputs": ["sample.png"], "metadata": {}}))
    monkeypatch.setattr(common, "ROOT", tmp_path)
    monkeypatch.delenv("FORCE_REGENERATE", raising=False)
    assert common.cached("keyframes", "abc") is not None
    monkeypatch.setenv("FORCE_REGENERATE", "1")
    assert common.cached("keyframes", "abc") is None


def test_web_storyboard_contract_rejects_unknown_scene():
    from app.contracts import validate_contract
    contract = {
        "project": {"title": "Test", "target_audience": "Family", "genre": "Drama", "duration_seconds": 60},
        "creative_direction": {"theme": "Hope", "style": "Cinematic", "tone": "Warm"},
        "languages": ["en"], "characters": [], "scenes": [{"scene_id": "SCENE-001"}],
        "shots": [{"shot_id": "SHOT-001", "scene_id": "MISSING", "duration_seconds": 60, "characters": []}],
        "timeline": {"mode": "sequential"}, "quality": {}, "approvals": []
    }
    assert any("unknown scene_id" in e for e in validate_contract(contract))


def test_database_setup_preserves_existing_provider_settings(tmp_path, monkeypatch):
    import app.setup_database as setup
    env_file = tmp_path / ".env"
    env_file.write_text("GEMINI_API_KEY=keep-this-value\nPGPORT=5433\n", encoding="utf-8")
    monkeypatch.setattr(setup, "ENV_FILE", env_file)
    cfg = setup.load_database_settings()
    setup.persist_database_settings(cfg)
    result = env_file.read_text(encoding="utf-8")
    assert "GEMINI_API_KEY=keep-this-value" in result
    assert "PGPORT=5433" in result
    assert "DATABASE_URL=" in result


def test_cli_validate_only_runs_without_provider_credentials():
    import subprocess
    result = subprocess.run([sys.executable, str(ROOT / "pipeline" / "run.py"), "--validate-only"],
                            cwd=ROOT, capture_output=True, text=True, check=True)
    assert "VALID STORYBOARD" in result.stdout
    assert "8 shots" in result.stdout
