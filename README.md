# AI Film Studio — Heritage Short Edition

A reproducible, storyboard-driven AI film pipeline for the **AI-Content Generation: The Heritage Short** challenge. The repository contains both the earlier FastAPI/PostgreSQL studio and a new command-line production pipeline. The command-line pipeline is the grading/reproduction path: `storyboard.json` is the shared contract, every stage is independently runnable, changed inputs invalidate only the affected cached outputs, and model calls are recorded in `runs.jsonl`.

## What the one-command pipeline does

```bash
python -m pip install -r requirements.txt
python pipeline/run.py
```

On Windows, install Python 3.11+ and FFmpeg, then double-click `make_film.bat` (or run the command above). The pipeline validates `storyboard.json`, then runs:

1. **Script** — validates the story, audience, shot purposes, duration and narration contract; writes `outputs/script_summary.json`.
2. **Keyframes** — generates one image per shot through Cloudflare Workers AI when configured; otherwise creates explicitly labelled visual placeholders.
3. **Moving shots** — calls a configured Wan-compatible HTTP endpoint when supplied; otherwise records the fallback and lets assembly animate the keyframes with a slow Ken Burns move.
4. **Music** — calls a configured ACE-Step-compatible endpoint when supplied; otherwise creates a clearly labelled silent placeholder.
5. **Narration** — calls Gemini TTS when configured; otherwise creates clearly labelled silent timing placeholders.
6. **Assembly** — creates English subtitles, ducks music under narration with FFmpeg sidechain compression, normalises the mix, adds a visible AI end card, and exports both 9:16 and 16:9 MP4 files.

**Important:** The CLI image pipeline defaults to real Cloudflare Workers AI image generation. You must configure valid Cloudflare credentials in `.env`; image placeholders are disabled by default. It creates placeholder images and silent placeholder audio, not genuine generated pictures, narration or music. Configure providers below before treating exports as a film submission. Never describe placeholder outputs as model-generated media.

## Quick start

1. Install Python 3.11 or newer.
2. Install FFmpeg and ensure `ffmpeg` is on `PATH` (`ffmpeg -version` should work).
3. Clone/extract this repository.
4. Copy `.env.example` to `.env`; add only the provider credentials you actually have.
5. Install dependencies: `python -m pip install -r requirements.txt`.
6. Edit `storyboard.json` with your own permitted family story, language, narration, character/style references and shot prompts. Validate with `python pipeline/run.py --validate-only`.
7. Preview the plan with `python pipeline/run.py --dry-run`, then run `python pipeline/run.py`. Use `--no-cache` to force regeneration and `--status` to inspect the local artifact inventory.
8. Inspect `outputs/`, `runs.jsonl`, and the evidence documents before publishing.

## Provider configuration

The provider interfaces are deliberately environment-driven so a provider can be replaced without changing the storyboard contract. Free-tier availability, model IDs, pricing and language coverage change; verify them at run time and record what you actually used in `COSTS.md` and `FAILURES.md`.

| Stage | Configuration | Expected integration |
|---|---|---|
| Script/story | `SCRIPT_ASSIST=1`, `GEMINI_API_KEY`, `GEMINI_TEXT_MODEL` | Optional Gemini review of story pacing and narration; it writes suggestions without silently overwriting the approved storyboard contract |
| Keyframes | `IMAGE_PROVIDER=cloudflare`, `CLOUDFLARE_ACCOUNT_ID`, `CLOUDFLARE_API_TOKEN`, `CLOUDFLARE_IMAGE_MODEL` | Cloudflare Workers AI image endpoint; default model `@cf/black-forest-labs/flux-1-schnell`. The character/style reference sheet is generated first; FLUX.2 Klein 4B uses the implemented reference-image input. Model ID is configurable. The pipeline rejects unsupported reference conditioning rather than silently ignoring it. If you replace the generated reference with a reviewed image, point `reference_sheet.approved_image` at it and set `USE_APPROVED_REFERENCE=1`. |
| Moving shots | `VIDEO_PROVIDER=wan_http`, `WAN_API_URL` | HTTP adapter contract: POST JSON `{prompt,image_path,duration_seconds,seed}` and return `{video_base64}` or `{video_url}`. Wrap your Kaggle/Colab Wan 2.2 inference service with this small contract. |
| Music | `MUSIC_PROVIDER=ace_http`, `ACE_STEP_API_URL` | HTTP adapter contract: POST `{prompt,instrumental,duration_seconds}` and return `{audio_base64,model}`. Wrap ACE-Step 1.5 inference with this contract. |
| Narration | `NARRATION_PROVIDER=gemini`, `GEMINI_API_KEY`, `GEMINI_TTS_MODEL` | Gemini TTS; language code, voice and style are in `storyboard.json`. The assignment brief mentions Gemini 3.8 Flash TTS; set `GEMINI_TTS_MODEL` to the current model ID available to your API key and verify the current API schema before running. |
| Assembly | `FFMPEG` (optional executable override) | Local FFmpeg; no paid provider required |

Provider HTTP adapters are integration seams: this ZIP does not claim to host Wan 2.2 or ACE-Step, and does not include their weights or GPU runtime. The Wan/ACE-Step HTTP service must be deployed by the user (e.g. Kaggle/Colab). Confirm the current provider API schema and model terms before use. Image requests retry up to `IMAGE_GENERATION_RETRIES` (default 3). By default, image failures stop the stage; explicit placeholders require `ALLOW_IMAGE_PLACEHOLDERS=1`. Generated images are validated before being cached and again before Wan 2.2 inference.

## Run one stage or regenerate one shot

```bash
python pipeline/run.py --only script
python pipeline/run.py --only keyframes
python pipeline/run.py --only shots
python pipeline/run.py --only music
python pipeline/run.py --only narration
python pipeline/run.py --only assemble
```

The pipeline caches stage outputs using SHA-256 hashes of the relevant prompt, seed, references and provider configuration. Editing one shot's prompt invalidates that shot's keyframe and downstream shot output, not the other shots. Music and narration cache independently. Run `python pipeline/run.py --no-cache` to bypass cached results for the selected stages. The current caching is local filesystem caching; it is not a distributed cache.

## Storyboard contract

- `storyboard.json` is the single source of truth for title, logline, audience, intent, style block, language, character descriptions/consent, shot purposes, prompts, seeds, narration, English subtitles, music cues and delivery formats.
- `schema/storyboard.schema.json` is validated before each run.
- Keep 8–12 shots and 60–90 seconds total. Every shot must have a reason (`purpose`), a visual prompt, a motion prompt, a narration line, English subtitle text, music cue and fixed seed.
- Keep the same character description, approved reference image and style block attached to every relevant shot. Review hands, faces and text in every keyframe before spending GPU time.
- Replace the fictionalised sample story with a real story only after confirming the facts and obtaining documented consent for identifiable faces/voices.

## Outputs

- `outputs/keyframes/` — one keyframe per shot.
- `outputs/shots/` — generated clips or explicit fallback markers.
- `outputs/music/score.wav` — selected score or clearly marked silence placeholder.
- `outputs/narration/` — one narration WAV per shot.
- `outputs/assembly/` — narration mix, English SRT, intermediates, manifest and final MP4s.
- `runs.jsonl` — append-only model-call/fallback log with timestamp, stage, provider, model, parameters, seed, latency, cost and status.

See `docs/LEVEL1_FOUNDATION.md` for the verified Level 1 scope and acceptance checklist.

For the minimum Battle of Adwa live-production scope and current task tracking, see [`docs/LIVE_PRODUCTION_CHECKLIST.md`](docs/LIVE_PRODUCTION_CHECKLIST.md). The English SRT preparation task is marked complete per project-owner confirmation; retain and verify the actual SRT file during final assembly.

For Windows live-production dependency setup, use [`install_live_production_windows.bat`](install_live_production_windows.bat). It prepares the backend environment and offers separate installs for the official Wan 2.2 CLI/checkpoint and ACE-Step 1.5. See [`docs/WINDOWS_LIVE_PRODUCTION_INSTALLATION.md`](docs/WINDOWS_LIVE_PRODUCTION_INSTALLATION.md) before running GPU model downloads. Start ACE-Step with `start_live_providers_windows.bat`; run the strict film pipeline with `run_live_film_windows.bat` only after provider checks and human sign-offs.

## PostgreSQL web studio (optional)

The existing web/API workspace is retained. To start it, use `start_local_windows.bat`; it creates the `filmstudio` database if absent using local development defaults `postgres/postgres` on port `5433`, then runs migrations. This PostgreSQL setup is independent of the CLI film pipeline. Never expose the default database password on a public server.

## Evidence and submission documents

Complete these with actual evidence; do not invent audience feedback, model latency, GPU minutes, costs, consent or experiments:

- `DESIGN.md` — audience/intent, radio-cut test with at least three audience members, near-final test with at least three, feedback and storyboard changes.
- `ARCHITECTURE.md` — stages, contracts, cache keys, retries and fallbacks.
- `EXPERIMENTS.md` — at least ten hypothesis → controlled change → measured result entries.
- `FAILURES.md` — real quota, API, GPU, memory, consistency and language failures, attempts and resolution.
- `COSTS.md` — actual latency, GPU minutes, free-tier observations and list-price equivalent.
- `ETHICS.md` — consent, licences, private-data handling, AI disclosure and provenance.
- `REPORT_TEMPLATE.md` — report structure for assignment 1.

## Quality checks before release

- Listen to the Amharic (or chosen-language) narration; verify pronunciation with a native speaker.
- Confirm subtitle meaning against the narration, and keep text inside vertical safe areas.
- Verify the final music is original/licensed and clearly below narration; listen on phone speakers and headphones.
- Confirm both MP4s are 60–90 seconds, 24 fps, H.264/AAC, with AI end card and platform AI disclosure enabled.
- Obtain consent before any real person's likeness or voice appears. If consent is missing, do not publish that depiction.
- Run `python pipeline/run.py` from a clean clone and confirm no secrets are in Git history.

## Level 1 working foundation

The current release hardens the baseline project structure, storyboard contract validation, fallback pipeline, FFmpeg assembly, PostgreSQL bootstrap, and automated tests. See [`docs/LEVEL1_FOUNDATION.md`](docs/LEVEL1_FOUNDATION.md) for scope, verification commands, limitations, and acceptance checklist. The current automated suite contains 16 tests.

## Existing backend tests

```bash
python -m pip install -r requirements.txt
pytest -q
```

The PostgreSQL/web backend and the CLI pipeline have different purposes. The CLI pipeline is the challenge's reproducible artifact; the web application is an additional workspace and is not required to regenerate the film.

## Level 2 — Complete Heritage Short (real-media mode)

The repository now includes a strict real-media mode that refuses to silently substitute placeholders for images, video, music, or narration. Configure the four provider integrations in `.env` and follow `docs/LEVEL2_REAL_MEDIA_SETUP.md`.

```bash
python pipeline/run.py --require-real-media --no-cache
python pipeline/level2_qa.py
```

A passing technical QA report is necessary but not sufficient for challenge completion. Native-speaker review, rights/consent checks, two audience tests (3 participants each), ten evidence-backed experiments, the final report, walkthrough, repository, and public post remain human evidence tasks. Blank templates are provided under `submission/`; they must not be represented as completed evidence.


## Updated professional tabbed workspace

The web workspace has been redesigned as a responsive, single-shell tabbed studio. It retains the previous Dashboard, Projects, Creative Director, Storyboard, Production, Pipeline, Models, Governance and Operations capabilities, and groups the complete workflow into: Overview; Project Setup; Creative Brief; Script & Storyboard; Characters & Consent; Visuals & Assets; Video Generation; Audio & Narration; Languages & Subtitles; Editing & Delivery; Production Pipeline; Model Registry; Approvals & Quality Gates; Operations & Evidence; Benchmarking & Experiments; Evidence & Audience Review; and Provider & System Setup.

Project production profiles, script plans and experiment records can be stored in the existing `projects.creative_brief` JSON field through `PUT /api/v1/projects/{pid}/configuration`; this does not require a database migration. Evidence uploads are stored in the existing asset register. The evidence checklist in the browser is a working review aid; it is not an independently persisted approval record. Provider credentials remain in `.env` and must never be entered into the browser UI.

The interface is a control and tracking workspace, not a claim that every external model is bundled or active. Real image, video, music and narration generation still requires the provider integrations described in `docs/LEVEL2_REAL_MEDIA_SETUP.md`. The application status and human-evidence limitations in `docs/IMPLEMENTATION_STATUS.md` remain applicable.

## Production frontend build and automatic browser launch

The complete Level 2 workspace (all 17 navigation modules) is built into
`web/dist` as fingerprinted production JavaScript and CSS assets. The build is
offline-capable and uses Node.js built-ins; it does not need `npm install` or a
Vite download. FastAPI serves the compiled application at `/` and its assets
from `/ui/assets/`.

**Windows quick start:** install Python 3.11+ and Node.js 20+, ensure PostgreSQL
is running with the credentials configured in `.env`, then double-click
`start_local_windows_auto_open.bat`. The launcher builds the frontend, prepares
the Python environment and database, starts FastAPI, waits for the health
endpoint, and opens `http://127.0.0.1:8000` in the default browser. Keep the
server console open while using the application.

To rebuild the frontend manually from the project root:

```bat
cd web
npm run build
cd ..
```

The source frontend remains in `web/app.js` and `web/styles.css`; the compiled
assets are generated in `web/dist` and can be recreated at any time.


## Final Battle of Adwa cinema production profile

See `production/FINAL_PRODUCTION_IMPLEMENTATION_REQUIREMENTS.md` for the RTX 4090 / Cloudflare FLUX.2 / Wan 2.2 / ACE-Step 1.5 / Amharic narration / English subtitles / 16:9 1080p production handover. The existing fictional starter storyboard is not a Battle of Adwa script; complete `production/ADWA_RESEARCH_AND_SCREENPLAY_WORKSHEET.md` and human sign-offs before strict generation.


## Cloudflare FLUX production setup

See [`docs/CLOUDFLARE_FLUX_IMAGE_SETUP.md`](docs/CLOUDFLARE_FLUX_IMAGE_SETUP.md) for credentials, model selection, character-reference support, connectivity testing, retries, and Wan input validation. Run `python pipeline/test_cloudflare.py --generate-test-image` to verify a real image inference call.
