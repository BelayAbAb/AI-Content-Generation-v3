# Architecture — Heritage Short Pipeline

## Contract-first design

`storyboard.json` is the sole creative contract shared by stages. `schema/storyboard.schema.json` uses JSON Schema 2020-12. `pipeline/common.py::load_story()` validates the JSON Schema plus cross-field constraints (unique shot IDs, valid shot duration, total runtime). A stage should not read hidden prompt state from another stage; it reads the storyboard and explicitly named prior-stage artifacts.

## Stage graph

```text
storyboard.json + schema
          |
        script (validate / timing summary)
          |
   +------+-------+----------+
   |              |          |
keyframes       music     narration
   |
moving shots (Wan endpoint or Ken Burns fallback)
   |              |          |
   +--------------+----------+
                  |
        assembly (FFmpeg)
                  |
       vertical + horizontal MP4
```

The orchestration order is deterministic: script → keyframes → moving shots → music → narration → assembly. Keyframes, music and narration are separate branches logically; they are run sequentially for predictable logs and simple local reproduction.

## Stage contracts

| Stage | Reads | Writes |
|---|---|---|
| Script | Storyboard + schema | `outputs/script_summary.json` |
| Keyframes | Creative direction, generated character/style reference sheet, shot visual prompt, seed | `outputs/keyframes/<shot_id>.*` |
| Moving shots | Motion prompt, keyframe path, duration, seed | Video clip or explicit `.fallback.json` marker |
| Music | Global music prompt, cues, duration | `outputs/music/score.wav` |
| Narration | Per-shot narration, language, voice, style | `outputs/narration/<shot_id>.wav` |
| Assembly | Keyframes/clips, narration, score, subtitle lines, delivery config | SRT, mix, end card and 9:16/16:9 MP4s |

## Caching and invalidation

Each stage computes SHA-256 over the inputs that should affect its output. The cache is `.cache/<stage>/<hash>.json`; a hit is accepted only if all referenced output files still exist. A shot key includes its prompt, seed, style/reference context and provider setting. Music and narration have independent keys. Changing one shot does not invalidate unrelated shot assets. Delete `.cache/` to force a clean regeneration. Cache is local and is not shared between machines.

## Retries and failure handling

Network generation calls use up to three attempts with exponential backoff (1s, 2s). A failed optional provider is recorded in `runs.jsonl` with `status=fallback` and a reason. Keyframes/reference sheets use a generated placeholder, moving shots use a documented Ken Burns fallback, and missing music/narration uses silence placeholders. These fallbacks keep the code path inspectable; they are not acceptable substitutes for the final film deliverables. The assembly stage must be reviewed for placeholder markers before publication.

## Observability

Every external generation attempt appends one JSON object to `runs.jsonl`: UTC timestamp, stage, provider, model, request parameters, seed, measured latency, reported cost (zero only when no charge is known or a demo path is used), status and error. Do not write secrets or private family information to logs. GPU minutes and list-price equivalents must be added to `COSTS.md` from actual provider/runtime evidence; the pipeline cannot infer remote GPU queue time by itself.

## Media assembly

FFmpeg produces 24 fps H.264/yuv420p video in 9:16 and 16:9. The soundtrack concatenates per-shot narration, pads/trims each segment to the storyboard duration, sidechain-compresses the score under voice, mixes the tracks and applies a -14 LUFS / -1 dBTP loudness target. English subtitles are burned in and a visible AI end card is overlaid for the final three seconds. FFmpeg must be installed locally with `libass` and `drawtext` support.

## Security and ethics

Provider credentials are environment variables in `.env`, which is gitignored. Never commit `.env`, tokens, private recordings or consent forms. Record consent status and model/output licences in `ETHICS.md`. The sample character is fictionalised; replace it only with properly consented material.
