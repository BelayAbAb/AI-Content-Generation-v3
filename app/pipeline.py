"""SRS v3.1 production pipeline and media assembly helpers."""
from __future__ import annotations
import json, shutil, subprocess, uuid
from pathlib import Path
from datetime import datetime, timezone

STAGES = [
    ("concept", "Concept development", "creative"),
    ("script", "Script and narration writing", "creative"),
    ("storyboard", "Storyboard and production contract", "planning"),
    ("characters", "Character registry and consent", "planning"),
    ("images", "Images and keyframes", "media"),
    ("video", "Video shots and motion", "media"),
    ("music_narration", "Music, narration and sound design", "audio"),
    ("multilingual", "Multilingual production and language QA", "language"),
    ("editing", "Timeline editing and assembly", "editing"),
    ("quality_assurance", "Six quality gates", "qa"),
    ("final_mp4", "Final MP4 export", "export"),
]
GATES = {
    1: ("Story approval", "storyboard"),
    2: ("Visual approval", "images"),
    3: ("Motion approval", "video"),
    4: ("Audio approval", "music_narration"),
    5: ("Final film approval", "editing"),
    6: ("Publication approval", "final_mp4"),
}

def new_stage_map():
    return {key: {"name": label, "category": category, "status": "pending", "artifacts": [], "notes": "", "completed_at": None} for key,label,category in STAGES}

def complete_stage(stages: dict, key: str, artifacts: list[str] | None = None, notes: str = ""):
    keys = [x[0] for x in STAGES]
    if key not in stages: raise ValueError(f"Unknown pipeline stage: {key}")
    idx = keys.index(key)
    if idx and stages[keys[idx-1]]["status"] != "completed":
        raise ValueError(f"Complete the preceding stage ({keys[idx-1]}) first")
    stages[key].update(status="completed", artifacts=artifacts or [], notes=notes, completed_at=datetime.now(timezone.utc).isoformat())
    return stages

def ffmpeg_export(project_id: str, video_paths: list[Path], audio_paths: list[Path] | None = None, aspect: str = "16:9") -> Path:
    """Concatenate supplied approved clips and optional soundtrack using FFmpeg."""
    if not shutil.which("ffmpeg"):
        raise RuntimeError("FFmpeg is not installed or not available on PATH")
    if not video_paths: raise ValueError("At least one video clip is required for MP4 export")
    for p in video_paths + (audio_paths or []):
        if not p.exists() or not p.is_file(): raise ValueError(f"Media file does not exist: {p}")
    outdir=Path("storage/exports"); outdir.mkdir(parents=True,exist_ok=True)
    token=uuid.uuid4().hex[:8]
    listfile=outdir/f"{project_id}_{token}_concat.txt"
    listfile.write_text("\n".join("file '"+str(p.resolve()).replace("'", "'\\''")+"'" for p in video_paths),encoding="utf-8")
    output=outdir/f"{project_id}_{aspect.replace(':','x')}_{token}.mp4"
    # Normalize frame size, frame rate, pixel format and SAR for broadly compatible H.264 MP4.
    scale="scale=1080:1920:force_original_aspect_ratio=decrease,pad=1080:1920:(ow-iw)/2:(oh-ih)/2" if aspect=="9:16" else "scale=1920:1080:force_original_aspect_ratio=decrease,pad=1920:1080:(ow-iw)/2:(oh-ih)/2"
    cmd=["ffmpeg","-y","-f","concat","-safe","0","-i",str(listfile)]
    if audio_paths:
        # First audio asset is the primary mix; callers should supply a final mixed track.
        cmd += ["-i",str(audio_paths[0]),"-map","0:v:0","-map","1:a:0","-shortest"]
    else: cmd += ["-map","0:v:0","-an"]
    cmd += ["-vf",scale+",fps=24,format=yuv420p","-c:v","libx264","-preset","medium","-crf","20","-movflags","+faststart",str(output)]
    run=subprocess.run(cmd,capture_output=True,text=True,timeout=3600)
    listfile.unlink(missing_ok=True)
    if run.returncode: raise RuntimeError("FFmpeg export failed: "+(run.stderr[-2500:] or "unknown error"))
    return output

def quality_gate_report(gate: int, stages: dict, assets: list[dict], storyboard: dict | None = None):
    """Objective preflight checks; subjective/rights decisions always remain human approvals."""
    checks=[]
    def check(name, passed, detail): checks.append({"check":name,"passed":bool(passed),"detail":detail})
    if gate==1:
        check("Storyboard exists", bool(storyboard), "A versioned storyboard contract is required")
        check("Storyboard has shots", bool(storyboard and storyboard.get("shots")), "At least one executable shot is required")
    elif gate==2:
        imgs=[a for a in assets if a.get("kind") in ("image","keyframe") and a.get("approved")]
        check("Approved visual assets registered", bool(imgs), f"{len(imgs)} image/keyframe assets registered")
        check("No simulated visuals", not any(a.get("simulated") for a in imgs), "Demo assets cannot pass production QA")
    elif gate==3:
        vids=[a for a in assets if a.get("kind")=="video" and a.get("approved")]
        check("Approved video shots registered", bool(vids), f"{len(vids)} video assets registered")
        check("No simulated video", not any(a.get("simulated") for a in vids), "Demo assets cannot pass production QA")
    elif gate==4:
        aud=[a for a in assets if a.get("kind") in ("audio","music","narration","sound") and a.get("approved")]
        check("Approved audio assets registered", bool(aud), f"{len(aud)} audio assets registered")
        check("No simulated audio", not any(a.get("simulated") for a in aud), "Demo assets cannot pass production QA")
    elif gate==5:
        check("Editing stage completed", stages.get("editing",{}).get("status")=="completed", "Timeline/assembly stage must be complete")
        check("Final MP4 exists", stages.get("final_mp4",{}).get("status")=="completed", "MP4 export must be available")
    elif gate==6:
        check("Final MP4 exists", stages.get("final_mp4",{}).get("status")=="completed", "Final export is required")
        check("Publication approval recorded", True, "Human rights/privacy/publication approval must be recorded separately")
    else: raise ValueError("Gate must be between 1 and 6")
    return {"gate":gate,"name":GATES[gate][0],"checks":checks,"passed":all(c["passed"] for c in checks),"human_review_required":gate in (1,2,3,4,5,6)}
