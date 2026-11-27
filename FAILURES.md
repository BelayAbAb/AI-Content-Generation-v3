# Failure journal

Record actual failures, timestamps, provider/model versions, exact error (redact tokens), attempts and resolution. Do not invent failures. A fallback is not the same as a successful generation.

| Date/time (EAT) | Stage/provider | Symptom and evidence | Attempts | Resolution / workaround | Remaining limitation |
|---|---|---|---|---|---|
| Pending | Pending | Pending | Pending | Pending | Pending |

## Known fallback behaviour in this repository
- No image credentials: placeholder PPM keyframes are created and logged as `fallback`.
- No Wan endpoint: a fallback marker is created; FFmpeg animates the keyframe using a slow Ken Burns effect.
- No ACE-Step endpoint: a silent score WAV is created and logged as `fallback`.
- No Gemini TTS key: silent per-shot WAV timing placeholders are created and logged as `fallback`.

These defaults are intentionally explicit so a clean clone can exercise the pipeline without credentials. They do not meet the final film requirement. Resolve all fallback states before submission.

## Build-environment observation (24 November 2026)
- **Stage:** Keyframes, moving shots, music and narration.
- **Symptom:** No provider credentials/endpoints were configured in the packaging environment, so external media-generation calls could not be attempted.
- **Attempts:** No remote request was made; the CLI recorded explicit fallback statuses in `runs.jsonl`.
- **Workaround:** Placeholder keyframes, Ken Burns assembly fallback and silent WAV placeholders allowed the full 63-second edit/export code path to be smoke-tested.
- **Remaining limitation:** This validates orchestration and FFmpeg assembly only. It does not validate visual quality, Amharic speech, original score generation or Wan temporal consistency.
