# Windows live-production installation

This installer prepares the existing Film Studio project for its real-media path. It keeps the application backend, official Wan 2.2 inference environment, and ACE-Step 1.5 environment separate.

## Why this installer does not install ComfyUI

The current `pipeline/shots.py` invokes the official Wan 2.2 `generate.py` CLI when `VIDEO_PROVIDER=wan_local`. Therefore the correct dependency is `https://github.com/Wan-Video/Wan2.2.git`, with the TI2V-5B checkpoint downloaded into the path configured by `WAN_CKPT_DIR`. Installing ComfyUI alone does not satisfy this adapter contract.

## Install

1. Extract the complete project to a writable folder, for example `C:\AI\AI_Film_Studio_Professional`.
2. Install/update the NVIDIA driver for the RTX 4090. Confirm `nvidia-smi` works. A separate full CUDA Toolkit installation is not required for the standard PyTorch CUDA wheel; the installer uses a CUDA-enabled PyTorch wheel in the Wan environment.
3. Right-click `install_live_production_windows.bat` and choose **Run as administrator** only if Windows package installation requests elevation. The installer itself does not require administrator privileges for project files.
4. Choose whether to install Wan 2.2 and ACE-Step. Wan checkpoint download is large (roughly 10 GB or more). Set `SKIP_WAN_MODEL_DOWNLOAD=1` before running `tools\install_live_production.py --wan` to skip the checkpoint download.
5. Add your Cloudflare and Gemini credentials to `.env`. The installer creates a local ACE-Step API key if the field is blank; do not publish `.env`.

Default environment locations:

- Film Studio backend: project `.venv`
- Wan 2.2 repository/environment: sibling `Wan2.2` folder and its `.venv`
- ACE-Step 1.5: project `ACE-Step-1.5` folder, managed by `uv`

Override `WAN_HOME` or `WAN_TORCH_INDEX_URL` before running the Python installer if you need a different Wan location or a different supported PyTorch CUDA wheel index. The ACE-Step folder is expected at the project root so the included Windows service launcher can find it.

## Start and verify providers

1. Start the ACE-Step service using `start_live_providers_windows.bat`.
2. Verify Cloudflare connectivity and real image inference:

   ```powershell
   .venv\Scripts\python.exe pipeline\test_cloudflare.py --generate-test-image
   ```

3. Verify Wan's dedicated Python environment:

   ```powershell
   ..\Wan2.2\.venv\Scripts\python.exe -c "import torch; print(torch.__version__); print(torch.cuda.is_available()); print(torch.cuda.get_device_name(0) if torch.cuda.is_available() else 'CUDA unavailable')"
   ```

4. Validate the storyboard and production plan:

   ```powershell
   .venv\Scripts\python.exe pipeline\run.py --validate-only
   ```

5. Complete historical, screenplay, Amharic, subtitle, keyframe and music-license human approvals in `.env` only after the relevant reviewers have approved the artifacts.
6. Run the full real-media pipeline:

   ```powershell
   run_live_film_windows.bat
   ```

7. Run strict QA:

   ```powershell
   .venv\Scripts\python.exe pipeline\level2_qa.py
   ```

## GPU scheduling

Wan 2.2 TI2V-5B and ACE-Step can both consume substantial VRAM. On a 24 GB RTX 4090, do not run both model inference workloads concurrently. Generate the video scenes first, stop or idle Wan, then generate the soundtrack. The film pipeline currently runs stages sequentially.

## Important production limitations

- The final 1920×1080 master is upscaled from Wan TI2V-5B's configured 1280×704 output; it is not native 1080p model output.
- Cloudflare FLUX and Gemini API keys must be supplied by the project owner. The installer cannot create or verify those credentials.
- A successful package installation is not proof that model inference works. Run the provider checks and inspect actual outputs.
- The installer never marks historical or language approvals complete. It also does not replace the starter storyboard with a supposedly verified historical screenplay. The Battle of Adwa screenplay and research must be reviewed and approved by qualified human reviewers before strict production.
- The installer does not fabricate experiment results, GPU usage, costs, audience feedback, consent, or license evidence.
