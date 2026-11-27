# Heritage Short submission checklist

**Challenge deadline stated in the brief:** Thursday, 26 November 2026, 23:59 East Africa Time (EAT).

## Codebase and report — assignment 1
- [ ] Public GitHub repository; no secrets in current files or Git history.
- [ ] `python pipeline/run.py` (or `make film`) regenerates from storyboard.
- [ ] Schema validates before every run.
- [ ] Stage caches and single-shot regeneration demonstrated live.
- [ ] `runs.jsonl` contains each model attempt, parameters, seed, latency, cost and status.
- [ ] `DESIGN.md` records two audience tests, at least three participants each, and storyboard changes.
- [ ] `EXPERIMENTS.md` contains at least ten completed evidence-backed experiments.
- [ ] `FAILURES.md`, `COSTS.md`, `ETHICS.md`, `ARCHITECTURE.md` completed from actual work.
- [ ] Report completed using `REPORT_TEMPLATE.md`.

## Film and communication — assignment 2
- [ ] Film duration 60–90 seconds.
- [ ] Vertical 9:16 MP4 and horizontal 16:9 MP4 exported.
- [ ] Narration is in the selected language; native speaker has checked pronunciation.
- [ ] English subtitles are accurate and readable in vertical safe area.
- [ ] Original score is ducked under narration; final loudness checked.
- [ ] AI end card is visible; platform AI disclosure enabled.
- [ ] Real-person face/likeness/voice has documented consent in `ETHICS.md`.
- [ ] Walkthrough video is no more than five minutes and demonstrates regenerating one shot only.
- [ ] Public post explains the story, why it matters and one thing learned.
- [ ] Links open without login.

Do not mark a box complete until the artifact or evidence exists.

## Level 2 strict-production checks
- [ ] Replace the fictional starter story with an approved story and reviewed narration.
- [ ] Configure live image, video, music and narration providers.
- [ ] Run `python pipeline/run.py --require-real-media --no-cache` successfully.
- [ ] Run `python pipeline/level2_qa.py` and obtain a PASS report.
- [ ] Human-review all shots, sound, Amharic pronunciation and English subtitles.
- [ ] Complete `submission/experiments.csv` with at least 10 real experiments.
- [ ] Complete `submission/audience_tests.csv` with two sessions and at least 3 participants per session.
- [ ] Complete report, walkthrough, public repository and public post.
