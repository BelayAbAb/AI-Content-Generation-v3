import uuid,json
from pathlib import Path
from datetime import datetime,timezone
from app.models import AuditEvent,CostRecord,Failure
from app.providers import ModelGateway
def audit(db,actor,action,target,payload=None):
 db.add(AuditEvent(actor=actor,action=action,target=target,payload=payload or {})); db.commit()
def build_storyboard(project,b):
 n=max(2,min(8,round(b["duration_seconds"]/20))); per=b["duration_seconds"]/n
 scenes=[];shots=[]
 for i in range(n):
  sc=f"SCENE-{i+1:03d}"; sh=f"SHOT-{i+1:03d}"
  scenes.append({"scene_id":sc,"title":f"Scene {i+1}","position":i+1,"description":b["concept"]})
  shots.append({"shot_id":sh,"scene_id":sc,"duration_seconds":round(per,2),"visual":{"prompt":f"{b['style']} cinematic scene: {b['concept']}","camera":"medium shot","lighting":"motivated cinematic lighting"},"motion":{"prompt":"Natural coherent movement","camera_movement":"slow dolly","motion_strength":.35},"characters":[],"audio":{"dialogue":"","narration":"","sound_effects":[],"music_cue":"Original score; verify rights"},"generation":{"status":"pending","provider":None,"model":None,"seed":None,"parameters":{}},"quality":{"threshold":.75,"status":"pending"},"assets":[]})
 return {"schema_version":"1.0","project":{"title":project.title,"target_audience":b["audience"],"genre":b["genre"],"duration_seconds":b["duration_seconds"]},"creative_direction":{"theme":b["concept"],"style":b["style"],"tone":b["tone"]},"languages":b["languages"],"characters":[],"scenes":scenes,"shots":shots,"audio":{"music_direction":"Original score with verified rights"},"timeline":{"mode":"sequential","frame_rate":24,"resolution":"1920x1080","total_duration_seconds":b["duration_seconds"]},"quality":{"visual_threshold":.75,"audio_threshold":.75,"continuity_required":True},"model_policy":{"default":"Balanced","unverified_licence_allowed":False},"production_status":"planning","approvals":[],"version_history":[]}
async def execute_job(db,job):
 job.status="running";db.commit()
 try:
  result=await ModelGateway().generate("text" if job.stage in ("story","script","text") else job.stage,job.payload.get("prompt",""),job.payload.get("params",{}))
  job.result=result;job.status="succeeded"
  db.add(CostRecord(project_id=job.project_id,stage=job.stage,provider=result.get("provider","demo"),actual_usd=result.get("cost_usd",0)))
 except Exception as e:
  job.status="failed";job.error=str(e)
  db.add(Failure(project_id=job.project_id,job_id=job.id,stage=job.stage,error_code="PROVIDER_ERROR",message=str(e)))
 db.commit()
def export_manifest(project,sb,assets):
 Path("storage/exports").mkdir(parents=True,exist_ok=True)
 name=f"{project.id}_manifest.json";path=Path("storage/exports")/name
 path.write_text(json.dumps({"project":project.title,"storyboard":sb.contract,"assets":[{"kind":a.kind,"uri":a.uri,"simulated":a.simulated} for a in assets]},indent=2),encoding="utf-8")
 return path
