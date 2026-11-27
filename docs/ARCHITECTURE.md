# Architecture

Aligned to SRS v3.1 five layers:
1. User experience: integrated web UI, React/TypeScript source, REST API and CLI foundation.
2. Creative intelligence: director/brief and storyboard workflow; specialised agents are bounded service responsibilities.
3. AI orchestration: model registry, Economy/Quality/Balanced/Research routing, job lifecycle, budget guard and adapters.
4. Generation/evaluation/production: image/video/audio task boundaries, assets, validation and export manifest.
5. Data/governance/operations: SQLAlchemy persistence, approvals, consent, audit, cost and failure records.

A modular monolith is intentionally used for initial deployment, consistent with SRS Section 3.5. Move generation workers into separate services when workload justifies it.
