# Live-production code update

## Added

- `install_live_production_windows.bat`: guided Windows setup for Git, Python 3.10, FFmpeg, the Film Studio environment, Wan 2.2, and ACE-Step 1.5.
- `tools/install_live_production.py`: reproducible setup helper with separate Python environments, model checkpoint download, `.env` defaults, and a generated local ACE-Step API key.
- `start_live_providers_windows.bat` and `tools/run_acestep_server_windows.bat`: launch the ACE-Step 1.5 local API service.
- `run_live_film_windows.bat`: launch the strict real-media pipeline without fallback media.
- `docs/WINDOWS_LIVE_PRODUCTION_INSTALLATION.md`: setup, provider verification, GPU scheduling, and limitations.

## Corrected

- The installer now clones the official `Wan-Video/Wan2.2` repository because `pipeline/shots.py` calls its `generate.py` interface. ComfyUI is not installed as a substitute for this adapter.
- Wan and ACE-Step are isolated from the Film Studio backend environment to reduce dependency conflicts.
- PyTorch is installed into the Wan environment using a configurable CUDA wheel index (`WAN_TORCH_INDEX_URL`, default `cu124`). The separate CUDA Toolkit is not force-installed; a compatible NVIDIA driver remains required.
- The Cloudflare connectivity test now sends the correctly named `per_page` query parameter.
- Installer defaults select the live providers but do not write third-party API credentials or set human approval flags to approved.

## Verification performed in the build environment

- Python compile check: passed.
- Frontend JavaScript syntax check: passed.
- Automated tests: 25 passed.
- Storyboard validation: schema and duration passed, but the current starter story is still `The Road to the Market`, not the Battle of Adwa. It must be replaced with a historically researched screenplay and approved before production.
- Live Cloudflare, Wan, ACE-Step, and Gemini calls were not run in this build environment. Those require the user's Windows RTX 4090 machine, credentials, model weights, and local provider services.
