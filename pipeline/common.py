from __future__ import annotations
import hashlib,json,os,time,base64,subprocess,wave,struct,math
from pathlib import Path
from typing import Any
import httpx
from dotenv import load_dotenv
from jsonschema import Draft202012Validator
ROOT=Path(__file__).resolve().parents[1]
load_dotenv(ROOT/'.env')
STORY=ROOT/'storyboard.json'; SCHEMA=ROOT/'schema/storyboard.schema.json'; OUT=ROOT/'outputs'; CACHE=ROOT/'.cache'; RUNS=ROOT/'runs.jsonl'

def load_story():
    story=json.loads(STORY.read_text(encoding='utf-8')); schema=json.loads(SCHEMA.read_text(encoding='utf-8'))
    errors=list(Draft202012Validator(schema).iter_errors(story))
    if errors: raise ValueError('Storyboard validation failed:\n'+'\n'.join(f'- {e.json_path}: {e.message}' for e in errors))
    shots=story['shots']; ids=[s['shot_id'] for s in shots]
    if len(ids)!=len(set(ids)): raise ValueError('shot_id values must be unique')
    characters={c['character_id'] for c in story.get('characters',[])}
    for shot in shots:
        for field in ('purpose','visual_prompt','motion_prompt','narration','subtitle_en','music_cue'):
            if not str(shot.get(field,'')).strip(): raise ValueError(f"{shot.get('shot_id')}: required field '{field}' is empty")
        for character_id in shot.get('characters',[]):
            if character_id not in characters: raise ValueError(f"{shot['shot_id']}: unknown character_id '{character_id}'")
    total=sum(float(s['duration_seconds']) for s in shots); target=story['project']['duration_seconds']
    if not 60 <= total <= 90: raise ValueError(f'Shot duration total must be 60–90 seconds (currently {total:g})')
    if abs(total-target)>max(5,target*.15): print(f'WARNING: shot total {total:g}s differs from target {target}s')
    timeline=story['timeline']
    if timeline['mode']=='sequential' and abs(float(timeline['total_duration_seconds'])-total)>0.05:
        raise ValueError('timeline.total_duration_seconds does not match the sum of shot durations')
    if timeline['frame_rate'] not in (24,25,30,48,50,60): raise ValueError('Unsupported delivery frame rate')
    if story['narration']['language_code'] not in {x['code'] for x in story['languages']}:
        raise ValueError('Narration language_code must be declared in languages')
    return story

def real_media_required(): return os.getenv('REQUIRE_REAL_MEDIA','0').lower() in ('1','true','yes')

def strict_fallback(stage, error):
    if real_media_required():
        raise RuntimeError(f'Real-media mode: {stage} failed; fallback is prohibited: {error}') from error

def image_extension(data: bytes) -> str:
    if data.startswith(b'\xff\xd8'):
        return '.jpg'
    if data.startswith(b'\x89PNG\r\n\x1a\n'):
        return '.png'
    if data[:4] == b'RIFF' and data[8:12] == b'WEBP':
        return '.webp'
    raise ValueError('Image provider returned an unsupported image format')

def digest(value): return hashlib.sha256(json.dumps(value,sort_keys=True,ensure_ascii=False).encode()).hexdigest()
def cached(stage,key):
    if os.getenv('FORCE_REGENERATE','0').lower() in ('1','true','yes'): return None
    p=CACHE/stage/f'{key}.json'
    if p.exists():
        try:
            data=json.loads(p.read_text()); paths=data.get('outputs',[])
            if paths and all((ROOT/x).exists() for x in paths): return data
        except Exception: pass
    return None

def save_cache(stage,key,outputs,metadata=None):
    p=CACHE/stage/f'{key}.json'; p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps({'outputs':outputs,'metadata':metadata or {}},indent=2),encoding='utf-8')
def log_call(stage,provider,model,params,seed,start,cost=0,status='ok',error=None):
    item={'timestamp':time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),'stage':stage,'provider':provider,'model':model,'parameters':params or {},'seed':seed,'latency_ms':round((time.perf_counter()-start)*1000),'cost_usd':cost,'status':status}
    if error:item['error']=str(error)
    RUNS.parent.mkdir(exist_ok=True); RUNS.open('a',encoding='utf-8').write(json.dumps(item,ensure_ascii=False)+'\n')

def ppm_placeholder(path, title, subtitle='DEMO PLACEHOLDER — replace with generated image'):
    # Portable pixmap with a simple dark gradient; dependency-free, readable by FFmpeg.
    w,h=640,360; p=Path(path); p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('wb') as f:
        f.write(f'P6\n{w} {h}\n255\n'.encode())
        for y in range(h):
            for x in range(w):
                v=int(24+26*(y/h)); f.write(bytes((v,int(v*.92),int(v*.78))))
    p.with_suffix('.txt').write_text(title+'\n'+subtitle,encoding='utf-8')

def silent_wav(path,seconds):
    p=Path(path); p.parent.mkdir(parents=True,exist_ok=True)
    rate=24000; n=max(1,int(rate*seconds))
    with wave.open(str(p),'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate); w.writeframes(b'\0\0'*n)

def retry_call(fn, attempts=3):
    last=None
    for i in range(attempts):
        try:return fn()
        except Exception as e:
            last=e
            if i+1<attempts: time.sleep(min(2**i,8))
    raise last

async def gemini_text(prompt, task, model=None):
    key=os.getenv('GEMINI_API_KEY',''); model=model or os.getenv('GEMINI_TEXT_MODEL','gemini-2.5-flash')
    if not key: raise RuntimeError('GEMINI_API_KEY is not configured')
    url=f'https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={key}'
    async with httpx.AsyncClient(timeout=180) as c:
        r=await c.post(url,json={'contents':[{'parts':[{'text':prompt}]}]}); r.raise_for_status(); d=r.json()
    return d['candidates'][0]['content']['parts'][0]['text'],model

async def cloudflare_image(prompt,seed,reference_path=None):
    """Generate a keyframe through Cloudflare Workers AI.

    FLUX.2 Klein 4B uses multipart form data and accepts up to four binary
    reference images (each under 512x512). FLUX.1 Schnell uses JSON and does
    not provide reference-image conditioning.
    """
    account=os.getenv('CLOUDFLARE_ACCOUNT_ID','').strip(); token=os.getenv('CLOUDFLARE_API_TOKEN','').strip()
    model=os.getenv('CLOUDFLARE_IMAGE_MODEL','@cf/black-forest-labs/flux-2-klein-4b').strip()
    if not account or not token: raise RuntimeError('Cloudflare image credentials are missing')
    url=f'https://api.cloudflare.com/client/v4/accounts/{account}/ai/run/{model}'
    width=int(os.getenv('CLOUDFLARE_IMAGE_WIDTH','1536')); height=int(os.getenv('CLOUDFLARE_IMAGE_HEIGHT','864'))
    headers={'Authorization':f'Bearer {token}'}
    use_reference=bool(reference_path and os.getenv('CLOUDFLARE_REFERENCE_CONDITIONING','1').lower() in ('1','true','yes'))
    supports_reference=model.endswith('flux-2-klein-4b')
    if use_reference and not supports_reference:
        raise RuntimeError(f'{model} does not support this reference-image input path; choose FLUX.2 Klein 4B or disable reference conditioning explicitly')
    async with httpx.AsyncClient(timeout=float(os.getenv('CLOUDFLARE_IMAGE_TIMEOUT','300'))) as c:
        if supports_reference:
            files={'prompt':(None,prompt),'seed':(None,str(int(seed))),'width':(None,str(width)),'height':(None,str(height))}
            if use_reference:
                try:
                    from PIL import Image
                    import io
                    image_path=Path(reference_path)
                    with Image.open(image_path) as im:
                        im=im.convert('RGB'); im.thumbnail((512,512),Image.Resampling.LANCZOS)
                        buffer=io.BytesIO(); im.save(buffer,format='JPEG',quality=92)
                    files['input_image_0']=('approved_reference.jpg',buffer.getvalue(),'image/jpeg')
                except ImportError as exc:
                    raise RuntimeError('Pillow is required for FLUX.2 reference conditioning; install project requirements') from exc
            r=await c.post(url,headers=headers,files=files)
        else:
            # FLUX.1 Schnell is text-to-image only; its API accepts prompt and steps.
            payload={'prompt':prompt,'steps':int(os.getenv('CLOUDFLARE_IMAGE_STEPS','8'))}
            r=await c.post(url,headers=headers,json=payload)
        r.raise_for_status()
        content=r.content
        content_type=r.headers.get('content-type','').lower()
        if 'json' in content_type or content.lstrip().startswith(b'{'):
            d=r.json()
            if d.get('success') is False or d.get('errors'):
                raise RuntimeError(f'Cloudflare image API error: {d.get("errors") or d}')
            result=d.get('result',d)
            b64=result.get('image') if isinstance(result,dict) else None
            if not b64: raise RuntimeError('Cloudflare image response did not contain result.image')
            content=base64.b64decode(b64)
        if not content or not (content.startswith(b'\xff\xd8') or content.startswith(b'\x89PNG') or content[:4]==b'RIFF'):
            raise RuntimeError('Cloudflare returned an unrecognized or empty image payload')
    return content,model

async def gemini_tts(text,language,voice,style):
    key=os.getenv('GEMINI_API_KEY',''); model=os.getenv('GEMINI_TTS_MODEL','gemini-2.5-flash-preview-tts')
    if not key: raise RuntimeError('GEMINI_API_KEY is not configured')
    url=f'https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={key}'
    payload={'contents':[{'parts':[{'text':f'{style}\nLanguage: {language}. Speak the following narration naturally: {text}'}]}], 'generationConfig':{'responseModalities':['AUDIO'],'speechConfig':{'voiceConfig':{'prebuiltVoiceConfig':{'voiceName':voice}}}}}
    async with httpx.AsyncClient(timeout=240) as c:
        r=await c.post(url,json=payload); r.raise_for_status(); d=r.json()
    part=d['candidates'][0]['content']['parts'][0]; audio=part.get('inlineData') or part.get('inline_data')
    if not audio: raise RuntimeError('TTS response did not contain inline audio')
    raw=base64.b64decode(audio['data']); mime=audio.get('mimeType',audio.get('mime_type','audio/wav'))
    return raw,mime,model


def validate_generated_image(path, min_bytes=None):
    """Decode and validate a generated keyframe before it is cached or sent to Wan."""
    from PIL import Image, UnidentifiedImageError
    p=Path(path)
    if not p.is_file():
        raise RuntimeError(f'Generated image does not exist: {p}')
    minimum=int(min_bytes or os.getenv('IMAGE_MIN_BYTES','2048'))
    if p.stat().st_size < minimum:
        raise RuntimeError(f'Generated image is suspiciously small ({p.stat().st_size} bytes)')
    try:
        with Image.open(p) as im:
            im.verify()
        with Image.open(p) as im:
            width,height=im.size
            if width < 256 or height < 256:
                raise RuntimeError(f'Generated image dimensions are too small: {width}x{height}')
            if im.format not in ('JPEG','PNG','WEBP'):
                raise RuntimeError(f'Unsupported generated image format: {im.format}')
    except (UnidentifiedImageError, OSError) as exc:
        raise RuntimeError(f'Generated image failed decoding/validation: {exc}') from exc
    return {'path':str(p),'bytes':p.stat().st_size,'width':width,'height':height,'format':im.format}

def run_ffmpeg(args):
    exe=os.getenv('FFMPEG','ffmpeg')
    try: subprocess.run([exe,'-y',*map(str,args)],check=True,capture_output=True,text=True)
    except subprocess.CalledProcessError as e: raise RuntimeError(f'FFmpeg failed ({e.returncode}):\n{(e.stderr or e.stdout or str(e))[-5000:]}') from e

async def async_retry_call(coro_factory, attempts=3):
    last=None
    for i in range(attempts):
        try:return await coro_factory()
        except Exception as e:
            last=e
            if i+1<attempts: await __import__('asyncio').sleep(min(2**i,8))
    raise last

def write_pcm_wav(path,raw,channels=1,rate=24000,sample_width=2):
    p=Path(path); p.parent.mkdir(parents=True,exist_ok=True)
    with wave.open(str(p),'wb') as w:
        w.setnchannels(channels); w.setsampwidth(sample_width); w.setframerate(rate); w.writeframes(raw)
