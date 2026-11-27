import time,httpx,base64,hashlib,uuid
from pathlib import Path
from app.config import settings
class ProviderError(Exception): pass
class DemoAdapter:
 async def generate(self,task,prompt,params=None):
  return {"provider":"demo","task":task,"simulated":True,"text":f"[SIMULATED — NOT REAL MEDIA] {task}: {prompt}","cost_usd":0,"latency_ms":1}
class OpenAITextAdapter:
 async def generate(self,task,prompt,params=None):
  if not settings.openai_api_key: raise ProviderError("OPENAI_API_KEY is missing")
  start=time.time()
  async with httpx.AsyncClient(timeout=120) as c:
   r=await c.post(settings.openai_base_url.rstrip("/")+"/chat/completions",headers={"Authorization":"Bearer "+settings.openai_api_key},json={"model":settings.openai_model,"messages":[{"role":"system","content":"You are a professional film development assistant."},{"role":"user","content":prompt}]})
   r.raise_for_status(); d=r.json()
  return {"provider":"openai-compatible","task":task,"simulated":False,"text":d["choices"][0]["message"]["content"],"usage":d.get("usage",{}),"latency_ms":int((time.time()-start)*1000),"cost_usd":0}
class CloudflareImageAdapter:
 async def generate(self,task,prompt,params=None):
  params=params or {}
  account=settings.cloudflare_account_id.strip(); token=settings.cloudflare_api_token.strip(); model=settings.cloudflare_image_model
  if not account or not token: raise ProviderError("CLOUDFLARE_ACCOUNT_ID and CLOUDFLARE_API_TOKEN are required for live image generation")
  width=max(256,min(1920,int(params.get("width",1536)))); height=max(256,min(1920,int(params.get("height",864))))
  seed=int(params.get("seed",int(time.time())%2147483647))
  url=f"https://api.cloudflare.com/client/v4/accounts/{account}/ai/run/{model}"
  headers={"Authorization":f"Bearer {token}"}
  start=time.time()
  async with httpx.AsyncClient(timeout=300) as c:
   if model.endswith("flux-2-klein-4b"):
    fields={"prompt":(None,prompt),"seed":(None,str(seed)),"width":(None,str(width)),"height":(None,str(height))}
    reference=params.get("reference_image_base64")
    if reference:
     try:
      raw=base64.b64decode(reference,validate=True)
      from PIL import Image
      import io
      with Image.open(io.BytesIO(raw)) as im:
       im=im.convert("RGB"); im.thumbnail((512,512),Image.Resampling.LANCZOS)
       buf=io.BytesIO(); im.save(buf,format="JPEG",quality=92)
      fields["input_image_0"]=("reference.jpg",buf.getvalue(),"image/jpeg")
     except Exception as exc: raise ProviderError(f"Invalid reference image: {exc}") from exc
    r=await c.post(url,headers=headers,files=fields)
   else:
    r=await c.post(url,headers=headers,json={"prompt":prompt,"steps":8})
   r.raise_for_status(); content=r.content; mime=r.headers.get("content-type","image/jpeg")
   if "json" in mime.lower() or content.lstrip().startswith(b"{"):
    payload=r.json()
    if payload.get("success") is False or payload.get("errors"): raise ProviderError(f"Cloudflare API error: {payload.get('errors') or payload}")
    image64=(payload.get("result") or {}).get("image")
    if not image64: raise ProviderError("Cloudflare response did not include result.image")
    content=base64.b64decode(image64)
  if content.startswith(b"\xff\xd8"): ext=".jpg"; mime="image/jpeg"
  elif content.startswith(b"\x89PNG\r\n\x1a\n"): ext=".png"; mime="image/png"
  elif content[:4]==b"RIFF" and content[8:12]==b"WEBP": ext=".webp"; mime="image/webp"
  else: raise ProviderError("Cloudflare returned an empty or unsupported image format")
  asset_dir=Path("storage/assets"); asset_dir.mkdir(parents=True,exist_ok=True)
  filename=f"cloudflare_{uuid.uuid4().hex}{ext}"; target=asset_dir/filename; target.write_bytes(content)
  return {"provider":"cloudflare-workers-ai","task":task,"model":model,"simulated":False,"asset_uri":"/assets/"+filename,"mime_type":mime,"sha256":hashlib.sha256(content).hexdigest(),"bytes":len(content),"latency_ms":int((time.time()-start)*1000),"seed":seed,"dimensions":{"width":width,"height":height}}
class ComfyUIImageAdapter:
 async def generate(self,task,prompt,params=None):
  params=params or {}
  if not params.get("workflow"): raise ProviderError("A valid ComfyUI API workflow JSON is required in params.workflow")
  async with httpx.AsyncClient(timeout=60) as c:
   r=await c.post(settings.comfyui_url.rstrip("/")+"/prompt",json={"prompt":params["workflow"]}); r.raise_for_status()
  return {"provider":"comfyui","task":task,"simulated":False,"provider_response":r.json(),"cost_usd":0}
class ModelGateway:
 def route(self,models,task,policy="Balanced"):
  candidates=[m for m in models if m.task_type==task and m.enabled and m.availability in ("available","unknown")]
  if not candidates:return {"selected":"demo","reason":"No compatible registered provider; demo adapter selected."}
  def score(m):
   q=float(m.quality_score or 0); cost=float(m.cost_per_call or 0); latency=float(m.avg_latency_ms or 0)
   return {"Economy":q*.05-cost,"Quality":q*100-cost*.01,"Research":q*100-cost,"Balanced":q*50-cost*2-latency/10000}.get(policy,q)
  ranked=sorted(candidates,key=score,reverse=True)
  return {"selected":ranked[0].id,"reason":f"Highest {policy} score; confirm licence before commercial use.","candidates":[{"id":m.id,"score":score(m)} for m in ranked]}
 async def generate(self,task,prompt,params=None):
  if settings.ai_mode!="live":return await DemoAdapter().generate(task,prompt,params)
  if task=="text":return await OpenAITextAdapter().generate(task,prompt,params)
  if task=="image":
   provider=(params or {}).get("provider",settings.image_provider).lower()
   if provider=="cloudflare":return await CloudflareImageAdapter().generate(task,prompt,params)
   if provider=="comfyui":return await ComfyUIImageAdapter().generate(task,prompt,params)
  raise ProviderError(f"No live {task} adapter configured; no silent fallback performed.")
