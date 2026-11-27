from common import *
import json,datetime

def srt_time(sec):
 ms=int(round(sec*1000)); h,ms=divmod(ms,3600000); m,ms=divmod(ms,60000); s,ms=divmod(ms,1000)
 return f'{h:02}:{m:02}:{s:02},{ms:03}'

def concat_audio(story):
 files=[]
 for sh in story['shots']:
  p=ROOT/'outputs/narration'/f"{sh['shot_id']}.wav"
  if not p.exists(): raise FileNotFoundError(f'Missing narration stage output: {p}')
  files.append((p,float(sh['duration_seconds'])))
 out=ROOT/'outputs/assembly'/'narration.wav'; out.parent.mkdir(parents=True,exist_ok=True)
 args=[]
 for p,_ in files: args += ['-i',p]
 filters=[]
 for i,(_,duration) in enumerate(files): filters.append(f'[{i}:a]aresample=24000,apad,atrim=duration={duration},asetpts=PTS-STARTPTS[a{i}]')
 filters.append(''.join(f'[a{i}]' for i in range(len(files)))+f'concat=n={len(files)}:v=0:a=1[outa]')
 run_ffmpeg([*args,'-filter_complex',';'.join(filters),'-map','[outa]','-c:a','pcm_s16le',out]); return out

def make_srt(story):
 out=ROOT/'outputs/assembly'/'subtitles_en.srt'; t=0; lines=[]
 for i,sh in enumerate(story['shots'],1):
  end=t+float(sh['duration_seconds']); lines += [str(i),f'{srt_time(t)} --> {srt_time(end)}',sh['subtitle_en'],'']; t=end
 # End card captions are not part of narration, but are visible in both outputs.
 # End card is composited as visible text in the final three seconds, not subtitle text.
 out.write_text('\n'.join(lines),encoding='utf-8'); return out

def build_picture(story,aspect,subtitles):
 w,h=(1080,1920) if aspect=='9:16' else (1920,1080); clips=[]; total=sum(float(s['duration_seconds']) for s in story['shots'])
 temp=ROOT/'outputs/assembly'; temp.mkdir(parents=True,exist_ok=True)
 for i,sh in enumerate(story['shots']):
  p=ROOT/sh.get('keyframe','')
  if not p.exists():
   p=ROOT/'outputs/keyframes'/f"{sh['shot_id']}.ppm"
  if not p.exists(): raise FileNotFoundError(f"No keyframe for {sh['shot_id']}: run keyframes stage")
  dur=float(sh['duration_seconds']); frames=max(1,round(dur*24))
  video_path=ROOT/sh.get('video','') if sh.get('video') else None
  use_video=bool(video_path and video_path.suffix.lower()=='.mp4' and video_path.exists())
  source_hash=__import__('hashlib').sha256((video_path if use_video else p).read_bytes()).hexdigest()
  key=digest({'source_sha256':source_hash,'duration':dur,'aspect':aspect,'fps':24,'effect':'generated-video' if use_video else 'kenburns-v1'})
  clip=CACHE/'assembly_clips'/f'{key}.mp4'; clip.parent.mkdir(parents=True,exist_ok=True)
  if not clip.exists():
   if use_video:
    vf=f"scale={w}:{h}:force_original_aspect_ratio=increase:flags=lanczos,crop={w}:{h},fps=24,format=yuv420p,tpad=stop_mode=clone:stop_duration={dur}"
    run_ffmpeg(['-stream_loop','-1','-i',video_path,'-t',dur,'-vf',vf,'-an','-c:v','libx264','-preset','medium','-crf','18','-pix_fmt','yuv420p',clip])
   else:
    # A restrained Ken Burns fallback works on stills and keeps the pipeline usable without a video GPU.
    vf=f"scale={w}:{h}:force_original_aspect_ratio=increase:flags=lanczos,crop={w}:{h},zoompan=z='min(zoom+0.00035,1.045)':d={frames}:s={w}x{h}:fps=24,format=yuv420p"
    run_ffmpeg(['-loop','1','-i',p,'-t',dur,'-vf',vf,'-r','24','-an','-c:v','libx264','-preset','medium','-crf','18','-pix_fmt','yuv420p',clip])
  clips.append(clip)
 lst=temp/f'concat_{aspect.replace(":","x")}.txt'; lst.write_text(''.join("file '"+str(x).replace("'","'\\''")+"'\n" for x in clips),encoding='utf-8')
 joined=temp/f'picture_{aspect.replace(":","x")}.mp4'; run_ffmpeg(['-f','concat','-safe','0','-i',lst,'-c','copy',joined]); return joined

def run():
 story=load_story(); total=sum(float(s['duration_seconds']) for s in story['shots']); outdir=ROOT/'outputs/assembly'; outdir.mkdir(parents=True,exist_ok=True)
 narration=concat_audio(story); music=ROOT/'outputs/music'/'score.wav'
 if not music.exists(): raise FileNotFoundError('Music stage output missing')
 srt=make_srt(story)
 # Radio-cut checkpoint: black picture, narration spine and a quiet temporary score.
 radio=outdir/'radio_cut.mp4'
 radio_mix='[1:a]volume=1.0,asplit=2[rv_sc][rv_mix];[2:a]volume=0.12[rmusic];[rmusic][rv_sc]sidechaincompress=threshold=0.025:ratio=6:attack=300:release=1500[rduck];[rv_mix][rduck]amix=inputs=2:duration=longest,loudnorm=I=-14:TP=-1.0:LRA=11[raout]'
 run_ffmpeg(['-f','lavfi','-i',f'color=c=black:s=1920x1080:r=24:d={total}','-i',narration,'-i',music,'-filter_complex',radio_mix,'-map','0:v:0','-map','[raout]','-t',total,'-c:v','libx264','-preset','medium','-crf','18','-pix_fmt','yuv420p','-c:a','aac','-b:a','320k','-ar','48000','-ac','2',radio])
 print('RADIO CUT',radio)
 for aspect in story['delivery'].get('aspect_ratios',['16:9']):
  picture=build_picture(story,aspect,srt); final=outdir/f"{story['project']['title'].lower().replace(' ','_')}_{aspect.replace(':','x')}.mp4"
  # Sidechain compression ducks score while narration is present; loudnorm is applied to final mix.
  filter_complex='[1:a]volume=1.0,asplit=2[voice_sc][voice_mix];[2:a]volume=0.20[music];[music][voice_sc]sidechaincompress=threshold=0.025:ratio=6:attack=300:release=1500[ducked];[voice_mix][ducked]amix=inputs=2:duration=longest:dropout_transition=2,loudnorm=I=-14:TP=-1.0:LRA=11[aout]'
  endcard=outdir/'endcard.txt'; endcard.write_text(story['delivery'].get('end_card_text','Made with AI'),encoding='utf-8')
  subpath=str(srt).replace('\\','/').replace(':','\\:').replace("'","\\'")
  textpath=str(endcard).replace('\\','/').replace(':','\\:').replace("'","\\'")
  vf=f"subtitles='{subpath}',drawtext=textfile='{textpath}':fontcolor=white:fontsize=34:box=1:boxcolor=black@0.72:boxborderw=24:x=(w-text_w)/2:y=(h-text_h)/2:enable='gte(t,{max(0,total-3)})'"
  run_ffmpeg(['-i',picture,'-i',narration,'-i',music,'-filter_complex',filter_complex,'-map','0:v:0','-map','[aout]','-vf',vf,'-t',total,'-r','24','-c:v','libx264','-preset','slow','-crf','18','-profile:v','high','-level','4.1','-pix_fmt','yuv420p','-c:a','aac','-b:a','320k','-ar','48000','-ac','2','-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709','-movflags','+faststart',final])
  print('EXPORTED',final)
 (outdir/'assembly_manifest.json').write_text(json.dumps({'project':story['project']['title'],'duration_seconds':total,'exports':[f"{story['project']['title'].lower().replace(' ','_')}_{a.replace(':','x')}.mp4" for a in story['delivery'].get('aspect_ratios',['16:9'])],'note':'Check outputs and listen to audio; demo fallbacks are not real narration/music/video.'},indent=2),encoding='utf-8')
if __name__=='__main__':run()
