"""Strict acceptance checks for a genuine Heritage Short submission."""
from __future__ import annotations
import json, os, shutil, subprocess, wave, math
from pathlib import Path
from common import ROOT, RUNS, load_story


def wav_rms(path: Path) -> float:
    with wave.open(str(path), 'rb') as w:
        raw=w.readframes(w.getnframes()); width=w.getsampwidth()
    if not raw: return 0.0
    if width != 2: raise ValueError(f'Expected 16-bit PCM WAV: {path}')
    import array, sys
    vals=array.array('h'); vals.frombytes(raw)
    if sys.byteorder != 'little': vals.byteswap()
    return math.sqrt(sum(v*v for v in vals)/max(1,len(vals)))


def probe(path: Path) -> dict:
    exe=os.getenv('FFPROBE','ffprobe')
    if not shutil.which(exe): raise RuntimeError('ffprobe not found; install FFmpeg and ensure ffprobe is on PATH')
    raw=subprocess.check_output([exe,'-v','error','-show_entries','format=duration:stream=codec_type,codec_name,width,height,r_frame_rate,channels,sample_rate','-of','json',str(path)],text=True)
    return json.loads(raw)


def main() -> int:
    story=load_story(); shots=story['shots']; expected=sum(float(s['duration_seconds']) for s in shots)
    issues=[]; evidence=[]
    if not RUNS.exists(): issues.append('runs.jsonl is missing')
    records=[json.loads(x) for x in RUNS.read_text(encoding='utf-8').splitlines() if x.strip()] if RUNS.exists() else []
    required_counts={'reference_sheet':1,'keyframes':len(shots),'moving_shots':len(shots),'music':1,'narration':len(shots)}
    grouped={k:[] for k in required_counts}
    for r in records:
        if r.get('stage') in grouped: grouped[r['stage']].append(r)
    for stage, count in required_counts.items():
        entries=grouped.get(stage,[])[-count:]
        if len(entries)<count: issues.append(f'{stage}: expected {count} latest provider records, found {len(entries)}'); continue
        bad=[x for x in entries if x.get('status')!='ok' or 'fallback' in str(x.get('provider','')).lower() or 'placeholder' in str(x.get('model','')).lower() or 'silence' in str(x.get('model','')).lower()]
        if bad: issues.append(f'{stage}: {len(bad)} failed/fallback attempt(s) in latest stage records')
        else: evidence.append(f'{stage}: {len(entries)} latest successful provider record(s)')
    for sh in shots:
        kp=ROOT/sh.get('keyframe','')
        if not kp.exists() or kp.suffix.lower() not in ('.png','.jpg','.jpeg','.webp'):
            issues.append(f"{sh['shot_id']}: missing genuine image file (expected PNG/JPG/WebP)")
        vp=ROOT/sh.get('video','') if sh.get('video') else None
        if not vp or not vp.exists() or vp.suffix.lower()!='.mp4': issues.append(f"{sh['shot_id']}: missing generated video MP4")
        ap=ROOT/'outputs/narration'/f"{sh['shot_id']}.wav"
        if not ap.exists(): issues.append(f"{sh['shot_id']}: narration WAV missing")
        else:
            try:
                if wav_rms(ap)<30: issues.append(f"{sh['shot_id']}: narration appears silent")
            except Exception as e: issues.append(f"{sh['shot_id']}: narration check failed: {e}")
    music=ROOT/'outputs/music/score.wav'
    if not music.exists(): issues.append('Music score WAV missing')
    else:
        try:
            if wav_rms(music)<30: issues.append('Music score appears silent')
        except Exception as e: issues.append(f'Music validation failed: {e}')
    out=ROOT/'outputs/assembly'
    for ratio in story['delivery'].get('aspect_ratios',['16:9']):
        aspect=ratio.replace(':','x')
        wh=(1920,1080) if ratio=='16:9' else (1080,1920)
        files=list(out.glob(f'*_{aspect}.mp4'))
        if not files: issues.append(f'Missing final {aspect} export'); continue
        for f in files:
            try:
                meta=probe(f); fmt=meta.get('format',{}); streams=meta.get('streams',[])
                dur=float(fmt.get('duration',0)); v=next((x for x in streams if x.get('codec_type')=='video'),{})
                if not 60<=dur<=90: issues.append(f'{f.name}: duration {dur:.2f}s outside 60–90s')
                if (v.get('width'),v.get('height'))!=wh: issues.append(f'{f.name}: incorrect resolution')
                if v.get('r_frame_rate') not in ('24/1','24/1.0'): issues.append(f'{f.name}: expected 24 fps, found {v.get("r_frame_rate")}')
                audio=next((x for x in streams if x.get('codec_type')=='audio'),None)
                if not audio: issues.append(f'{f.name}: no audio stream')
                else:
                    if int(audio.get('channels',0)) != 2: issues.append(f'{f.name}: expected stereo audio')
                    if int(audio.get('sample_rate',0)) != 48000: issues.append(f'{f.name}: expected 48 kHz audio')
                evidence.append(f'{f.name}: {dur:.2f}s, {v.get("width")}x{v.get("height")}')
            except Exception as e: issues.append(f'{f.name}: ffprobe failed: {e}')
    report={'project':story['project']['title'],'expected_duration_seconds':expected,'status':'PASS' if not issues else 'NOT_READY','evidence':evidence,'issues':issues}
    target=ROOT/'submission/evidence/level2_qa_report.json'; target.parent.mkdir(parents=True,exist_ok=True); target.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(report,ensure_ascii=False,indent=2))
    return 0 if not issues else 2

if __name__=='__main__': raise SystemExit(main())
