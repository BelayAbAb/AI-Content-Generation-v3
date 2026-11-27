# Phase 1 Technical Foundation — implementation and verification status

This release adds an auditable end-to-end production workflow to the existing PostgreSQL/FastAPI foundation. It is a **Phase 1 development release**, not a claim that every external AI provider or every SRS v3.1 module is production-certified.

## End-to-end workflow now represented in the application

1. Concept
2. Script
3. Storyboard
4. Characters
5. Images / keyframes
6. Video / motion
7. Music and narration
8. Multilingual production
9. Editing
10. Quality assurance
11. Final MP4

Pipeline runs and stage completion evidence are persisted in PostgreSQL. Stages are sequential: a stage cannot be marked complete until its predecessor is complete. The six SRS gates are implemented as objective preflight checks plus separate human approval records:

| Gate | SRS name | Current automated checks | Human decision |
|---|---|---|---|
| 1 | Story approval | Storyboard exists and contains shots | Required |
| 2 | Visual approval | Registered, non-simulated image/keyframe assets | Required |
| 3 | Motion approval | Registered, non-simulated video assets | Required |
| 4 | Audio approval | Registered, non-simulated audio assets | Required |
| 5 | Final film approval | Editing and final MP4 stage completed | Required |
| 6 | Publication approval | Final MP4 exists; rights/privacy evidence remains a human control | Required |

## Media assembly

- FFmpeg export endpoint concatenates approved, non-simulated video clips and optionally adds the supplied final mixed audio track.
- Exports support 16:9 (1920×1080) and 9:16 (1080×1920), H.264 MP4, 24 fps, yuv420p and fast-start metadata.
- Media assets must be uploaded, registered, and explicitly approved before export.
- The export does not publish the film and does not imply Gate 5 or Gate 6 approval.

## SRS coverage — honest status

| SRS priority/module | Status in this release |
|---|---|
| P0 MOD-01 Creative intelligence | Baseline; concept/brief and human direction approval. Advanced narrative evaluation remains incomplete. |
| P0 MOD-02 Storyboard | Baseline; contract validation, versions and rollback. Full production-contract coverage remains incomplete. |
| P0 MOD-03 Model gateway | Partial; demo and OpenAI-compatible text, ComfyUI image adapter seam. Provider health, robust fallback and all task adapters remain incomplete. |
| P0 MOD-04 Keyframe engine | Integration foundation; ComfyUI workflow required. Not a bundled image model. |
| P0 MOD-05 Video engine | Not a bundled live generator; requires a configured/licensed video provider or local model worker. |
| P0 MOD-07 Audio intelligence | Not a bundled live music/TTS/SFX generator; requires configured engines/providers. |
| P0 MOD-09 Editing | FFmpeg clip assembly/export implemented for uploaded approved clips; full non-linear timeline editor and advanced transitions remain incomplete. |
| P0 MOD-10 QA | Six gate checks and human approval records implemented as initial preflight; perceptual/continuity/sync/rights QA is not complete. |
| P0 MOD-16 Operations | Basic budget, cost and failure records; durable distributed queue, GPU scheduler, metrics and recovery remain incomplete. |
| P1 MOD-06 Character/LoRA | Character and consent records only; LoRA training/identity evaluation incomplete. |
| P1 MOD-08 Multilingual | Language registry only; translation, TTS, ASR and pronunciation validation incomplete. |
| P1 MOD-11 Benchmarking | Partial foundation; full blind experiments/statistics incomplete. |
| P1 MOD-15 Governance/security | Approval/audit/consent primitives; enterprise RBAC/MFA, licence verification and consent revocation hardening incomplete. |
| P2 MOD-12 CLI/API/MCP | REST API/OpenAPI via FastAPI; full CLI/MCP tool suite incomplete. |
| P2 MOD-13 Family Studio | Not implemented. |
| P2 MOD-14 Audience intelligence | Not implemented. |

## External prerequisites for a real film

The application does not bundle foundation models. Actual image, video, music, narration and translation generation requires provider credentials or local model deployments, hardware, provider-specific workflow configuration, licence review and cost limits. Demo outputs are simulated and cannot pass production media gates or be exported as production media.

## Database changes

Alembic migration support is included. Run `alembic upgrade head` after configuring `DATABASE_URL`. PostgreSQL Docker volume persistence remains enabled. Backups and restore drills must be configured and tested in the deployment environment before production use.

## Verification status

Automated source syntax checks and local unit tests are included in the release verification report. A successful local test does not prove external provider connectivity, GPU performance, security penetration resistance, backup recovery, or the SRS acceptance tests requiring real media and human reviewers.

## Heritage Short challenge workflow (added 24 November 2026)

The repository now includes a separate reproducible CLI pipeline driven by `storyboard.json` and `schema/storyboard.schema.json`. It has the script/validation, reference sheet + keyframes, moving shots, music, narration and assembly stages; local SHA-256 cache metadata; up to three retries for network adapters; a `runs.jsonl` call/fallback journal; an English SRT; radio-cut checkpoint; score ducking; loudness normalisation; AI end card; and 9:16 / 16:9 MP4 export.

**Verified locally:** storyboard validation; 8-shot / 63-second sample contract; reference/keyframe cache hits on an unchanged rerun; 16 automated tests pass with SQLite; Python compilation and web JavaScript syntax checks pass; FFmpeg generated 63-second H.264/AAC outputs at 1080×1920 and 1920×1080, 24 fps, plus a radio-cut MP4.

**Not verified / not included:** no live Gemini, Cloudflare, Wan 2.2 or ACE-Step credentials were configured in the build environment. The smoke test therefore used labelled placeholders and silent audio. No real model-generated film was produced. Wan and ACE-Step are exposed through documented HTTP adapter contracts; the user still needs to deploy those models on an available GPU service and implement/host the thin endpoint wrapper. The optional Cloudflare reference-image input depends on the selected model accepting image conditioning. Free-tier quotas, current model IDs, licences, Amharic TTS quality and GPU minutes must be checked and measured by the user.

**Human evidence still required:** replace the fictional sample with a true, permitted family story; obtain consent for any identifiable real person; listen to narration with a native speaker; complete both audience tests with at least three people each; fill ten evidence-backed experiments; measure costs/GPU minutes; create the five-minute walkthrough and public post; publish the repository and film links. `DESIGN.md`, `EXPERIMENTS.md`, `FAILURES.md`, `COSTS.md`, `ETHICS.md`, and `REPORT_TEMPLATE.md` are included as evidence templates and must not be represented as completed research.


## Level 1 foundation hardening (24 November 2026)

The Level 1 foundation is now explicitly documented in `docs/LEVEL1_FOUNDATION.md`. The storyboard contract includes a sequential timeline declaration; the CLI validates character references, required shot fields, narration-language declaration, frame rate and timeline total before starting a stage. The CLI supports `--validate-only`, `--dry-run`, `--status` and a working `--no-cache` switch. PostgreSQL bootstrap now respects existing `.env` connection settings, preserves provider credentials and creates the application database only when absent. The test suite was expanded to 16 tests.

The verified FFmpeg exports are fallback-media smoke-test outputs, not evidence of genuine AI-generated visuals, narration or music. The PostgreSQL bootstrap logic was unit-tested for configuration preservation, but a live connection to the user's PostgreSQL server remains a machine-specific verification step.

## Level 2 — Heritage Short status (24 November 2026)

| Requirement | Current status | Evidence / blocker |
|---|---|---|
| Strict real-media mode | Implemented | `--require-real-media` rejects missing provider configuration and prohibits fallback after provider failures |
| Live image generation | Adapter present; not verified live | Cloudflare credentials and current model must be supplied |
| Live video generation | HTTP adapter present; not verified live | User must deploy/provide Wan 2.2 wrapper endpoint |
| Live music generation | HTTP adapter present; not verified live | User must deploy/provide ACE-Step wrapper endpoint |
| Live narration | Gemini TTS adapter present; not verified live | API key, supported model/voice and Amharic review required |
| Final real film | Not completed | Requires all live media and human review |
| Technical media QA | Implemented, not yet passed on real media | `python pipeline/level2_qa.py` |
| Ten experiments | Template provided; not completed | `submission/experiments.csv` |
| Two audience tests / six participants | Template provided; not completed | `submission/audience_tests.csv` |
| Final report | Template provided; not completed | `submission/HERITAGE_SHORT_REPORT.md` |
| Walkthrough/publication | Not completed | Human recording and public links required |

The package must not be described as a completed Level 2 submission until the real-media QA report passes and all human evidence tasks are completed.


## Minimum Battle of Adwa live-production task tracking (25 November 2026)

The minimum 20-task production checklist is maintained in `docs/LIVE_PRODUCTION_CHECKLIST.md`. Task 6 (prepare synchronized English subtitles/SRT) is marked complete based on project-owner confirmation. This is a task-tracking status, not independent verification that the SRT artifact is present or synchronized; retain the approved SRT with production assets and verify it against final narration during assembly. The remaining 19 tasks are open. This checklist does not change the previously recorded provider-verification status and does not claim that a live film has been generated.


## Windows live-production installer update

Added `install_live_production_windows.bat` and `tools/install_live_production.py` to prepare isolated environments for the Film Studio backend, official Wan 2.2 CLI, and ACE-Step 1.5. The Wan adapter now has an installation path aligned to its actual `generate.py` contract; the installer does not substitute ComfyUI for the official repository. Added ACE-Step service startup and strict real-media launch scripts, documented the Windows workflow, and corrected the Cloudflare connectivity test query parameter. The installer preserves third-party secrets and leaves all human approval gates at `0`; actual provider connectivity, model inference, and a completed film still require execution on the user's RTX 4090 machine with valid credentials.
