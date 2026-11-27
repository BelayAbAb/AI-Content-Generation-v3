# Ethiopian Historical Film — Production Configuration & Implementation Plan

## Purpose and preservation rule

This is an additive production profile for the existing AI Film Studio Level 2 project. It does not remove or replace the web studio, PostgreSQL backend, CLI pipeline, storyboard contract, model routing, approvals, assets, audit/cost/failure records, evidence documents, tests, or existing startup scripts. The profile is stored in `production/ethiopian_historical_1080p.profile.json`; its environment template is `production/ethiopian_historical_1080p.env.example`.

## Important source-project findings

1. The root `storyboard.json` is currently **The Road to the Market**, a fictionalised family-memory story. It is not a verified historical film. It must not be represented as an Ethiopian historical event. Select the historical person, period, event, or place before writing a factual screenplay.
2. Its eight shot durations total 63 seconds. `project.duration_seconds` is 70, while `timeline.total_duration_seconds` is 63. Set both duration fields to the exact sum of approved shot durations before rendering.
3. The existing CLI pipeline runs script, keyframes, moving shots, music, narration, assembly. It creates explicit demo placeholders when providers are absent. Demo outputs are not a finished AI film.
4. The existing output settings include both 16:9 and 9:16. Keep 16:9 (1920x1080) as the cinema master and retain 9:16 (1080x1920) as an optional promotional cut to preserve existing QA expectations.
5. The existing Wan HTTP adapter sends a local `image_path` string. A remote Wan service cannot access a local Windows path unless both machines share the same storage. Change the adapter contract to upload image bytes/base64 or use authenticated shared object storage.
6. The existing ACE-Step adapter expects a synchronous `{audio_base64, model}` response. ACE-Step 1.5's documented REST workflow is asynchronous: submit a task, poll its task status, then download the generated audio. Implement that adapter before selecting `MUSIC_PROVIDER=ace_http`.
7. Wan2.2 TI2V-5B is documented for 720p at 24fps, not native 1080p. Generate at 720p and upscale to 1920x1080 in FFmpeg for the 1080p delivery target, or choose a separately validated native-1080p hosted service. Do not claim the source generation was native 1080p.
8. Gemini TTS lists Amharic support, but pronunciation and prosody must be checked with a native Amharic speaker. Generate a 10–15 second sample and approve it before rendering all narration.

## Target master settings

- Primary master: 1920x1080, 16:9, 24 fps, MP4/H.264, yuv420p, AAC stereo, 48 kHz.
- Secondary social cut: 1080x1920, 9:16, 24 fps (retain existing pipeline output).
- Runtime: 60–90 seconds for the pilot; recommended target 70 seconds. The sum of all shot durations, `project.duration_seconds`, and `timeline.total_duration_seconds` must agree.
- Narration: Amharic (`am-ET`). Subtitles: English (`en`) in SRT.
- Audio: original/licensed music, narration intelligibility, ducking, loudness review, no silent placeholders.

## Implementation phases

### Phase 1 — Historical research and story approval

- User selects a historical subject: named person, event, dynasty/period, location, and intended audience.
- Build a source register with source title, author/institution, date, URL/archive reference, page/section, and the exact claim supported.
- Separate documented facts, reasonable interpretation, and dramatic invention. Label dramatized dialogue/scenes.
- Obtain permission for copyrighted archival images, recordings, music, and any identifiable living person's likeness/voice.
- Approve a factual treatment before screenplay generation.

### Phase 2 — Screenplay and storyboard

- Create 8–10 shots for a 60–90 second pilot. Each shot needs purpose, visual prompt, motion prompt, negative prompt, Amharic narration, English subtitle, music cue, seed, and character IDs.
- Set all shot durations to total exactly 70 seconds (or another approved 60–90 second runtime).
- Update both project and timeline duration fields to the same total.
- Keep a source citation ID on each historical claim/scene in the research register; do not rely on the image model to produce historically correct objects.

### Phase 3 — Character and visual continuity

- Create one approved character reference sheet for each recurring character.
- Lock age range, facial features, hair, costume, props, location, time of day, palette, and camera language.
- Use a provider/model that explicitly supports reference-image conditioning, or use a tested ComfyUI workflow (e.g. IP-Adapter/LoRA where suitable). Do not assume a text-to-image endpoint preserves identity just because the prompt mentions a reference image.
- Review every keyframe for anachronisms, anatomy, costume, architecture, weapons/tools, and generated text before video generation.

### Phase 4 — Media provider integration

- Images: Cloudflare FLUX model or a compatible image provider. Confirm actual response bytes, model terms, image dimensions, and whether reference conditioning is supported.
- Video: Wan2.2 TI2V-5B or a validated hosted service. For the local Wan route, implement a secure adapter that transfers the keyframe file to the inference host and returns a downloadable MP4. Validate duration, codec, fps, and dimensions.
- Narration: Gemini TTS using Amharic. Test multiple voices and punctuation; approve a short native-speaker sample. Convert returned audio according to its actual MIME/sample-rate metadata, not an assumed format.
- Music: ACE-Step 1.5. Implement async task creation, polling, timeout/retry handling, and result download. Confirm output is instrumental if requested and retain model/licence/provenance metadata.
- Assembly: FFmpeg + FFprobe. Use font files that support Ethiopic script if Amharic text is burned into picture; English subtitle SRT should be reviewed separately.

### Phase 5 — Real-media preflight and rendering

1. Copy the selected settings from the env template into the root `.env`; keep all credentials private.
2. Verify FFmpeg and FFprobe: `ffmpeg -version` and `ffprobe -version`.
3. Verify provider credentials and make one short test request to each provider.
4. Validate the storyboard: `python pipeline/run.py --validate-only`.
5. Preview stage order: `python pipeline/run.py --dry-run`.
6. Render only after all providers pass: `python pipeline/run.py --require-real-media --no-cache`.
7. Do not use `--require-real-media` until the Wan and ACE-Step adapters are actually deployed and their response contracts match.

### Phase 6 — Quality assurance and release

- Run `python pipeline/level2_qa.py` and inspect `submission/evidence/level2_qa_report.json`.
- Listen to every Amharic line with a native speaker; verify names, dates, pronunciation, pacing, and meaning.
- Compare every English subtitle against the approved Amharic narration.
- Review shot-to-shot identity, costume, lighting, location, geography, period details, camera motion, and transitions.
- Check audio peaks, clipping, intelligibility, music level, and synchronization.
- Use FFprobe to verify final 1920x1080/24fps H.264/AAC master and optional 1080x1920 social cut.
- Check the final export contains no demo placeholder, silent narration, silent score, failed shot marker, or unlicensed asset.
- Preserve the original storyboard, approved version, source register, consent records, model IDs, prompt/seed log, cost/latency log, and final export manifest.

## Acceptance checklist

- [ ] Historical subject and time period selected by the filmmaker.
- [ ] Claims backed by reliable historical sources.
- [ ] Screenplay and narration approved.
- [ ] Storyboard schema passes; shot sum, project duration, and timeline duration match.
- [ ] Character and visual reference sheets approved.
- [ ] All keyframes reviewed for historical accuracy.
- [ ] Wan service can receive keyframes and returns valid MP4 files.
- [ ] ACE-Step async API adapter submits, polls, and downloads valid audio.
- [ ] Amharic TTS sample approved by a native speaker.
- [ ] English subtitles reviewed and synchronized.
- [ ] FFmpeg and FFprobe available.
- [ ] Real-media mode completes without fallbacks.
- [ ] QA report passes and final export is checked manually.
- [ ] All existing application modules and original tests remain available.

## Commands

```powershell
# Validate the storyboard without generating media
python pipeline/run.py --validate-only

# Preview the stage plan
python pipeline/run.py --dry-run

# Generate only after all real providers/adapters are working
python pipeline/run.py --require-real-media --no-cache

# Run final technical QA
python pipeline/level2_qa.py

# Run the existing application test suite
pytest -q
```

## Provider references

- Cloudflare FLUX.1 schnell: https://developers.cloudflare.com/workers-ai/models/flux-1-schnell/
- Gemini speech generation and language support: https://docs.cloud.google.com/gemini-enterprise-agent-platform/models/text-to-speech/overview
- Wan2.2 official repository and model/runtime instructions: https://github.com/Wan-Video/Wan2.2
- ACE-Step 1.5 official repository: https://github.com/ace-step/ACE-Step-1.5
- ACE-Step 1.5 REST API: https://github.com/ace-step/ACE-Step-1.5/blob/main/docs/en/API.md

