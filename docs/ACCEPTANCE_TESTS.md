# Acceptance test execution status

The SRS v3.1 defines 28 acceptance tests. This report distinguishes tests exercised locally from tests that need real providers, media, hardware or human reviewers.

| Test | SRS acceptance | Current evidence/status |
|---:|---|---|
| 1 | Create project | PASS — existing API unit test |
| 2 | Generate creative brief | PARTIAL — baseline endpoint; real quality and approval workflow require provider/human review |
| 3 | Generate storyboard | PASS — contract generation/validation unit test; full production contract coverage remains partial |
| 4 | Generate keyframes | BLOCKED — requires configured ComfyUI workflow/model and approved real image assets |
| 5 | Generate video | BLOCKED — no video provider adapter/model bundled |
| 6 | Generate soundtrack | BLOCKED — no live music engine configured |
| 7 | Generate narration | BLOCKED — no live TTS engine configured |
| 8 | Assemble 60–90 second film | PARTIAL — FFmpeg clip assembly smoke-tested; duration and full editorial QA not yet acceptance-tested |
| 9 | Export 9:16 and 16:9 | PARTIAL — FFmpeg 9:16 smoke test passed; both production aspect ratios require full integration test with real clips |
| 10 | Selective regeneration | BLOCKED — dependency graph and selective asset regeneration not complete |
| 11 | Model fallback | BLOCKED — fallback orchestration/compatibility/licence enforcement not complete |
| 12 | Cost calculation | PARTIAL — basic cost ledger exists; provider invoices/actual cost reconciliation not verified |
| 13 | Failure journal | PARTIAL — basic failed-job record exists; full recovery engine not verified |
| 14 | Project recovery | BLOCKED — durable queue/checkpoint and restore drill not implemented |
| 15 | Afaan Oromo production | BLOCKED — language quality and reviewer test required |
| 16 | Tigrinya production | BLOCKED — language quality and reviewer test required |
| 17 | Somali production | BLOCKED — language quality and reviewer test required |
| 18 | Original song | BLOCKED — live music/lyrics workflow not configured |
| 19 | Lyric video | BLOCKED — synchronised lyric pipeline not implemented |
| 20 | Model benchmark | BLOCKED — experiment runner/reporting incomplete |
| 21 | Blind evaluation | BLOCKED — five independent reviewers and immutable experiment process required |
| 22 | CLI | BLOCKED — full lifecycle CLI not implemented |
| 23 | MCP | BLOCKED — MCP server not implemented |
| 24 | Family studio | BLOCKED — guided Family Studio not implemented |
| 25 | LoRA | BLOCKED — training/evaluation pipeline not implemented |
| 26 | Audience analytics | BLOCKED — publication connectors and metrics workflow not implemented |
| 27 | Governance | PARTIAL — audit/approval/consent primitives; licence registry and enterprise security incomplete |
| 28 | Operations dashboard | PARTIAL — basic status/cost/failure endpoints; GPU telemetry and scheduling incomplete |

## Local checks performed for this release

- `python -m compileall -q app tests migrations` — passed.
- `DATABASE_URL=sqlite:////tmp/filmstudio_phase1_test.db pytest -q` — 6 tests passed.
- Alembic baseline migration on a clean SQLite test database — passed. PostgreSQL migration must be verified in the target Docker/PG environment.
- FFmpeg smoke test created a 9:16 H.264 MP4 from a generated one-second test clip — passed.
- FastAPI route registration and SQLite API integration test for project creation, pipeline initialisation, sequential completion of all 11 stages, and persisted workflow retrieval — passed.
- `node --check web/app.js` — passed.

These checks are not a production security review, GPU benchmark, provider integration test, disaster-recovery test, or full SRS acceptance sign-off.
