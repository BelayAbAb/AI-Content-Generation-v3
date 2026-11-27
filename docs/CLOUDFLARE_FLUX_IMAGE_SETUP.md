# Cloudflare FLUX image generation update

## Configuration
Copy `.env.example` to `.env`, then set:
```dotenv
AI_MODE=live
IMAGE_PROVIDER=cloudflare
CLOUDFLARE_ACCOUNT_ID=your_account_id
CLOUDFLARE_API_TOKEN=your_workers_ai_token
CLOUDFLARE_IMAGE_MODEL=@cf/black-forest-labs/flux-2-klein-4b
CLOUDFLARE_IMAGE_WIDTH=1536
CLOUDFLARE_IMAGE_HEIGHT=864
CLOUDFLARE_REFERENCE_CONDITIONING=1
IMAGE_GENERATION_RETRIES=3
ALLOW_IMAGE_PLACEHOLDERS=0
```
The model ID is configurable. The included reference-image upload path is enabled for FLUX.2 Klein 4B. Other models may be selected for text-to-image, but this integration deliberately raises a clear error if reference conditioning is enabled for a model that does not support the implemented input format. Disable reference conditioning only when you accept that the model will not receive the character reference.

## Verify Cloudflare
From the project directory:
```powershell
python pipeline/test_cloudflare.py
python pipeline/test_cloudflare.py --generate-test-image
```
The first command checks API reachability and credentials. The second also makes a real inference request and validates/saves the returned image.

## Generate storyboard keyframes
```powershell
python pipeline/run.py --only keyframes --no-cache
```
The keyframe stage creates the character/style reference sheet first, then generates one keyframe for every `storyboard.json` shot. Failed requests are retried using `IMAGE_GENERATION_RETRIES` (default 3). Real image generation is the default; placeholders are disabled unless `ALLOW_IMAGE_PLACEHOLDERS=1` is explicitly set.

## Wan 2.2 safety preflight
Before each video shot, the pipeline decodes the corresponding keyframe with Pillow and checks file size, image format and minimum dimensions. Invalid images stop the Wan stage before GPU inference begins:
```powershell
python pipeline/run.py --only shots
```
