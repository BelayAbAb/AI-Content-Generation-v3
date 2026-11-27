from pydantic import BaseModel,Field
class ProjectCreate(BaseModel):
 title:str=Field(min_length=1,max_length=240); description:str=""; budget_usd:float=Field(default=50,ge=0); visibility:str="private"
class StoryRequest(BaseModel):
 concept:str=Field(min_length=5); genre:str="Drama"; audience:str="General audience"
 duration_seconds:int=Field(default=120,ge=10,le=7200); style:str="Cinematic"; languages:list[str]=["English"]; tone:str="Engaging"
class JobCreate(BaseModel):
 project_id:str; stage:str; payload:dict={}; idempotency_key:str|None=None; policy:str="Balanced"
class ApprovalCreate(BaseModel):
 project_id:str; target_type:str="gate"; target_id:str=""; gate:int=Field(ge=1,le=6)
 decision:str; reviewer:str; comment:str=""
