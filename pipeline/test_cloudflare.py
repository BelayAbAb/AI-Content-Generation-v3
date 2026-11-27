"""Verify Cloudflare Workers AI credentials and image-model connectivity.

Usage:
  python pipeline/test_cloudflare.py
  python pipeline/test_cloudflare.py --generate-test-image
Requires CLOUDFLARE_ACCOUNT_ID and CLOUDFLARE_API_TOKEN in .env.
"""
from __future__ import annotations
import argparse, asyncio, os, sys, time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'pipeline'))
from common import cloudflare_image, validate_generated_image

async def main(generate: bool=False) -> int:
    account=os.getenv('CLOUDFLARE_ACCOUNT_ID','').strip()
    token=os.getenv('CLOUDFLARE_API_TOKEN','').strip()
    model=os.getenv('CLOUDFLARE_IMAGE_MODEL','@cf/black-forest-labs/flux-2-klein-4b').strip()
    if not account or not token:
        print('FAIL: Set CLOUDFLARE_ACCOUNT_ID and CLOUDFLARE_API_TOKEN in .env')
        return 2
    import httpx
    url=f'https://api.cloudflare.com/client/v4/accounts/{account}/ai/models/search'
    start=time.perf_counter()
    try:
        async with httpx.AsyncClient(timeout=45) as client:
            response=await client.get(url,headers={'Authorization':f'Bearer {token}'},params={'per_page':1})
        if response.status_code in (401,403):
            print(f'FAIL: Cloudflare authentication/permission error ({response.status_code}): {response.text[:1000]}')
            return 3
        response.raise_for_status()
        print(f'PASS: Cloudflare API reachable; credentials accepted ({response.status_code}, {time.perf_counter()-start:.1f}s)')
    except Exception as exc:
        print(f'FAIL: Cloudflare connectivity check failed: {type(exc).__name__}: {exc}')
        return 4
    print(f'Configured image model: {model}')
    if generate:
        try:
            raw, used_model=await cloudflare_image('A simple cinematic test image: a red clay pot on a wooden table, studio lighting, no text.',123456)
            from common import image_extension
            out=ROOT/'outputs'/'cloudflare_connectivity_test'
            out.parent.mkdir(parents=True,exist_ok=True)
            out=out.with_suffix(image_extension(raw)); out.write_bytes(raw)
            report=validate_generated_image(out)
            print(f'PASS: Image inference succeeded with {used_model}: {report}')
            print(f'Test image: {out}')
        except Exception as exc:
            print(f'FAIL: Image inference failed: {type(exc).__name__}: {exc}')
            return 5
    else:
        print('Connectivity only. Add --generate-test-image to verify actual image inference and save a test image.')
    return 0

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--generate-test-image',action='store_true')
    args=parser.parse_args()
    raise SystemExit(asyncio.run(main(args.generate_test_image)))
