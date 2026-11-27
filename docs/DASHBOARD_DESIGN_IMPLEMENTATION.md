# Dashboard design implementation

This update implements the supplied dashboard concept in the integrated web UI.

## What changed
- Added a persistent full module sidebar listing every existing navigation section.
- Added top quick-navigation tabs for frequently used areas.
- Rebuilt the Overview dashboard with hero panel, live project count and project list, module and production-gate KPIs, workflow visualization, system/provider shortcut, workflow coverage and workspace shortcuts.
- Applied responsive dark navy production styling inspired by the supplied visual concept.
- Kept all pre-existing view bodies, API routes, form IDs, handlers, upload controls, approval actions, pipeline stages, evidence checklist, model registry, provider setup and operational tools.

## Notes
- Project counts and project names are rendered from the existing projects API.
- The production trend graphic is explicitly illustrative; it is not represented as actual measured production history.
- Demo mode is displayed as a product mode label. Configure providers and AI_MODE in `.env` for live provider workflows.
