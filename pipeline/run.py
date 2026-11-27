"""Command-line orchestrator for the reproducible Heritage Short pipeline."""
from __future__ import annotations
import argparse, os, shutil, subprocess, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
STAGES={'script':'script.py','keyframes':'keyframes.py','shots':'shots.py','music':'music.py','narration':'narration.py','assemble':'assemble.py'}


def main() -> int:
    parser=argparse.ArgumentParser(description='AI Film Studio — validated, resumable production pipeline')
    parser.add_argument('--from-stage',choices=list(STAGES),default='script',help='Start at this stage (upstream outputs must already exist)')
    parser.add_argument('--only',choices=list(STAGES),help='Run exactly one stage')
    parser.add_argument('--no-cache',action='store_true',help='Ignore cached stage outputs and regenerate')
    parser.add_argument('--validate-only',action='store_true',help='Validate storyboard and print the production plan')
    parser.add_argument('--dry-run',action='store_true',help='Print stages without executing them')
    parser.add_argument('--status',action='store_true',help='Show output and cache inventory')
    parser.add_argument('--require-real-media',action='store_true',help='Fail instead of using placeholders/fallbacks; requires live image, video, music and narration providers')
    args=parser.parse_args()

    if args.status:
        print('AI Film Studio pipeline inventory')
        for name,path in [('Storyboard',ROOT/'storyboard.json'),('Run log',ROOT/'runs.jsonl'),('Cache',ROOT/'.cache'),('Outputs',ROOT/'outputs')]:
            count=sum(1 for x in path.rglob('*') if x.is_file()) if path.is_dir() else int(path.exists())
            print(f'{name}: {count} file(s)')
        return 0

    # Use the same validator as each stage; fail before launching any provider call.
    sys.path.insert(0,str(ROOT/'pipeline'))
    from common import load_story
    story=load_story()
    total=sum(float(s['duration_seconds']) for s in story['shots'])
    selected=[args.only] if args.only else list(STAGES)[list(STAGES).index(args.from_stage):]
    print(f"VALID STORYBOARD: {story['project']['title']} | {len(story['shots'])} shots | {total:g}s | {story['narration']['language_code']}")
    if 'adwa' not in str(story['project'].get('story_subject','')).lower():
        print('WARNING: Current storyboard is not a Battle of Adwa screenplay; it must be replaced and approved before production.')
    print('Execution plan: ' + ' -> '.join(selected))
    if args.validate_only: return 0
    if args.dry_run: return 0
    if args.require_real_media:
        os.environ['REQUIRE_REAL_MEDIA']='1'
        required = {}
        required['storyboard subject must be The Battle of Adwa'] = 'adwa' in str(story['project'].get('story_subject','')).lower()
        approval_flags = ['HISTORICAL_RESEARCH_APPROVED','SCREENPLAY_APPROVED','AMHARIC_REVIEW_APPROVED','ENGLISH_SUBTITLE_REVIEW_APPROVED','IMAGE_KEYFRAMES_APPROVED','MUSIC_LICENSE_REVIEWED']
        for flag in approval_flags:
            required[f'{flag}=1 (human production sign-off)'] = os.getenv(flag,'0').lower() in ('1','true','yes')
        if 'keyframes' in selected:
            required['IMAGE_PROVIDER=cloudflare with Cloudflare account/token'] = os.getenv('IMAGE_PROVIDER') == 'cloudflare' and bool(os.getenv('CLOUDFLARE_ACCOUNT_ID')) and bool(os.getenv('CLOUDFLARE_API_TOKEN'))
            required['FLUX.2 Klein 4B selected for supported reference conditioning'] = os.getenv('CLOUDFLARE_IMAGE_MODEL','').endswith('flux-2-klein-4b') and os.getenv('CLOUDFLARE_REFERENCE_CONDITIONING','0').lower() in ('1','true','yes')
        if 'shots' in selected:
            video_provider = os.getenv('VIDEO_PROVIDER', '').lower()
            if video_provider == 'wan_local':
                repo = Path(os.getenv('WAN_REPO_DIR', '')).expanduser()
                checkpoint = Path(os.getenv('WAN_CKPT_DIR', '')).expanduser()
                required['WAN_REPO_DIR must contain generate.py'] = bool(os.getenv('WAN_REPO_DIR')) and (repo / 'generate.py').is_file()
                required['WAN_CKPT_DIR must exist'] = bool(os.getenv('WAN_CKPT_DIR')) and checkpoint.is_dir()
                wan_python = Path(os.getenv('WAN_PYTHON','')).expanduser()
                required['WAN_PYTHON must point to the Wan environment interpreter'] = bool(os.getenv('WAN_PYTHON')) and wan_python.is_file()
            elif video_provider == 'wan_http':
                required['VIDEO_PROVIDER=wan_http and WAN_API_URL'] = bool(os.getenv('WAN_API_URL'))
            else:
                required['VIDEO_PROVIDER=wan_local or wan_http'] = False
        if 'music' in selected:
            required['MUSIC_PROVIDER=ace_http and ACE_STEP_API_URL'] = os.getenv('MUSIC_PROVIDER', '').lower() == 'ace_http' and bool(os.getenv('ACE_STEP_API_URL'))
        if 'narration' in selected:
            required['NARRATION_PROVIDER=gemini and GEMINI_API_KEY'] = os.getenv('NARRATION_PROVIDER') == 'gemini' and bool(os.getenv('GEMINI_API_KEY'))
        missing = [name for name, ok in required.items() if not ok]
        if missing:
            raise SystemExit('Real-media preflight failed. Configure: ' + '; '.join(missing))
        print('REAL-MEDIA MODE: placeholders and fallbacks are prohibited.')
    if args.no_cache: os.environ['FORCE_REGENERATE']='1'
    if 'assemble' in selected and not shutil.which(os.getenv('FFMPEG','ffmpeg')):
        raise SystemExit('FFmpeg was not found. Install FFmpeg and ensure it is on PATH, or set FFMPEG in .env.')
    for stage in selected:
        print(f'\n===== STAGE: {stage.upper()} =====',flush=True)
        env=os.environ.copy()
        if args.no_cache: env['FORCE_REGENERATE']='1'
        subprocess.run([sys.executable,str(ROOT/'pipeline'/STAGES[stage])],cwd=ROOT,env=env,check=True)
    print('\nPIPELINE COMPLETE. Inspect outputs/, runs.jsonl and documentation before release.')
    return 0

if __name__=='__main__':
    try: raise SystemExit(main())
    except subprocess.CalledProcessError as exc: raise SystemExit(exc.returncode or 1)
