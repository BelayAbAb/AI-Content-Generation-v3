# Level 2 — Real media setup and acceptance

Level 2 is not complete until a real, reviewed 60–90 second film and all challenge evidence exist. The demo pipeline is intentionally retained for development, but it must not be submitted as genuine AI media.

## 1. Replace the sample story

`storyboard.json` is a fictional starter called **The Road to the Market**. Replace it with a story you have permission to tell. Confirm facts, names, locations, photographs, voice rights, and any likeness consent with the people concerned. Have a native Amharic speaker review every narration line and its English subtitle.

## 2. Configure all four live provider integrations

Copy `.env.example` to `.env`, then configure credentials and endpoints supplied by your chosen services. Do not commit `.env`.

- Images: `IMAGE_PROVIDER=cloudflare`, `CLOUDFLARE_ACCOUNT_ID`, `CLOUDFLARE_API_TOKEN`, and a currently available image model.
- Video: `VIDEO_PROVIDER=wan_http`, `WAN_API_URL`. This must be a reachable HTTP wrapper around your deployed Wan 2.2 inference service. The wrapper must return `video_base64` or `video_url` and accept the documented JSON contract in `pipeline/shots.py`.
- Music: `MUSIC_PROVIDER=ace_http`, `ACE_STEP_API_URL`. The wrapper must return `audio_base64` and a model field.
- Narration: `NARRATION_PROVIDER=gemini`, `GEMINI_API_KEY`, and a currently supported TTS model/voice.

Wan 2.2 and ACE-Step are separately installed model services; neither their repositories nor model weights are bundled in this project. Follow `docs/WAN22_ACE_STEP_INTEGRATION.md` for installation and configuration. Verify current model availability, hardware requirements, licensing, quotas, and costs before use. Never paste API keys into source files or reports.

## 3. Run strict real-media production

```bash
python pipeline/run.py --validate-only
python pipeline/run.py --require-real-media --no-cache
```

Strict mode checks provider configuration before starting and prohibits silent/image/video fallbacks. It will stop if a provider fails. Fix the provider issue and rerun the affected stage, then assemble:

```bash
python pipeline/run.py --only keyframes --require-real-media --no-cache
python pipeline/run.py --only shots --require-real-media --no-cache
python pipeline/run.py --only music --require-real-media --no-cache
python pipeline/run.py --only narration --require-real-media --no-cache
python pipeline/run.py --only assemble --require-real-media
```

Run order matters: storyboard -> keyframes -> shots -> music -> narration -> assemble. The sample implementation's stage selection is sequential, so use the full command first where possible.

## 4. Run strict acceptance checks

Install FFmpeg including `ffprobe`, then run:

```bash
python pipeline/level2_qa.py
```

A PASS requires provider-success records, real image files, generated shot MP4s, non-silent narration and music, and both 60–90 second final exports at the required resolutions. A PASS does not replace human creative, language, rights, or audience review.

## 5. Evidence that must be collected by people

- Two separate audience tests, each with at least three participants (six responses total).
- At least ten completed experiments with prompts, model/version, settings, seeds, output links, evaluation, measured latency, GPU time, and actual cost.
- Native-speaker review of Amharic narration and subtitles.
- Consent and rights evidence for all real people and assets.
- A maximum five-minute walkthrough demonstrating regeneration of one shot only.
- Final report, public repository, public post, and links that open without login.

Templates are in `submission/`. They are blank evidence-collection templates and are not proof that the activities have happened. Do not invent participants, scores, costs, GPU minutes, licences, or experiment outcomes.
