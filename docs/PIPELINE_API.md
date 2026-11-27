# Production pipeline API

All endpoints use `/api/v1` and require the configured bearer key when `APP_API_KEY` is set.

- `POST /projects/{project_id}/pipeline` — initialise a pipeline (JSON: `{"concept":"..."}`).
- `GET /projects/{project_id}/pipeline` — list project runs.
- `POST /pipeline/{run_id}/stages/{stage_id}/complete` — record stage completion (JSON: `{"artifacts":[],"notes":"evidence"}`). Stage IDs: `concept`, `script`, `storyboard`, `characters`, `images`, `video`, `music_narration`, `multilingual`, `editing`, `quality_assurance`, `final_mp4`.
- `POST /pipeline/{run_id}/gates/{1..6}/evaluate` — execute objective preflight checks and persist result.
- `POST /pipeline/{run_id}/gates/{1..6}/approve` — record a named human decision after objective checks pass (JSON: `{"reviewer":"...","decision":"approved","comment":"..."}`).
- `POST /assets/{asset_id}/approve` — approve a genuine uploaded asset (JSON: `{"reviewer":"..."}`). Demo/simulated assets are rejected.
- `POST /pipeline/{run_id}/export/mp4` — assemble approved video and optional audio (JSON: `{"aspect":"16:9"}` or `{"aspect":"9:16"}`).

Assets are uploaded using the existing `POST /assets/upload?project_id=...&kind=video` endpoint with multipart form data. Supported audio kinds include `audio`, `music`, `narration`, and `sound`; visual kinds include `image` and `keyframe`. The final audio should be a pre-mixed track. Export uses only approved, non-simulated assets.
