# AI Film Studio — Battle of Adwa
## Minimum Live Production Checklist

**Purpose:** Track only the tasks required to generate, assemble, quality-check and export the actual Battle of Adwa film. Advanced enterprise features and non-essential modules are outside this release gate.

**Delivery target:** 16:9 cinema master, 1920 × 1080, 24 fps, H.264 MP4, Amharic narration, English subtitles, 60–90 seconds.

**Status convention:** `[x]` means the task has been reported complete by the project owner. It is not an independent technical verification unless supporting output or test evidence is recorded.

## 1. Cloudflare FLUX — Image generation
- [ ] 1. Configure Cloudflare Account ID and API Token.
- [ ] 2. Verify API connectivity and generate test images.
- [ ] 3. Generate character references and all storyboard keyframes.

## 2. Historical storyboard
- [ ] 4. Approve historically accurate screenplay and storyboard.
- [ ] 5. Finalize visual prompts, motion prompts and Amharic narration.
- [x] 6. Prepare synchronized English subtitles (SRT). **Owner-reported complete; retain the approved `.srt` file with the production assets and verify timing against the final narration during assembly.**

## 3. Wan 2.2 — Video generation
- [ ] 7. Install compatible NVIDIA drivers, CUDA and PyTorch.
- [ ] 8. Install Wan 2.2 and download required model weights.
- [ ] 9. Connect Wan 2.2 to the Film Studio.
- [ ] 10. Generate and validate video clips for every storyboard scene.

## 4. Amharic narration
- [ ] 11. Configure Gemini API and Amharic TTS.
- [ ] 12. Generate and approve Amharic narration audio.

## 5. Background music
- [ ] 13. Install/configure ACE-Step 1.5 and connect its API.
- [ ] 14. Generate and approve original background music.

## 6. Film assembly
- [ ] 15. Install and configure FFmpeg.
- [ ] 16. Combine all generated video scenes in the correct sequence.
- [ ] 17. Synchronize narration, music and English subtitles.
- [ ] 18. Add opening and closing titles and export final MP4.

## 7. Final quality assurance
- [ ] 19. Verify historical accuracy, scene continuity, narration, audio and subtitle synchronization.
- [ ] 20. Validate 1920 × 1080, 24 FPS, H.264, 16:9 and 60–90-second duration; approve final film.

## Minimum release gate

The film is ready for release only when:
- Every storyboard scene has an approved, genuine FLUX keyframe and Wan 2.2 video clip.
- Amharic narration is genuine and pronunciation-reviewed; original music is approved.
- The English SRT is synchronized with the final narration and picture.
- FFmpeg produces a playable 1920 × 1080, 16:9, 24 fps H.264 MP4 with audio.
- The final runtime is 60–90 seconds and all historical/editorial and technical QA checks pass.

## Evidence to retain

Keep the Cloudflare test result, generated reference/keyframe images, Wan test and scene clips, Gemini narration sample and approved narration files, ACE-Step sample and final score, approved screenplay/storyboard, English `.srt`, FFmpeg export log, final MP4 metadata/QA report, and human approval records. Never record a task as technically verified solely because credentials or configuration values have been entered.

## Important project note

The existing package documentation records that live Cloudflare, Wan 2.2, Gemini TTS and ACE-Step provider acceptance tests were not verified in the original build environment. This checklist updates task tracking only; it does not claim those external services have since been configured or that the final film has been generated.
