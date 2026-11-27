# Professional Tabbed Workspace

## Navigation

1. Overview — workspace summary and quick links.
2. Project Setup — create projects and save aspect ratio, resolution, frame rate and budget profile.
3. Creative Brief — submit concept, genre, audience, duration, style, tone and languages; approve direction.
4. Script & Storyboard — save the script plan, generate storyboard, validate it and inspect versions.
5. Characters & Consent — register character descriptions and consent scope.
6. Visuals & Assets — upload and inspect references, images, clips, audio and documents.
7. Video Generation — submit image/video generation jobs with motion prompts.
8. Audio & Narration — submit music, sound and narration jobs.
9. Languages & Subtitles — register language versions and review status.
10. Editing & Delivery — create export manifests and request pipeline MP4 export.
11. Production Pipeline — initialise runs, complete stages and evaluate/approve six quality gates.
12. Model Registry — inspect configured model metadata.
13. Approvals & Quality Gates — record formal human gate decisions.
14. Operations & Evidence — inspect costs, failures, audit events and asset/character registers.
15. Benchmarking & Experiments — save a project experiment record and submit a test job.
16. Evidence & Audience Review — upload audience, rights, language, experiment and walkthrough evidence. Checklist ticks in the browser are local only.
17. Provider & System Setup — review provider environment variables and check API health. Secrets belong in `.env`, never in the browser.

## Configuration storage

`PUT /api/v1/projects/{pid}/configuration` stores production profiles, script plans and experiment records in the existing `Project.creative_brief` JSON field. This is backward-compatible with the existing database schema.

## Important limitations

- Provider setup is documented in the UI; this page does not collect or persist secret credentials.
- Provider credentials and endpoint availability must be configured and tested separately.
- Uploaded files are registered as project assets; uploading alone does not approve an asset.
- The application must not represent demo/fallback media as genuine AI-generated output.
- Human review, rights/consent, audience tests, ten evidence-backed experiments and final technical QA remain required for Level 2 completion.
