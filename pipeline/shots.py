"""Wan 2.2 adapter: official local generate.py CLI or optional remote adapter."""
from __future__ import annotations
import asyncio, json, os, subprocess, sys, time
from pathlib import Path
import httpx
from common import ROOT, STORY, cached, digest, load_story, log_call, save_cache, strict_fallback, validate_generated_image

def _wan_cli_command(repo: Path, checkpoint: Path, image: Path, prompt: str, seed: int, duration: float, output: Path) -> list[str]:
    python_exe = os.getenv("WAN_PYTHON", sys.executable); task = os.getenv("WAN_TASK", "ti2v-5B"); size = os.getenv("WAN_SIZE", "1280*704")
    frame_num = max(5, int(round(float(duration) * 24))); frame_num = ((frame_num - 1 + 2) // 4) * 4 + 1
    command = [python_exe, str(repo / "generate.py"), "--task", task, "--size", size, "--ckpt_dir", str(checkpoint), "--offload_model", os.getenv("WAN_OFFLOAD_MODEL", "True"), "--convert_model_dtype", "--t5_cpu", "--frame_num", str(frame_num), "--image", str(image), "--prompt", prompt, "--base_seed", str(int(seed)), "--save_file", str(output)]
    if os.getenv("WAN_USE_PROMPT_EXTEND", "0").lower() in ("1", "true", "yes"):
        command += ["--use_prompt_extend", "--prompt_extend_method", os.getenv("WAN_PROMPT_EXTEND_METHOD", "local_qwen"), "--prompt_extend_target_lang", "en"]
        if os.getenv("WAN_PROMPT_EXTEND_MODEL"): command += ["--prompt_extend_model", os.getenv("WAN_PROMPT_EXTEND_MODEL")]
    return command

def _run_wan_cli(command: list[str], repo: Path, timeout: float) -> None:
    try: completed = subprocess.run(command, cwd=repo, capture_output=True, text=True, timeout=timeout, check=False)
    except subprocess.TimeoutExpired as exc: raise TimeoutError(f"Wan 2.2 generation exceeded {timeout:g} seconds") from exc
    if completed.returncode != 0: raise RuntimeError(f"Wan 2.2 CLI exited with code {completed.returncode}:\n{(completed.stderr or completed.stdout or 'No Wan output')[-8000:]}")

async def _run_wan_http(endpoint: str, prompt: str, image: Path, duration: float, seed: int, output: Path) -> str:
    timeout = float(os.getenv("WAN_HTTP_TIMEOUT", "1800"))
    async with httpx.AsyncClient(timeout=timeout, follow_redirects=True) as client:
        with image.open("rb") as stream:
            response = await client.post(endpoint, data={"prompt": prompt, "duration_seconds": str(duration), "seed": str(seed), "model": os.getenv("WAN_MODEL", "Wan2.2-TI2V-5B")}, files={"image": (image.name, stream, "application/octet-stream")})
        response.raise_for_status(); data = response.json()
        if data.get("video_base64"):
            import base64
            raw = base64.b64decode(data["video_base64"], validate=True); output.parent.mkdir(parents=True, exist_ok=True); output.write_bytes(raw)
        elif data.get("video_url"):
            rr = await client.get(data["video_url"]); rr.raise_for_status(); output.parent.mkdir(parents=True, exist_ok=True); output.write_bytes(rr.content)
        else: raise RuntimeError("Wan HTTP adapter response must contain video_base64 or video_url")
        return str(data.get("model", os.getenv("WAN_MODEL", "Wan2.2-TI2V-5B")))

async def run():
    story = load_story(); provider = os.getenv("VIDEO_PROVIDER", "kenburns").lower()
    repo = Path(os.getenv("WAN_REPO_DIR", "")).expanduser() if os.getenv("WAN_REPO_DIR") else None
    checkpoint = Path(os.getenv("WAN_CKPT_DIR", "")).expanduser() if os.getenv("WAN_CKPT_DIR") else None
    model = os.getenv("WAN_MODEL", "Wan2.2-TI2V-5B")
    for shot in story["shots"]:
        prompt = shot["motion_prompt"]; image_rel = shot.get("keyframe", ""); image = (ROOT / image_rel).resolve() if image_rel else None
        if not image or not image.is_file(): raise FileNotFoundError(f"Missing Wan 2.2 input keyframe for {shot['shot_id']}: {image_rel}")
        image_report=validate_generated_image(image)
        print(f"VALIDATED WAN INPUT {shot['shot_id']}: {image_report['width']}x{image_report['height']} {image_report['format']} ({image_report['bytes']} bytes)")
        output = ROOT / "outputs/shots" / f"{shot['shot_id']}.mp4"
        key = digest({"prompt": prompt, "image_sha256": __import__("hashlib").sha256(image.read_bytes()).hexdigest(), "seed": shot["seed"], "provider": provider, "model": model, "task": os.getenv("WAN_TASK", "ti2v-5B"), "size": os.getenv("WAN_SIZE", "1280*704"), "repo": os.getenv("WAN_REPO_DIR", ""), "checkpoint": os.getenv("WAN_CKPT_DIR", ""), "python": os.getenv("WAN_PYTHON", sys.executable)})
        hit = cached("shots", key)
        if hit: shot["video"] = hit["outputs"][0]; print("CACHE shot", shot["shot_id"]); continue
        start = time.perf_counter()
        try:
            output.parent.mkdir(parents=True, exist_ok=True)
            if provider == "wan_local":
                if not repo or not (repo / "generate.py").is_file(): raise RuntimeError("Set WAN_REPO_DIR to the cloned Wan2.2 repository containing generate.py")
                if not checkpoint or not checkpoint.is_dir(): raise RuntimeError("Set WAN_CKPT_DIR to the downloaded Wan2.2-TI2V-5B checkpoint directory")
                command = _wan_cli_command(repo.resolve(), checkpoint.resolve(), image, prompt, int(shot["seed"]), float(shot["duration_seconds"]), output.resolve())
                await asyncio.to_thread(_run_wan_cli, command, repo.resolve(), float(os.getenv("WAN_GENERATION_TIMEOUT", "7200")))
                if not output.is_file() or output.stat().st_size < 1024: raise RuntimeError("Wan2.2 CLI completed but did not create a valid output MP4")
                model_used = model; provider_used = "wan2.2-local-cli"
            elif provider == "wan_http":
                endpoint = os.getenv("WAN_API_URL", "").strip()
                if not endpoint: raise RuntimeError("WAN_API_URL is not configured for wan_http")
                model_used = await _run_wan_http(endpoint, prompt, image, float(shot["duration_seconds"]), int(shot["seed"]), output); provider_used = "wan2.2-http-adapter"
            else: raise RuntimeError("Set VIDEO_PROVIDER=wan_local (official Wan2.2 CLI) or wan_http (your own remote adapter)")
            shot["video"] = str(output.relative_to(ROOT))
            log_call("moving_shots", provider_used, model_used, {"motion_prompt": prompt, "duration_seconds": shot["duration_seconds"], "keyframe": image_rel}, shot["seed"], start)
            save_cache("shots", key, [shot["video"]], {"provider": provider_used, "model": model_used}); print("WAN VIDEO", shot["shot_id"], output)
        except Exception as exc:
            strict_fallback("shots", exc); marker = output.with_suffix(".fallback.json")
            marker.write_text(json.dumps({"fallback": "kenburns", "keyframe": image_rel, "motion_prompt": prompt, "error": str(exc)}, ensure_ascii=False, indent=2), encoding="utf-8")
            shot["video"] = str(marker.relative_to(ROOT)); log_call("moving_shots", provider, model, {"motion_prompt": prompt}, shot["seed"], start, status="fallback", error=exc)
            save_cache("shots", key, [shot["video"]], {"fallback": True}); print("WAN FALLBACK", shot["shot_id"], exc)
    STORY.write_text(json.dumps(story, ensure_ascii=False, indent=2), encoding="utf-8")

if __name__ == "__main__": asyncio.run(run())
