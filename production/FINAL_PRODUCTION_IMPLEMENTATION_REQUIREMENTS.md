# Final Production Implementation Requirements — Battle of Adwa

**Profile:** `battle_of_adwa_cinema_1080p_v2`  
**Status:** Production configuration prepared; live provider acceptance tests and historical approvals remain outstanding.  
**Preservation:** All existing application modules, API routes, database/migrations, web workspace, CLI stages, startup scripts, tests and documentation are retained.

## 1. Locked production choices

| Area | Required configuration |
|---|---|
| GPU | NVIDIA RTX 4090, 24 GB VRAM |
| Historical subject | The Battle of Adwa |
| AI image generation | Cloudflare Workers AI, `@cf/black-forest-labs/flux-2-klein-4b` |
| Reference conditioning | Enabled; approved reference supplied as `input_image_0` multipart binary, resized to no more than 512×512 |
| Video | Official Wan 2.2 `TI2V-5B`, image-to-video, `1280*704`, 24 fps |
| Music | ACE-Step 1.5, `acestep-v15-turbo`, async HTTP API |
| Narration | Gemini TTS, Amharic (`am-ET`) |
| Subtitles | English SRT, reviewed against approved Amharic narration |
| Master | 16:9, 1920×1080, 24 fps, MP4/H.264 High, CRF 18, slow preset, AAC 320 kb/s, 48 kHz stereo, fast-start |
| Secondary exports | Disabled; no 9:16 output in this delivery |

## 2. Important quality and hardware constraints

- Wan 2.2 TI2V-5B's documented landscape inference is 1280×704 at 24 fps. The final 1920×1080 cinema master is therefore an upscale using Lanczos. It is a 1080p delivery file, but not native 1080p model output.
- The Wan repository documents the TI2V-5B single-GPU workflow for at least 24 GB VRAM, with `--offload_model True`, `--convert_model_dtype` and `--t5_cpu`. RTX 4090 24 GB is the selected minimum-reference configuration; actual speed and stability depend on drivers, CUDA/PyTorch compatibility, background VRAM use and clip length.
- Wan and ACE-Step should not run inference concurrently on the same 24 GB card. Generate Wan clips, stop/unload Wan, then run ACE-Step; alternatively configure ACE-Step CPU offload and validate performance. Do not start both model servers with full GPU residency.
- Cloudflare image generation and Gemini TTS are hosted services; their credentials, quotas, terms and costs are external to this ZIP.

## 3. Web studio live mode

The web application configuration is set to `AI_MODE=live`. The text assistant requires `OPENAI_API_KEY`; live image jobs route to the Cloudflare Workers AI adapter and save generated files under `storage/assets`, returning an asset URI. ComfyUI remains available as an alternate provider. Configure a non-empty `APP_API_KEY` for API bearer-token protection before exposing the application beyond localhost. The CLI production pipeline remains independently controlled by its provider settings and sign-off gates.

## 4. Cloudflare image adapter

The default is FLUX.2 Klein 4B, not FLUX.1 Schnell. Klein 4B uses multipart form data, accepts `prompt`, `seed`, `width`, `height`, and up to four binary references named `input_image_0` through `input_image_3`. Each reference must be smaller than 512×512. The adapter resizes the approved reference using Pillow and sends it as multipart binary. Do not change this model to FLUX.1 Schnell while expecting character reference conditioning: Schnell is text-to-image only and its documented parameters do not include reference-image inputs.

Cloudflare setup:
1. Create/choose a Cloudflare account and enable Workers AI.
2. Create an API token with the minimum Workers AI permissions required for inference.
3. Copy Account ID and token into the local `.env` (never commit secrets).
4. Keep `IMAGE_PROVIDER=cloudflare`, `CLOUDFLARE_IMAGE_MODEL=@cf/black-forest-labs/flux-2-klein-4b`, and `CLOUDFLARE_REFERENCE_CONDITIONING=1`.
5. Generate a test reference sheet and inspect all images for period accuracy, anatomy, weapons, clothing and unwanted text before proceeding.

Official docs: https://developers.cloudflare.com/workers-ai/models/flux-2-klein-4b/ and https://developers.cloudflare.com/changelog/post/2026-01-15-flux-2-klein-4b-workers-ai/.

## 5. Wan 2.2 setup

Use a separate Python environment for Wan. The environment path in `.env.example` is a template and must match the actual machine.

```powershell
cd C:\AI
git clone https://github.com/Wan-Video/Wan2.2.git
cd Wan2.2
# Install a PyTorch build compatible with the installed NVIDIA driver/CUDA first.
# Upstream specifies PyTorch >= 2.4.0.
pip install -r requirements.txt
pip install "huggingface_hub[cli]"
huggingface-cli download Wan-AI/Wan2.2-TI2V-5B --local-dir ./Wan2.2-TI2V-5B
```

Set `WAN_PYTHON` to the interpreter inside that Wan environment, not a generic `python` unless it is the same environment. Keep the official flags enabled. Validate one 5–8 second shot before launching the full sequence.

Official repository: https://github.com/Wan-Video/Wan2.2.

## 6. Amharic narration and language acceptance

The selected TTS adapter uses Gemini 2.5 Pro Preview TTS (`gemini-2.5-pro-preview-tts`) as the initial quality candidate. Google documents Amharic (`am-ET`) as a Preview language for Gemini TTS, not a generally available language. Generate a short sample containing historical names, dates, place names and full sentences; have at least one native Amharic reviewer approve pronunciation, accent, pacing and voice consistency before batch narration. If the sample is not broadcast-quality, use a human Amharic voice actor or another independently validated Amharic TTS service rather than publishing weak output.

## 7. ACE-Step 1.5 setup

Install ACE-Step 1.5 in its own environment and start the documented API on `127.0.0.1:8001`. Configure `ACE_STEP_API_KEY` if authentication is enabled and use the same key in Film Studio `.env`. The pipeline uses the official sequence: `POST /release_task` → poll `POST /query_result` until status 1 or 2 → download from `GET /v1/audio?path=...`.

Check the service before production:

```powershell
curl http://127.0.0.1:8001/health
curl http://127.0.0.1:8001/v1/models
curl http://127.0.0.1:8001/v1/stats
```

Generate and approve a short instrumental sample before the complete soundtrack. Review cultural appropriateness, instrumentation, emotional tone, mixing and music-model licence/terms.

Official API: https://github.com/ace-step/ACE-Step-1.5/blob/main/docs/en/API.md.

## 8. Battle of Adwa editorial requirements — mandatory before generation

The existing `storyboard.json` is still the earlier fictional grandmother/market starter. It is deliberately not relabelled as historical material. **Do not use it as the Battle of Adwa screenplay.** Replace it with a researched and approved 60–90 second Adwa storyboard before the full pipeline.

The historical dossier and screenplay must:
- identify the intended narrative angle and target audience;
- use a documented chronology and distinguish established facts from disputed interpretations;
- cite primary/archival and reputable scholarly sources for dates, people, locations, military details and quotations;
- verify uniforms, weapons, flags, equipment, terrain, architecture and geography against period references;
- avoid presenting AI-generated reenactments as archival photographs or authentic footage;
- label reconstructed dialogue and invented composite characters as dramatization;
- avoid fabricated quotations attributed to historical figures;
- obtain review from an Ethiopian history subject-matter reviewer;
- include the Amharic narration and aligned English subtitle text in the storyboard;
- obtain native Amharic review for names, dates, historical terms, pronunciation and narration pace.

The `.env` production gates intentionally default to `0`. Change each to `1` only after the corresponding human review has actually been completed. The strict pipeline preflight blocks a full production run until these sign-offs are present.

## 9. Production run order

1. Install requirements in the Film Studio environment: `pip install -r requirements.txt`.
2. Copy `.env.example` to `.env`; fill Cloudflare, Gemini, Wan paths and ACE-Step connection values.
3. Install FFmpeg and ensure both `ffmpeg` and `ffprobe` are on PATH.
4. Confirm GPU visibility with `nvidia-smi`.
5. Run Cloudflare image test; inspect and approve the period/character reference sheet and all keyframes.
6. Run a single Wan TI2V-5B test clip; verify motion and no VRAM errors.
7. Stop Wan inference; start ACE-Step and generate/approve a short music sample.
8. Generate a short Amharic TTS sample; have a native speaker approve the voice and pronunciation.
9. Replace the fictional starter storyboard with the researched Adwa screenplay and bilingual narration/subtitles; align all shot durations and timeline totals.
10. Complete editorial, historical, music-rights and language sign-off; set approval flags to `1`.
11. Run validation and strict generation:

```powershell
python pipeline/run.py --validate-only
python pipeline/run.py --require-real-media --no-cache
python pipeline/level2_qa.py
```

12. Review every shot and the final 16:9 master; only release after the QA report is `PASS` and the editorial checklist is signed.

## 10. Acceptance criteria

- Every original app module remains present and operational.
- Cloudflare creates genuine keyframe images; no demo placeholders are accepted.
- FLUX.2 reference conditioning is active and uses multipart binary references.
- Wan produces a valid MP4 for every approved shot at 24 fps.
- ACE-Step produces a valid, non-silent WAV score.
- Amharic narration files are genuine, intelligible, and approved by a native speaker.
- English SRT timing and meaning match the approved Amharic narration.
- Final export is exactly 1920×1080, 16:9, 24 fps, with video and stereo audio streams.
- No 9:16 export is generated for this cinema-only profile.
- No placeholders, silent fallbacks, unreviewed historical claims, unlicensed assets or unresolved QA issues remain.

## 11. What this ZIP does not include

The ZIP contains the Film Studio integration and configuration templates, not Wan checkpoint weights, ACE-Step model weights, Cloudflare/Gemini credentials, or a finished Battle of Adwa film. Provider installation, network access, GPU inference, historical research, translation and human approvals must be completed on the production workstation.
