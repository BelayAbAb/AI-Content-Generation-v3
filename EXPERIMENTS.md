# Experiments log

Record at least ten real experiments. Each entry should change one variable where possible, hold the seed and other inputs constant, and include evidence (output path, run ID, latency, preference vote or reviewer note). The entries below are templates, not claims that tests have already happened.

| # | Hypothesis | Controlled change | Fixed inputs | Evidence / measured result | Decision / learning |
|---|---|---|---|---|---|
| 1 | A stable style block improves visual consistency. | Compare with/without style block. | Same seed, shot prompt, model. | Pending | Pending |
| 2 | Character reference conditioning reduces identity drift. | Add approved character reference. | Same prompt and seed. | Pending | Pending |
| 3 | Simpler motion prompts reduce temporal artifacts. | Remove secondary action. | Same keyframe and model. | Pending | Pending |
| 4 | A lower-motion camera instruction preserves faces. | Locked-off vs slow push-in. | Same keyframe and seed. | Pending | Pending |
| 5 | Four keyframe candidates improve selection quality. | Generate candidate batch. | Same shot and prompt. | Pending | Pending |
| 6 | A calmer TTS style improves intelligibility. | Compare two style instructions. | Same voice and narration text. | Pending | Pending |
| 7 | Shorter narration clauses improve Amharic prosody. | Split one long line. | Same voice/model. | Pending | Pending |
| 8 | Lower music gain improves word intelligibility. | Compare -14 dB and -18 dB music bed. | Same voice and mix. | Pending | Pending |
| 9 | Stronger sidechain compression improves dialogue clarity. | Compare ratio/threshold settings. | Same stems. | Pending | Pending |
| 10 | An unchanged storyboard should reuse cached reference/keyframe outputs. | Reran the keyframe stage without changing the storyboard. | Same local demo provider, prompts and seeds. | Console printed `CACHE reference sheet` and `CACHE keyframe S01` through `S08`; no new keyframe generation was performed on that rerun. | Confirmed unchanged-input cache hits. A separate changed-prompt regeneration demonstration is still required for the walkthrough. |
