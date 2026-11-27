import uuid
from datetime import datetime,timezone
from sqlalchemy import String,Text,Float,Integer,DateTime,ForeignKey,Boolean,JSON
from sqlalchemy.orm import Mapped,mapped_column
from app.database import Base
def uid(): return str(uuid.uuid4())
def now(): return datetime.now(timezone.utc)
class Project(Base):
 __tablename__="projects"
 id:Mapped[str]=mapped_column(String,primary_key=True,default=uid)
 title:Mapped[str]=mapped_column(String(240)); description:Mapped[str]=mapped_column(Text,default="")
 status:Mapped[str]=mapped_column(String,default="draft"); visibility:Mapped[str]=mapped_column(String,default="private")
 budget_usd:Mapped[float]=mapped_column(Float,default=50); spent_usd:Mapped[float]=mapped_column(Float,default=0)
 creative_brief:Mapped[dict]=mapped_column(JSON,default=dict); approved_direction:Mapped[bool]=mapped_column(Boolean,default=False)
 created_at:Mapped[datetime]=mapped_column(DateTime(timezone=True),default=now)
class Storyboard(Base):
 __tablename__="storyboards"
 id:Mapped[str]=mapped_column(String,primary_key=True,default=uid); project_id:Mapped[str]=mapped_column(ForeignKey("projects.id"))
 version:Mapped[int]=mapped_column(Integer,default=1); schema_version:Mapped[str]=mapped_column(String,default="1.0")
 contract:Mapped[dict]=mapped_column(JSON); created_at:Mapped[datetime]=mapped_column(DateTime(timezone=True),default=now)
class Job(Base):
 __tablename__="jobs"
 id:Mapped[str]=mapped_column(String,primary_key=True,default=uid); project_id:Mapped[str]=mapped_column(ForeignKey("projects.id"))
 stage:Mapped[str]=mapped_column(String); status:Mapped[str]=mapped_column(String,default="queued")
 payload:Mapped[dict]=mapped_column(JSON,default=dict); result:Mapped[dict]=mapped_column(JSON,default=dict)
 error:Mapped[str]=mapped_column(Text,default=""); idempotency_key:Mapped[str|None]=mapped_column(String,unique=True,nullable=True)
 created_at:Mapped[datetime]=mapped_column(DateTime(timezone=True),default=now)
class ModelEntry(Base):
 __tablename__="model_registry"
 id:Mapped[str]=mapped_column(String,primary_key=True); name:Mapped[str]=mapped_column(String); provider:Mapped[str]=mapped_column(String)
 task_type:Mapped[str]=mapped_column(String); deployment:Mapped[str]=mapped_column(String,default="api")
 version:Mapped[str]=mapped_column(String,default="unknown"); license:Mapped[str]=mapped_column(String,default="UNVERIFIED")
 languages:Mapped[list]=mapped_column(JSON,default=list); avg_latency_ms:Mapped[int]=mapped_column(Integer,default=0)
 cost_per_call:Mapped[float]=mapped_column(Float,default=0); quality_score:Mapped[float]=mapped_column(Float,default=.5)
 availability:Mapped[str]=mapped_column(String,default="unknown"); enabled:Mapped[bool]=mapped_column(Boolean,default=True)
class Asset(Base):
 __tablename__="assets"
 id:Mapped[str]=mapped_column(String,primary_key=True,default=uid); project_id:Mapped[str]=mapped_column(ForeignKey("projects.id"))
 kind:Mapped[str]=mapped_column(String); uri:Mapped[str]=mapped_column(Text); sha256:Mapped[str]=mapped_column(String)
 simulated:Mapped[bool]=mapped_column(Boolean,default=False); approved:Mapped[bool]=mapped_column(Boolean,default=False)
 metadata_json:Mapped[dict]=mapped_column(JSON,default=dict)
class Approval(Base):
 __tablename__="approvals"
 id:Mapped[str]=mapped_column(String,primary_key=True,default=uid); project_id:Mapped[str]=mapped_column(ForeignKey("projects.id"))
 target_type:Mapped[str]=mapped_column(String,default="gate"); target_id:Mapped[str]=mapped_column(String,default="")
 gate:Mapped[int]=mapped_column(Integer); decision:Mapped[str]=mapped_column(String); reviewer:Mapped[str]=mapped_column(String)
 comment:Mapped[str]=mapped_column(Text,default="")
class CostRecord(Base):
 __tablename__="cost_records"
 id:Mapped[str]=mapped_column(String,primary_key=True,default=uid); project_id:Mapped[str]=mapped_column(ForeignKey("projects.id"))
 stage:Mapped[str]=mapped_column(String); provider:Mapped[str]=mapped_column(String,default="demo")
 estimated_usd:Mapped[float]=mapped_column(Float,default=0); actual_usd:Mapped[float]=mapped_column(Float,default=0)
class Failure(Base):
 __tablename__="failures"
 id:Mapped[str]=mapped_column(String,primary_key=True,default=uid); project_id:Mapped[str]=mapped_column(ForeignKey("projects.id"))
 job_id:Mapped[str]=mapped_column(String); stage:Mapped[str]=mapped_column(String); error_code:Mapped[str]=mapped_column(String)
 message:Mapped[str]=mapped_column(Text); recovery_status:Mapped[str]=mapped_column(String,default="open")
class Character(Base):
 __tablename__="characters"
 id:Mapped[str]=mapped_column(String,primary_key=True,default=uid); project_id:Mapped[str]=mapped_column(ForeignKey("projects.id"))
 name:Mapped[str]=mapped_column(String); identity:Mapped[dict]=mapped_column(JSON,default=dict)
 consent_recorded:Mapped[bool]=mapped_column(Boolean,default=False); consent_scope:Mapped[str]=mapped_column(String,default="")
class LanguageVersion(Base):
 __tablename__="language_versions"
 id:Mapped[str]=mapped_column(String,primary_key=True,default=uid); project_id:Mapped[str]=mapped_column(ForeignKey("projects.id"))
 language:Mapped[str]=mapped_column(String); status:Mapped[str]=mapped_column(String,default="supported"); approved_by:Mapped[str]=mapped_column(String,default="")
class AuditEvent(Base):
 __tablename__="audit_events"
 id:Mapped[str]=mapped_column(String,primary_key=True,default=uid); actor:Mapped[str]=mapped_column(String); action:Mapped[str]=mapped_column(String)
 target:Mapped[str]=mapped_column(String); payload:Mapped[dict]=mapped_column(JSON,default=dict); created_at:Mapped[datetime]=mapped_column(DateTime(timezone=True),default=now)

class PipelineRun(Base):
 __tablename__="pipeline_runs"
 id:Mapped[str]=mapped_column(String,primary_key=True,default=uid)
 project_id:Mapped[str]=mapped_column(ForeignKey("projects.id"),index=True)
 status:Mapped[str]=mapped_column(String,default="active")
 current_stage:Mapped[str]=mapped_column(String,default="concept")
 stages:Mapped[dict]=mapped_column(JSON,default=dict)
 gate_status:Mapped[dict]=mapped_column(JSON,default=dict)
 created_at:Mapped[datetime]=mapped_column(DateTime(timezone=True),default=now)
 updated_at:Mapped[datetime]=mapped_column(DateTime(timezone=True),default=now)
