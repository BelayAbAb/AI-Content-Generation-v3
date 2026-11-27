"""Validation for the web studio's storyboard production contract."""
from __future__ import annotations

from jsonschema import Draft202012Validator

SCHEMA = {
    "$schema": "https://json-schema.org/draft/2020-12/schema",
    "type": "object",
    "required": ["project", "creative_direction", "languages", "characters", "scenes", "shots", "timeline", "quality", "approvals"],
    "properties": {
        "project": {"type": "object", "required": ["title", "target_audience", "genre", "duration_seconds"], "properties": {
            "title": {"type": "string", "minLength": 1}, "target_audience": {"type": "string", "minLength": 1},
            "genre": {"type": "string", "minLength": 1}, "duration_seconds": {"type": "number", "exclusiveMinimum": 0}}},
        "creative_direction": {"type": "object", "required": ["theme", "style", "tone"], "properties": {
            "theme": {"type": "string", "minLength": 1}, "style": {"type": "string", "minLength": 1}, "tone": {"type": "string", "minLength": 1}}},
        "languages": {"type": "array", "minItems": 1},
        "characters": {"type": "array"}, "scenes": {"type": "array", "minItems": 1},
        "shots": {"type": "array", "minItems": 1, "items": {"type": "object", "required": ["shot_id", "scene_id", "duration_seconds", "characters"]}},
        "timeline": {"type": "object", "required": ["mode"]}, "quality": {"type": "object"}, "approvals": {"type": "array"}
    }
}


def validate_contract(contract: dict) -> list[str]:
    """Return deterministic, human-readable contract errors; empty means valid."""
    if not isinstance(contract, dict):
        return ["Storyboard contract must be a JSON object."]
    errors = [f"{e.json_path or '$'}: {e.message}" for e in Draft202012Validator(SCHEMA).iter_errors(contract)]
    scenes = {x.get("scene_id") for x in contract.get("scenes", []) if isinstance(x, dict)}
    characters = {x.get("character_id") for x in contract.get("characters", []) if isinstance(x, dict)}
    seen: set[str] = set()
    cursor = 0.0
    shots = contract.get("shots", [])
    for index, shot in enumerate(shots):
        if not isinstance(shot, dict):
            errors.append(f"shots[{index}]: each shot must be an object")
            continue
        sid = str(shot.get("shot_id", f"shots[{index}]"))
        if sid in seen:
            errors.append(f"{sid}: duplicate shot_id")
        seen.add(sid)
        if shot.get("scene_id") not in scenes:
            errors.append(f"{sid}: unknown scene_id {shot.get('scene_id')!r}")
        duration = shot.get("duration_seconds", 0)
        try:
            duration = float(duration)
            if duration <= 0:
                errors.append(f"{sid}: duration_seconds must be positive")
            cursor += max(duration, 0)
        except (TypeError, ValueError):
            errors.append(f"{sid}: duration_seconds must be numeric")
        for cid in shot.get("characters", []):
            if cid not in characters:
                errors.append(f"{sid}: unknown character_id {cid!r}")
    target = contract.get("project", {}).get("duration_seconds")
    if isinstance(target, (int, float)) and target > 0 and shots and cursor > target * 1.15:
        errors.append(f"Total shot duration ({cursor:g}s) exceeds project duration ({target:g}s) by more than 15%.")
    timeline = contract.get("timeline", {})
    if timeline.get("mode") not in ("sequential", "explicit"):
        errors.append("timeline.mode must be 'sequential' or 'explicit'.")
    return errors
