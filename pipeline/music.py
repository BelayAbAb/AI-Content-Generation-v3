"""ACE-Step 1.5 music generation using its documented asynchronous HTTP API."""
from __future__ import annotations
import asyncio, json, os, time
from pathlib import Path
from urllib.parse import urljoin
import httpx
from common import ROOT, cached, digest, load_story, log_call, save_cache, silent_wav, strict_fallback

def _unwrap(payload: dict):
    if not isinstance(payload, dict): raise RuntimeError("ACE-Step returned a non-object response")
    code = payload.get("code", 200)
    if code not in (200, "200", None): raise RuntimeError(f"ACE-Step API error {code}: {payload.get('error') or payload}")
    if payload.get("error"): raise RuntimeError(f"ACE-Step API error: {payload['error']}")
    data = payload.get("data", payload)
    if not isinstance(data, (dict, list)): raise RuntimeError("ACE-Step response has no object/list 'data' field")
    return data

def _parse_result(value):
    if isinstance(value, str):
        try: value = json.loads(value)
        except json.JSONDecodeError as exc: raise RuntimeError(f"ACE-Step task result is not valid JSON: {value[:300]}") from exc
    if isinstance(value, dict): value = [value]
    if not isinstance(value, list) or not value: raise RuntimeError("ACE-Step succeeded but returned no audio result")
    return value[0]

async def _generate_with_ace(prompt: str, duration: float, seed: int, output: Path) -> tuple[str, str]:
    base = os.getenv("ACE_STEP_API_URL", "http://127.0.0.1:8001").rstrip("/") + "/"
    api_key = os.getenv("ACE_STEP_API_KEY", "")
    headers = {"Authorization": f"Bearer {api_key}"} if api_key else {}
    model = os.getenv("ACE_STEP_MODEL", "acestep-v15-turbo")
    timeout = float(os.getenv("ACE_STEP_HTTP_TIMEOUT", "60"))
    poll_seconds = max(1.0, float(os.getenv("ACE_STEP_POLL_SECONDS", "3")))
    max_wait = max(60.0, float(os.getenv("ACE_STEP_MAX_WAIT_SECONDS", "1800")))
    async with httpx.AsyncClient(timeout=timeout, headers=headers, follow_redirects=True) as client:
        payload = {"prompt": prompt, "lyrics": "", "thinking": os.getenv("ACE_STEP_THINKING", "true").lower() in ("1", "true", "yes"), "audio_format": "wav", "task_type": "text2music", "model": model, "audio_duration": max(10.0, min(600.0, float(duration))), "inference_steps": int(os.getenv("ACE_STEP_INFERENCE_STEPS", "8")), "batch_size": 1, "use_random_seed": False, "seed": int(seed)}
        response = await client.post(urljoin(base, "release_task"), json=payload); response.raise_for_status()
        task_data = _unwrap(response.json()); task_id = task_data.get("task_id")
        if not task_id: raise RuntimeError(f"ACE-Step did not return task_id: {task_data}")
        deadline = time.monotonic() + max_wait; result_item = None
        while time.monotonic() < deadline:
            query = await client.post(urljoin(base, "query_result"), json={"task_id_list": [task_id]}); query.raise_for_status()
            query_data = _unwrap(query.json())
            rows = query_data if isinstance(query_data, list) else query_data.get("results", query_data.get("tasks", []))
            if isinstance(rows, dict): rows = [rows]
            if not rows:
                await asyncio.sleep(poll_seconds); continue
            row = rows[0]; status = int(row.get("status", 0))
            if status == 2: raise RuntimeError(f"ACE-Step generation failed for task {task_id}: {row.get('error') or row.get('result')}")
            if status == 1:
                result_item = _parse_result(row.get("result")); break
            await asyncio.sleep(poll_seconds)
        if result_item is None: raise TimeoutError(f"ACE-Step task {task_id} did not finish within {max_wait:g} seconds")
        audio_ref = result_item.get("file") or result_item.get("audio_url")
        if not audio_ref: raise RuntimeError(f"ACE-Step successful result contains no 'file' URL: {result_item}")
        audio_url = str(audio_ref)
        if audio_url.startswith(("http://", "https://")): download_url = audio_url
        elif audio_url.startswith("/"): download_url = base.rstrip("/") + audio_url
        else: download_url = urljoin(base, audio_url)
        audio_response = await client.get(download_url, timeout=float(os.getenv("ACE_STEP_DOWNLOAD_TIMEOUT", "300"))); audio_response.raise_for_status()
        raw = audio_response.content
        if len(raw) < 1024: raise RuntimeError(f"ACE-Step audio download is unexpectedly small ({len(raw)} bytes)")
        output.parent.mkdir(parents=True, exist_ok=True); output.write_bytes(raw)
        return str(result_item.get("dit_model") or model), str(task_id)

async def run():
    story = load_story(); music = story["music"]; provider = os.getenv("MUSIC_PROVIDER", "demo").lower()
    model = os.getenv("ACE_STEP_MODEL", "acestep-v15-turbo") if provider == "ace_http" else "silence-placeholder"
    duration = sum(float(s["duration_seconds"]) for s in story["shots"])
    seed = int(os.getenv("ACE_STEP_SEED", str(story["shots"][0].get("seed", 42))))
    prompt = music["prompt"] + (" Instrumental only: no singing, no vocals, no spoken words." if music.get("instrumental", True) else "")
    key = digest({"music": music, "provider": provider, "model": model, "endpoint": os.getenv("ACE_STEP_API_URL", ""), "thinking": os.getenv("ACE_STEP_THINKING", "true"), "steps": os.getenv("ACE_STEP_INFERENCE_STEPS", "8"), "duration": duration, "seed": seed})
    hit = cached("music", key)
    if hit: print("CACHE music"); return
    path = ROOT / "outputs/music/score.wav"; start = time.perf_counter()
    try:
        if provider != "ace_http": raise RuntimeError("MUSIC_PROVIDER must be ace_http for real ACE-Step music generation")
        model_used, task_id = await _generate_with_ace(prompt, duration, seed, path)
        log_call("music", "ace-step-1.5", model_used, {"prompt": prompt, "duration_seconds": duration, "task_id": task_id}, seed, start)
        save_cache("music", key, [str(path.relative_to(ROOT))], {"task_id": task_id, "model": model_used}); print("MUSIC", path)
    except Exception as exc:
        strict_fallback("music", exc); silent_wav(path, duration)
        log_call("music", provider, model, {"prompt": prompt, "duration_seconds": duration}, seed, start, status="fallback", error=exc)
        save_cache("music", key, [str(path.relative_to(ROOT))], {"fallback": True}); print("MUSIC FALLBACK", path, exc)

if __name__ == "__main__": asyncio.run(run())
