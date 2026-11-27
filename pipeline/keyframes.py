import os,asyncio,time,json
from pathlib import Path
from common import *
async def run():
 story=load_story(); style=story['creative_direction']['style_block']; ref=story['reference_sheet']['prompt']
 # Build the character/style reference sheet before shot keyframes.
 ref_path=ROOT/story['reference_sheet'].get('approved_image','outputs/references/character_reference.png')
 ref_key=digest({'reference_prompt':ref,'style':style,'provider':os.getenv('IMAGE_PROVIDER','demo'),'model':os.getenv('CLOUDFLARE_IMAGE_MODEL','@cf/black-forest-labs/flux-2-klein-4b')})
 ref_hit=cached('reference_sheet',ref_key)
 if ref_path.exists() and os.getenv('USE_APPROVED_REFERENCE','0')=='1':
  print('USING APPROVED REFERENCE',ref_path)
 elif ref_hit:
  ref_path=ROOT/ref_hit['outputs'][0]; print('CACHE reference sheet')
 else:
  ref_path=ROOT/'outputs/references'/'character_reference.ppm'
  start=time.perf_counter(); provider=os.getenv('IMAGE_PROVIDER','demo'); model=os.getenv('CLOUDFLARE_IMAGE_MODEL','@cf/black-forest-labs/flux-2-klein-4b') if provider=='cloudflare' else 'placeholder'
  try:
   if provider=='cloudflare':
    data,model=await async_retry_call(lambda: cloudflare_image(f"{style}. {ref}",20261124),attempts=int(os.getenv('IMAGE_GENERATION_RETRIES','3')))
    ref_path=ROOT/'outputs/references'/('character_reference'+image_extension(data)); ref_path.parent.mkdir(parents=True,exist_ok=True); ref_path.write_bytes(data)
    validate_generated_image(ref_path)
   else: raise RuntimeError('Set IMAGE_PROVIDER=cloudflare and configure Cloudflare credentials for real image generation')
   log_call('reference_sheet',provider,model,{'prompt':ref,'style_block':style},20261124,start)
  except Exception as e:
   if os.getenv('ALLOW_IMAGE_PLACEHOLDERS','0').lower() not in ('1','true','yes'): raise RuntimeError(f'Character reference generation failed; placeholders are disabled: {e}') from e
   strict_fallback("keyframes", e)
   ppm_placeholder(ref_path,ref,'DEMO PLACEHOLDER — replace with approved character reference sheet')
   log_call('reference_sheet',provider,model,{'prompt':ref},20261124,start,status='fallback',error=e)
  save_cache('reference_sheet',ref_key,[str(ref_path.relative_to(ROOT))])
 story['reference_sheet']['approved_image']=str(ref_path.relative_to(ROOT))
 for shot in story['shots']:
  prompt=f"{style}. Use image 0 as the approved visual/period reference; preserve historically approved costume, material culture and overall visual style. Do not insert the reference subject into a shot unless that subject is specified in the shot. {ref}. Shot purpose: {shot['purpose']}. {shot['visual_prompt']} No text, no watermark."
  reference_hash=__import__('hashlib').sha256(ref_path.read_bytes()).hexdigest()
  key=digest({'prompt':prompt,'seed':shot['seed'],'provider':os.getenv('IMAGE_PROVIDER','demo'),'model':os.getenv('CLOUDFLARE_IMAGE_MODEL','@cf/black-forest-labs/flux-2-klein-4b'),'reference':story['reference_sheet']['approved_image'],'reference_hash':reference_hash,'reference_conditioning':os.getenv('CLOUDFLARE_REFERENCE_CONDITIONING','0')})
  hit=cached('keyframes',key)
  if hit:
   shot['keyframe']=hit['outputs'][0]; print('CACHE keyframe',shot['shot_id']); continue
  path=ROOT/'outputs/keyframes'/f"{shot['shot_id']}"; start=time.perf_counter(); provider=os.getenv('IMAGE_PROVIDER','demo'); model=os.getenv('CLOUDFLARE_IMAGE_MODEL','@cf/black-forest-labs/flux-2-klein-4b') if provider=='cloudflare' else 'placeholder'
  try:
   if provider=='cloudflare':
    data,model=await async_retry_call(lambda: cloudflare_image(prompt,shot['seed'],ref_path),attempts=int(os.getenv('IMAGE_GENERATION_RETRIES','3')))
    path=path.with_suffix(image_extension(data)); path.parent.mkdir(parents=True,exist_ok=True); path.write_bytes(data)
    validate_generated_image(path)
   else: raise RuntimeError('Set IMAGE_PROVIDER=cloudflare and configure Cloudflare credentials for real image generation')
   log_call('keyframes',provider,model,{'prompt':prompt,'reference_image':str(ref_path.relative_to(ROOT)),'reference_conditioning':os.getenv('CLOUDFLARE_REFERENCE_CONDITIONING','0')=='1'},shot['seed'],start)
  except Exception as e:
   if os.getenv('ALLOW_IMAGE_PLACEHOLDERS','0').lower() not in ('1','true','yes'): raise RuntimeError(f"Keyframe generation failed for {shot['shot_id']}; placeholders are disabled: {e}") from e
   strict_fallback("keyframes", e)
   ppm_placeholder(path.with_suffix('.ppm'),shot['visual_prompt']); path=path.with_suffix('.ppm')
   log_call('keyframes',provider,model,{'prompt':prompt,'reference_image':str(ref_path.relative_to(ROOT))},shot['seed'],start,status='fallback',error=e)
  shot['keyframe']=str(path.relative_to(ROOT)); save_cache('keyframes',key,[shot['keyframe']]); print('KEYFRAME',shot['shot_id'],shot['keyframe'])
 STORY.write_text(json.dumps(story,ensure_ascii=False,indent=2),encoding='utf-8')
if __name__=='__main__': asyncio.run(run())
