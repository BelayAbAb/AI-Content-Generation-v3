# Level 2 — Professional Tabbed UI Update

This update redesigns the existing web workspace into a responsive professional single-screen shell with a persistent left navigation and dedicated workflow tabs. It retains the prior dashboard, projects, creative direction, storyboard, production jobs, pipeline, model registry, governance and operations capabilities.

Additional tabs surface project configuration, script planning, characters and consent, visual assets, video generation, audio/narration, localization, editing/delivery, benchmarking, audience/release evidence, and provider/system setup.

## Technical changes

- Replaced the prior compact UI with a responsive tabbed interface in `web/app.js` and `web/styles.css`.
- Added `PUT /api/v1/projects/{pid}/configuration`, storing production profile, script plan and experiment metadata in the existing `Project.creative_brief` JSON column. No database migration is required.
- Kept existing FastAPI endpoints and existing database models intact.
- Added `docs/PROFESSIONAL_TABBED_WORKSPACE.md` as the navigation and usage guide.

## Verification performed

- Python compilation: passed.
- Browser JavaScript syntax check (`node --check web/app.js`): passed.
- Automated test suite with SQLite test database: 18 passed.
- FastAPI smoke test: homepage, static UI, project creation and project configuration persistence passed.

## Boundaries

The UI does not bundle external foundation models. Configure real providers in `.env` as described in `LEVEL2_REAL_MEDIA_SETUP.md`. Evidence checkboxes are browser-local; upload supporting evidence to persist files in the project asset register. A file upload does not itself constitute approval. The existing Level 2 human evidence, rights, consent and real-media QA requirements remain unchanged.
