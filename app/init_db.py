from app.database import Base,engine,SessionLocal
from app.models import ModelEntry
def init():
 Base.metadata.create_all(engine);db=SessionLocal()
 rows=[("demo-text","Demo Text","demo","text","Demo only",.5),("openai-text","OpenAI-compatible Text","openai-compatible","text","Verify terms",.8),("demo-image","Demo Image","demo","image","Demo only",.2),("comfyui-image","ComfyUI Image","comfyui","image","Verify checkpoint licence",.7),("demo-video","Demo Video","demo","video","Demo only",.2),("demo-audio","Demo Audio","demo","audio","Demo only",.2)]
 for id,name,provider,task,lic,q in rows:
  if not db.get(ModelEntry,id):db.add(ModelEntry(id=id,name=name,provider=provider,task_type=task,license=lic,quality_score=q,availability="available" if provider=="demo" else "unknown"))
 db.commit();db.close()
if __name__=="__main__":init()
