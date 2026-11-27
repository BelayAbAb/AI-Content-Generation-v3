import secrets,hashlib,uuid,copy
from pathlib import Path
from fastapi import FastAPI,Depends,HTTPException,BackgroundTasks,UploadFile,File,Body
from fastapi.responses import HTMLResponse,FileResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session
from sqlalchemy import desc
from app.database import Base,engine,get_db,SessionLocal
from app.config import settings
from app.models import *
from app.schemas import *
from app.contracts import validate_contract
from app.services import audit,build_storyboard,execute_job,export_manifest
from app.providers import ModelGateway
Base.metadata.create_all(engine)
APP_ROOT = Path(__file__).resolve().parent.parent
WEB_DIST = APP_ROOT / "web" / "dist"
Path("storage/assets").mkdir(parents=True,exist_ok=True)
Path("storage/exports").mkdir(parents=True,exist_ok=True)
app=FastAPI(title="AI Film Studio",version="1.0.0",description="SRS v3.1 implementation baseline")
app.mount("/assets",StaticFiles(directory="storage/assets"),name="assets")
# Serve the compiled Vite frontend in production. The source workspace remains
# available at /ui for diagnostics and backward compatibility.
if WEB_DIST.exists() and (WEB_DIST / "assets").exists():
 app.mount("/ui/assets",StaticFiles(directory=str(WEB_DIST / "assets")),name="ui-assets")
else:
 app.mount("/ui",StaticFiles(directory=str(APP_ROOT / "web")),name="ui")
@app.middleware("http")
async def auth(req,call_next):
 if settings.app_api_key and req.url.path.startswith("/api/"):
  tok=req.headers.get("Authorization","").removeprefix("Bearer ").strip()
  if not secrets.compare_digest(tok,settings.app_api_key):
   from starlette.responses import JSONResponse
   return JSONResponse({"error":{"code":"UNAUTHORIZED","message":"Bearer token required"}},401)
 return await call_next(req)
@app.get("/",response_class=HTMLResponse)
def home():
 index = WEB_DIST / "index.html"
 if index.is_file():
  return HTMLResponse(index.read_text(encoding="utf-8"))
 # Source-mode fallback; the Windows launcher builds the production bundle first.
 fallback = '<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>AI Film Studio</title><link rel="stylesheet" href="/ui/styles.css"></head><body><div id="root"></div><script defer src="/ui/app.js"></script></body></html>'
 return HTMLResponse(fallback)
@app.get("/api/v1/health")
def health():return {"status":"ok","mode":settings.ai_mode}
@app.post("/api/v1/projects")
def create_project(x:ProjectCreate,db:Session=Depends(get_db)):
 p=Project(**x.model_dump());db.add(p);db.commit();db.refresh(p);audit(db,"user","project.created",p.id,{"title":p.title});return project_payload(p)
@app.get("/api/v1/projects")
def projects(db:Session=Depends(get_db)):return [project_payload(p) for p in db.query(Project).order_by(desc(Project.created_at)).all()]
@app.get("/api/v1/projects/{pid}")
def project(pid:str,db:Session=Depends(get_db)):
 p=db.get(Project,pid)
 if not p:raise HTTPException(404,"Project not found")
 return {"project":p,"storyboards":db.query(Storyboard).filter_by(project_id=pid).all(),"jobs":db.query(Job).filter_by(project_id=pid).all(),"assets":db.query(Asset).filter_by(project_id=pid).all()}
@app.put("/api/v1/projects/{pid}/configuration")
def save_project_configuration(pid: str, payload: dict = Body(default={}), db: Session = Depends(get_db)):
 p=db.get(Project,pid)
 if not p: raise HTTPException(404,"Project not found")
 brief=dict(p.creative_brief or {})
 brief.update(payload)
 p.creative_brief=brief
 db.commit()
 audit(db,"user","project.configuration.updated",pid,payload)
 return {"project_id":pid,"configuration":brief}

@app.post("/api/v1/projects/{pid}/develop")
async def develop(pid:str,x:StoryRequest,db:Session=Depends(get_db)):
 p=db.get(Project,pid)
 if not p:raise HTTPException(404,"Project not found")
 p.creative_brief=x.model_dump()
 if settings.ai_mode=="live":
  try:
   out=await ModelGateway().generate("text",f"Write a director's creative brief for: {x.model_dump()}")
   p.creative_brief["ai_development"]=out["text"]
  except Exception as e:p.creative_brief["provider_error"]=str(e)
 p.status="creative_review";db.commit();audit(db,"director_agent","brief.created",pid,p.creative_brief)
 return {"creative_brief":p.creative_brief,"approval_required":True}
@app.post("/api/v1/projects/{pid}/approve-direction")
def approve_direction(pid:str,db:Session=Depends(get_db)):
 p=db.get(Project,pid)
 if not p:raise HTTPException(404,"Project not found")
 p.approved_direction=True;p.status="planning";db.commit();audit(db,"user","direction.approved",pid);return {"approved":True}
@app.post("/api/v1/projects/{pid}/storyboards")
def create_storyboard(pid:str,db:Session=Depends(get_db)):
 p=db.get(Project,pid)
 if not p:raise HTTPException(404,"Project not found")
 if not p.creative_brief:raise HTTPException(409,"Create creative brief first")
 if not p.approved_direction:raise HTTPException(409,"Approve creative direction first")
 c=build_storyboard(p,p.creative_brief);errs=validate_contract(c)
 if errs:raise HTTPException(422,detail=errs)
 v=db.query(Storyboard).filter_by(project_id=pid).count()+1
 s=Storyboard(project_id=pid,version=v,contract=c);db.add(s);db.commit();db.refresh(s);audit(db,"storyboard_agent","storyboard.created",s.id,{"version":v});return s
@app.post("/api/v1/storyboards/{sid}/validate")
def validate(sid:str,db:Session=Depends(get_db)):
 s=db.get(Storyboard,sid)
 if not s:raise HTTPException(404,"Storyboard not found")
 e=validate_contract(s.contract);return {"valid":not e,"errors":e,"shot_count":len(s.contract["shots"])}
@app.get("/api/v1/storyboards/{sid}/versions")
def versions(sid:str,db:Session=Depends(get_db)):
 s=db.get(Storyboard,sid)
 if not s:raise HTTPException(404,"Storyboard not found")
 return db.query(Storyboard).filter_by(project_id=s.project_id).order_by(Storyboard.version).all()
@app.post("/api/v1/storyboards/{sid}/rollback/{version}")
def rollback(sid:str,version:int,db:Session=Depends(get_db)):
 s=db.get(Storyboard,sid)
 if not s:raise HTTPException(404,"Storyboard not found")
 old=db.query(Storyboard).filter_by(project_id=s.project_id,version=version).first()
 if not old:raise HTTPException(404,"Version not found")
 n=Storyboard(project_id=s.project_id,version=db.query(Storyboard).filter_by(project_id=s.project_id).count()+1,contract=old.contract);db.add(n);db.commit();db.refresh(n);audit(db,"user","storyboard.rollback",n.id,{"source_version":version});return n
@app.post("/api/v1/jobs")
async def create_job(x:JobCreate,bg:BackgroundTasks,db:Session=Depends(get_db)):
 p=db.get(Project,x.project_id)
 if not p:raise HTTPException(404,"Project not found")
 if x.idempotency_key:
  old=db.query(Job).filter_by(idempotency_key=x.idempotency_key).first()
  if old:return old
 estimate=float(x.payload.get("estimated_cost_usd",0))
 if p.spent_usd+estimate>p.budget_usd:raise HTTPException(402,"Budget would be exceeded")
 j=Job(project_id=x.project_id,stage=x.stage,payload={**x.payload,"policy":x.policy},idempotency_key=x.idempotency_key);db.add(j);db.commit();db.refresh(j);bg.add_task(run_background,j.id);return j
async def run_background(jid):
 db=SessionLocal()
 try:
  j=db.get(Job,jid)
  if j and j.status=="queued":await execute_job(db,j)
 finally:db.close()
@app.get("/api/v1/jobs/{jid}")
def get_job(jid:str,db:Session=Depends(get_db)):
 j=db.get(Job,jid)
 if not j:raise HTTPException(404,"Job not found")
 return j
@app.post("/api/v1/jobs/{jid}/cancel")
def cancel(jid:str,db:Session=Depends(get_db)):
 j=db.get(Job,jid)
 if not j:raise HTTPException(404,"Job not found")
 if j.status=="queued":j.status="cancelled";db.commit()
 return j
@app.get("/api/v1/models")
def models(db:Session=Depends(get_db)):return db.query(ModelEntry).all()
@app.get("/api/v1/models/route")
def route(task:str,policy:str="Balanced",db:Session=Depends(get_db)):return ModelGateway().route(db.query(ModelEntry).all(),task,policy)
@app.post("/api/v1/approvals")
def approval(x:ApprovalCreate,db:Session=Depends(get_db)):
 if x.decision not in ("approved","rejected","needs_revision"):raise HTTPException(422,"Invalid decision")
 if not db.get(Project,x.project_id):raise HTTPException(404,"Project not found")
 a=Approval(**x.model_dump());db.add(a);db.commit();audit(db,x.reviewer,"approval.recorded",x.project_id,x.model_dump());return a
@app.get("/api/v1/approvals/{pid}")
def approvals(pid:str,db:Session=Depends(get_db)):return db.query(Approval).filter_by(project_id=pid).order_by(Approval.gate).all()
@app.post("/api/v1/characters")
def character(project_id:str,name:str,identity:str,consent_recorded:bool=False,consent_scope:str="",db:Session=Depends(get_db)):
 if not db.get(Project,project_id):raise HTTPException(404,"Project not found")
 c=Character(project_id=project_id,name=name,identity={"description":identity},consent_recorded=consent_recorded,consent_scope=consent_scope);db.add(c);db.commit();return c
@app.get("/api/v1/characters/{pid}")
def characters(pid:str,db:Session=Depends(get_db)):return db.query(Character).filter_by(project_id=pid).all()
@app.post("/api/v1/languages")
def language(project_id:str,language:str,status:str="supported",db:Session=Depends(get_db)):
 if status not in ("supported","tested","approved"):raise HTTPException(422,"Use supported, tested or approved")
 x=LanguageVersion(project_id=project_id,language=language,status=status);db.add(x);db.commit();return x
@app.get("/api/v1/languages/{pid}")
def languages(pid:str,db:Session=Depends(get_db)):return db.query(LanguageVersion).filter_by(project_id=pid).all()
@app.post("/api/v1/assets/upload")
async def upload(project_id:str,kind:str,file:UploadFile=File(...),db:Session=Depends(get_db)):
 if not db.get(Project,project_id):raise HTTPException(404,"Project not found")
 content=await file.read(100*1024*1024+1)
 if len(content)>100*1024*1024:raise HTTPException(413,"File exceeds 100 MB")
 digest=hashlib.sha256(content).hexdigest();name=uuid.uuid4().hex+Path(file.filename or "upload.bin").suffix[:10]
 (Path("storage/assets")/name).write_bytes(content)
 a=Asset(project_id=project_id,kind=kind,uri="/assets/"+name,sha256=digest,metadata_json={"filename":file.filename,"bytes":len(content)});db.add(a);db.commit();return a
@app.get("/api/v1/assets/{pid}")
def assets(pid:str,db:Session=Depends(get_db)):return db.query(Asset).filter_by(project_id=pid).all()
@app.get("/api/v1/costs/{pid}")
def costs(pid:str,db:Session=Depends(get_db)):
 r=db.query(CostRecord).filter_by(project_id=pid).all();return {"records":r,"actual_usd":sum(x.actual_usd for x in r),"estimated_usd":sum(x.estimated_usd for x in r)}
@app.get("/api/v1/failures")
def failures(project_id:str|None=None,db:Session=Depends(get_db)):
 q=db.query(Failure)
 if project_id:q=q.filter_by(project_id=project_id)
 return q.order_by(desc(Failure.id)).limit(200).all()
@app.get("/api/v1/audit")
def audit_events(db:Session=Depends(get_db)):return db.query(AuditEvent).order_by(desc(AuditEvent.created_at)).limit(500).all()
@app.post("/api/v1/exports/{pid}")
def export(pid:str,db:Session=Depends(get_db)):
 p=db.get(Project,pid)
 if not p:raise HTTPException(404,"Project not found")
 s=db.query(Storyboard).filter_by(project_id=pid).order_by(desc(Storyboard.version)).first()
 if not s:raise HTTPException(409,"Create storyboard first")
 path=export_manifest(p,s,db.query(Asset).filter_by(project_id=pid).all());return {"download_url":"/api/v1/downloads/"+path.name,"note":"JSON manifest only. MP4 assembly needs real approved source media and timeline renderer."}
@app.get("/api/v1/downloads/{filename}")
def download(filename:str):
 p=Path("storage/exports")/filename
 if not p.exists() or p.parent.resolve()!=Path("storage/exports").resolve():raise HTTPException(404,"Not found")
 return FileResponse(p,filename=filename)
@app.get("/api/v1/gates")
def gates():return [{"gate":i,"name":n} for i,n in enumerate(["Story approval","Visual approval","Motion approval","Audio approval","Final film approval","Publication approval"],1)]

# SRS v3.1 end-to-end production workflow (tracked, approval-gated).
from fastapi import Body
from datetime import datetime, timezone
from app.models import PipelineRun
from app.pipeline import STAGES as PIPELINE_STAGES, GATES as PIPELINE_GATES, new_stage_map, complete_stage, ffmpeg_export, quality_gate_report

@app.post("/api/v1/projects/{pid}/pipeline")
def start_pipeline(pid: str, payload: dict = Body(default={}), db: Session = Depends(get_db)):
 p=db.get(Project,pid)
 if not p: raise HTTPException(404,"Project not found")
 stages=new_stage_map()
 concept=str(payload.get("concept") or p.description or p.title).strip()
 if not concept: raise HTTPException(422,"A creative concept is required")
 stages["concept"].update(status="completed",notes=concept,completed_at=datetime.now(timezone.utc).isoformat())
 run=PipelineRun(project_id=pid,status="active",current_stage="script",stages=stages,gate_status={str(i):"pending" for i in range(1,7)})
 db.add(run);db.commit();db.refresh(run)
 audit(db,"workflow_engine","pipeline.started",run.id,{"project_id":pid,"stages":[x[0] for x in PIPELINE_STAGES]})
 return {"pipeline":pipeline_payload(run),"workflow":[{"id":k,"name":v["name"],"status":v["status"]} for k,v in stages.items()],"quality_gates":[{"gate":i,"name":v[0],"status":"pending"} for i,v in PIPELINE_GATES.items()]}

@app.get("/api/v1/projects/{pid}/pipeline")
def get_pipeline(pid: str, db: Session = Depends(get_db)):
 runs=db.query(PipelineRun).filter_by(project_id=pid).order_by(desc(PipelineRun.created_at)).all()
 if not runs: raise HTTPException(404,"No pipeline has been started for this project")
 return [pipeline_payload(x) for x in runs]

@app.post("/api/v1/pipeline/{run_id}/stages/{stage_id}/complete")
def finish_pipeline_stage(run_id: str, stage_id: str, payload: dict = Body(default={}), db: Session = Depends(get_db)):
 run=db.get(PipelineRun,run_id)
 if not run: raise HTTPException(404,"Pipeline not found")
 try:
  updated_stages=copy.deepcopy(run.stages)
  complete_stage(updated_stages,stage_id,payload.get("artifacts",[]),str(payload.get("notes","")))
  run.stages=updated_stages
 except ValueError as e: raise HTTPException(409,str(e))
 keys=[x[0] for x in PIPELINE_STAGES]
 idx=keys.index(stage_id)
 run.current_stage=keys[idx+1] if idx+1<len(keys) else "completed"
 if stage_id=="final_mp4": run.status="completed"
 run.updated_at=datetime.now(timezone.utc)
 db.commit();audit(db,"workflow_engine","pipeline.stage_completed",run.id,{"stage":stage_id,"artifacts":payload.get("artifacts",[])})
 return pipeline_payload(run)

@app.post("/api/v1/pipeline/{run_id}/gates/{gate}/evaluate")
def evaluate_pipeline_gate(run_id: str, gate: int, db: Session = Depends(get_db)):
 run=db.get(PipelineRun,run_id)
 if not run: raise HTTPException(404,"Pipeline not found")
 p=db.get(Project,run.project_id)
 sb=db.query(Storyboard).filter_by(project_id=p.id).order_by(desc(Storyboard.version)).first()
 assets=db.query(Asset).filter_by(project_id=p.id).all()
 report=quality_gate_report(gate,run.stages,[{"kind":a.kind,"simulated":a.simulated,"approved":a.approved,"uri":a.uri} for a in assets],sb.contract if sb else None)
 updated_gates=dict(run.gate_status);updated_gates[str(gate)]="passed" if report["passed"] else "failed";run.gate_status=updated_gates
 run.updated_at=datetime.now(timezone.utc);db.commit()
 audit(db,"quality_agent","quality_gate.evaluated",run.id,report)
 return report

@app.post("/api/v1/pipeline/{run_id}/gates/{gate}/approve")
def approve_pipeline_gate(run_id: str, gate: int, payload: dict = Body(default={}), db: Session = Depends(get_db)):
 run=db.get(PipelineRun,run_id)
 if not run: raise HTTPException(404,"Pipeline not found")
 if gate not in PIPELINE_GATES: raise HTTPException(422,"Gate must be between 1 and 6")
 if run.gate_status.get(str(gate))!="passed": raise HTTPException(409,"Evaluate and pass the objective gate checks before human approval")
 reviewer=str(payload.get("reviewer") or "").strip()
 if not reviewer: raise HTTPException(422,"Reviewer identity is required")
 decision=str(payload.get("decision") or "approved")
 if decision not in ("approved","rejected","needs_revision"): raise HTTPException(422,"Invalid decision")
 a=Approval(project_id=run.project_id,target_type="pipeline_gate",target_id=run.id,gate=gate,decision=decision,reviewer=reviewer,comment=str(payload.get("comment","")))
 db.add(a);updated_gates=dict(run.gate_status);updated_gates[str(gate)]=decision;run.gate_status=updated_gates;run.updated_at=datetime.now(timezone.utc);db.commit()
 audit(db,reviewer,"quality_gate.human_decision",run.id,{"gate":gate,"decision":decision})
 return {"gate":gate,"name":PIPELINE_GATES[gate][0],"decision":decision,"approval_id":a.id}

@app.post("/api/v1/pipeline/{run_id}/export/mp4")
def export_pipeline_mp4(run_id: str, payload: dict = Body(default={}), db: Session = Depends(get_db)):
 run=db.get(PipelineRun,run_id)
 if not run: raise HTTPException(404,"Pipeline not found")
 p=db.get(Project,run.project_id)
 if not p: raise HTTPException(404,"Project not found")
 if run.gate_status.get("1")!="approved" or run.gate_status.get("2")!="approved" or run.gate_status.get("3")!="approved" or run.gate_status.get("4")!="approved":
  raise HTTPException(409,"Story, visual, motion and audio gates require recorded human approval before assembly")
 if run.gate_status.get("5") not in ("pending","passed","approved"):
  raise HTTPException(409,"Final film gate is blocked")
 assets=db.query(Asset).filter_by(project_id=p.id,approved=True).all()
 video=[];audio=[]
 for a in assets:
  if a.simulated: continue
  f=Path("storage/assets")/Path(a.uri).name
  if a.kind=="video": video.append(f)
  elif a.kind in ("audio","music","narration","sound"): audio.append(f)
 if not video: raise HTTPException(409,"No approved, non-simulated video clips are registered. Generate or upload clips and approve them first.")
 aspect=str(payload.get("aspect","16:9"))
 if aspect not in ("16:9","9:16"): raise HTTPException(422,"Aspect must be 16:9 or 9:16")
 try: out=ffmpeg_export(p.id,video,audio,aspect)
 except Exception as e: raise HTTPException(500,f"MP4 export failed: {e}")
 a=Asset(project_id=p.id,kind="final_mp4",uri="/downloads/"+out.name,sha256=hashlib.sha256(out.read_bytes()).hexdigest(),simulated=False,approved=False,metadata_json={"aspect":aspect,"bytes":out.stat().st_size,"source_video_count":len(video),"audio_track_count":len(audio)})
 db.add(a);db.commit()
 updated_stages=copy.deepcopy(run.stages);updated_stages["final_mp4"].update(status="completed",artifacts=[a.uri],notes=f"FFmpeg export {aspect}",completed_at=datetime.now(timezone.utc).isoformat());run.stages=updated_stages
 run.current_stage="completed";run.status="completed";run.updated_at=datetime.now(timezone.utc);db.commit()
 audit(db,"editing_engine","film.mp4_exported",run.id,{"asset_id":a.id,"aspect":aspect,"bytes":out.stat().st_size})
 return {"asset":a,"download_url":"/api/v1/downloads/"+out.name,"aspect":aspect,"note":"Gate 5/6 human approvals remain required as applicable; export itself does not grant publication permission."}

@app.post("/api/v1/assets/{asset_id}/approve")
def approve_asset(asset_id: str, payload: dict = Body(default={}), db: Session = Depends(get_db)):
 a=db.get(Asset,asset_id)
 if not a: raise HTTPException(404,"Asset not found")
 reviewer=str(payload.get("reviewer") or "").strip()
 if not reviewer: raise HTTPException(422,"Reviewer identity is required")
 if a.simulated: raise HTTPException(409,"Simulated/demo assets cannot be approved for production export")
 a.approved=True;db.commit();audit(db,reviewer,"asset.approved",a.id,{"kind":a.kind})
 return {"asset_id":a.id,"approved":True}


def project_payload(p):
 return {"id":p.id,"title":p.title,"description":p.description,"status":p.status,"visibility":p.visibility,"budget_usd":p.budget_usd,"spent_usd":p.spent_usd,"creative_brief":p.creative_brief,"approved_direction":p.approved_direction,"created_at":p.created_at.isoformat() if p.created_at else None}

def pipeline_payload(r):
 return {"id":r.id,"project_id":r.project_id,"status":r.status,"current_stage":r.current_stage,"stages":r.stages,"gate_status":r.gate_status,"created_at":r.created_at.isoformat() if r.created_at else None,"updated_at":r.updated_at.isoformat() if r.updated_at else None}
