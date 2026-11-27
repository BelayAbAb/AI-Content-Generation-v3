import os,asyncio,time,json
from pathlib import Path
from common import *
async def run():
 story=load_story(); n=story['narration']
 for shot in story['shots']:
  text=shot['narration']; key=digest({'text':text,'lang':n['language_code'],'voice':n['voice_name'],'style':n['style_instruction'],'model':os.getenv('GEMINI_TTS_MODEL','gemini-2.5-flash-preview-tts')}); hit=cached('narration',key)
  if hit: print('CACHE narration',shot['shot_id']); continue
  path=ROOT/'outputs/narration'/f"{shot['shot_id']}.wav"; start=time.perf_counter(); provider=os.getenv('NARRATION_PROVIDER','demo'); model=os.getenv('GEMINI_TTS_MODEL','gemini-2.5-flash-preview-tts') if provider=='gemini' else 'silence-placeholder'
  try:
   if os.getenv('NARRATION_PROVIDER','demo')=='gemini':
    raw,mime,model=await async_retry_call(lambda: gemini_tts(text,n['language_code'],n['voice_name'],n['style_instruction']))
    # Gemini TTS commonly returns raw PCM; wrap it in WAV. If the provider returns WAV, preserve it.
    path.parent.mkdir(parents=True,exist_ok=True)
    if 'wav' in mime.lower(): path.write_bytes(raw)
    else: write_pcm_wav(path,raw,channels=1,rate=24000,sample_width=2)
    provider='gemini-tts'
   else: raise RuntimeError('Set NARRATION_PROVIDER=gemini and GEMINI_API_KEY to enable real speech')
   log_call('narration',provider,model,{'language':n['language_code'],'voice':n['voice_name'],'text':text},None,start)
  except Exception as e:
   strict_fallback("narration", e)
   # Preserve timing as an explicitly silent placeholder; not represented as completed narration.
   silent_wav(path,max(2,len(text.split())/2.2)); log_call('narration',provider,model,{'language':n['language_code'],'text':text},None,start,status='fallback',error=e)
  save_cache('narration',key,[str(path.relative_to(ROOT))]); print('NARRATION',shot['shot_id'],path)
if __name__=='__main__': asyncio.run(run())
