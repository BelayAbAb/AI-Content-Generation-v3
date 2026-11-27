# Wan 2.2 + ACE-Step 1.5 integration

This update integrates the upstream interfaces described in:

- Wan 2.2 README: https://github.com/Wan-Video/Wan2.2/blob/main/README.md
- ACE-Step 1.5 API: https://github.com/ace-step/ACE-Step-1.5/blob/main/docs/en/API.md

The project does not bundle either model repository or model weights. Install both upstream projects separately and review their licenses, hardware requirements and current installation notes.

## 1. Wan 2.2 video generation

### Integration choice

Wan 2.2's repository README documents inference through its local `generate.py` command-line interface; it does not define a general-purpose HTTP generation endpoint. The pipeline therefore calls that official CLI directly when `VIDEO_PROVIDER=wan_local`. A remote `wan_http` option remains available only for a separately deployed adapter that accepts an uploaded image and returns `video_base64` or `video_url`.

### Install the upstream model

Use a dedicated Python environment for Wan because its PyTorch/CUDA dependencies can differ from the Film Studio backend environment.

```powershell
cd C:\AI
git clone https://github.com/Wan-Video/Wan2.2.git
cd Wan2.2
# Follow the upstream PyTorch/CUDA installation guidance for your GPU first.
pip install -r requirements.txt
```

The upstream README specifies PyTorch >= 2.4.0. If `flash_attn` installation fails, install the other requirements first and install `flash_attn` last.

Download the TI2V-5B checkpoint using the current upstream model instructions, and place it at `C:\AI\Wan2.2\Wan2.2-TI2V-5B` (or configure your actual path):

```powershell
pip install "huggingface_hub[cli]"
huggingface-cli download Wan-AI/Wan2.2-TI2V-5B --local-dir ./Wan2.2-TI2V-5B
```

### Configure `.env`

```dotenv
VIDEO_PROVIDER=wan_local
WAN_REPO_DIR=C:/AI/Wan2.2
WAN_CKPT_DIR=C:/AI/Wan2.2/Wan2.2-TI2V-5B
WAN_PYTHON=C:/AI/Wan2.2/.venv/Scripts/python.exe
WAN_TASK=ti2v-5B
WAN_SIZE=1280*704
WAN_MODEL=Wan2.2-TI2V-5B
WAN_OFFLOAD_MODEL=True
WAN_GENERATION_TIMEOUT=7200
```

`WAN_PYTHON` must point to the Python executable in the environment where Wan's dependencies are installed. The pipeline uses the official TI2V-5B image-to-video task and passes each approved keyframe as `--image`, its motion description as `--prompt`, the shot seed as `--base_seed`, and a destination MP4 as `--save_file`.

The upstream README documents TI2V-5B at 720p/24fps and notes that it can run on a GPU with at least 24 GB VRAM. The requested 1080p master is created by the Film Studio's FFmpeg assembly stage by scaling the generated 720p clips to 1920x1080. This is an upscale, not native 1080p model detail. Wan's TI2V landscape size is `1280*704`; the input image determines the aspect ratio for image-to-video.

The code derives a Wan-compatible frame count of `4n+1` from each shot duration. Wan model inference may take a long time; increase `WAN_GENERATION_TIMEOUT` for slower hardware.

## 2. ACE-Step 1.5 music generation

### Start the upstream API server

Install ACE-Step 1.5 by following its repository installation instructions, then start its API server in the ACE-Step environment. The API documentation gives this server invocation pattern:

```powershell
$env:ACESTEP_API_HOST="127.0.0.1"
$env:ACESTEP_API_PORT="8001"
$env:ACESTEP_API_KEY="replace-with-a-long-secret"
python -m acestep.api_server --api-key $env:ACESTEP_API_KEY
```

The server supports optional bearer-token authentication. If authentication is enabled, use the same key in the Film Studio `.env` file.

### Configure `.env`

```dotenv
MUSIC_PROVIDER=ace_http
ACE_STEP_API_URL=http://127.0.0.1:8001
ACE_STEP_API_KEY=replace-with-the-same-secret
ACE_STEP_MODEL=acestep-v15-turbo
ACE_STEP_THINKING=true
ACE_STEP_INFERENCE_STEPS=8
ACE_STEP_POLL_SECONDS=3
ACE_STEP_MAX_WAIT_SECONDS=1800
```

### Implemented API lifecycle

The `pipeline/music.py` adapter follows the documented asynchronous contract:

1. `POST /release_task` with prompt, `task_type=text2music`, `audio_format=wav`, model, duration, seed and inference settings.
2. Read `data.task_id` from the standard response envelope.
3. Poll `POST /query_result` with `task_id_list` until task `status` is `1` (success) or `2` (failure).
4. Parse the task's JSON-string `result` field and obtain its `file` URL.
5. Download the generated audio through the returned `/v1/audio?path=...` URL.
6. Save the audio as `outputs/music/score.wav` for the existing FFmpeg assembly stage.

The soundtrack prompt explicitly requests instrumental-only music when the storyboard marks `instrumental: true`. The configured duration is the combined shot duration, clamped to the API's documented 10–600 second range. API failures stop the run in strict real-media mode; normal development mode retains the existing explicit fallback behavior.

Useful service checks:

```powershell
curl http://127.0.0.1:8001/health
curl http://127.0.0.1:8001/v1/models
curl http://127.0.0.1:8001/v1/stats
```

## 3. Run production

From the Film Studio project directory, after image and Amharic narration providers are configured:

```powershell
python pipeline/run.py --validate-only
python pipeline/run.py --require-real-media --no-cache
python pipeline/level2_qa.py
```

The strict run checks provider configuration and prohibits placeholder/fallback media. Review `runs.jsonl`, all generated scenes, Amharic pronunciation, English subtitle timing, historical accuracy, licensing and the final MP4s before release.

## 4. Hardware and delivery caveats

- Wan 2.2 TI2V-5B is a GPU inference workload. The upstream README gives 24 GB VRAM as the minimum reference for the documented single-GPU command. CPU-only execution is not a practical production target.
- ACE-Step also requires its own model runtime and hardware. Keep its environment separate if its dependencies conflict with Wan or the Film Studio backend.
- The 1080p master is assembled from 720p Wan output. If native 1080p generation is a firm requirement, select a separately validated provider/model that explicitly supports it.
- API keys must remain in `.env`, never in source code or version control.
