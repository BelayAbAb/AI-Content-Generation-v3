"""Windows helper for reproducible live-production dependency setup.

The Film Studio backend, Wan 2.2, and ACE-Step use separate Python environments.
The helper never writes provider secrets or marks human approval gates complete.
"""
from __future__ import annotations
import argparse
import os
import secrets
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LOG = ROOT / "install_live_production.log"
WAN_HOME = Path(os.getenv("WAN_HOME", str(ROOT.parent / "Wan2.2"))).expanduser().resolve()
ACE_HOME = Path(os.getenv("ACE_HOME", str(ROOT / "ACE-Step-1.5"))).expanduser().resolve()


def run(cmd: list[str], *, cwd: Path | None = None, check: bool = True, env=None) -> int:
    line = f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] cwd={cwd or ROOT} :: {' '.join(map(str, cmd))}"
    print(line, flush=True)
    with LOG.open("a", encoding="utf-8") as log:
        log.write(line + "\n")
        proc = subprocess.run(cmd, cwd=str(cwd or ROOT), env=env, text=True,
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        log.write(proc.stdout or "")
        print(proc.stdout or "", end="", flush=True)
        log.write(f"\n[exit={proc.returncode}]\n")
    if check and proc.returncode:
        raise subprocess.CalledProcessError(proc.returncode, cmd)
    return proc.returncode


def python_for(version: str = "3.10") -> list[str]:
    if os.name == "nt" and shutil.which("py"):
        return ["py", f"-{version}"]
    return [sys.executable]


def ensure_venv(path: Path, base_python: list[str]) -> Path:
    if not (path / ("Scripts/python.exe" if os.name == "nt" else "bin/python")).exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        run([*base_python, "-m", "venv", str(path)])
    return path / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


def pip(python: Path, *args: str, check=True) -> int:
    return run([str(python), "-m", "pip", *args], check=check)


def clone_or_check(url: str, target: Path) -> None:
    if (target / ".git").exists():
        print(f"Using existing repository: {target}")
        return
    if target.exists() and any(target.iterdir()):
        raise RuntimeError(f"Target exists but is not a Git repository: {target}. Set WAN_HOME/ACE_HOME to another path or move it safely.")
    target.parent.mkdir(parents=True, exist_ok=True)
    run(["git", "clone", "--depth", "1", url, str(target)])


def configure_env() -> None:
    env_file = ROOT / ".env"
    example = ROOT / ".env.example"
    if not env_file.exists():
        shutil.copyfile(example, env_file)
        print("Created .env from .env.example")
    lines = env_file.read_text(encoding="utf-8").splitlines()
    values = {
        "IMAGE_PROVIDER": "cloudflare",
        "VIDEO_PROVIDER": "wan_local",
        "MUSIC_PROVIDER": "ace_http",
        "NARRATION_PROVIDER": "gemini",
        "WAN_REPO_DIR": WAN_HOME.as_posix(),
        "WAN_CKPT_DIR": (WAN_HOME / "Wan2.2-TI2V-5B").as_posix(),
        "WAN_PYTHON": (WAN_HOME / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")).as_posix(),
        "ACE_STEP_API_URL": "http://127.0.0.1:8001",
        "ALLOW_IMAGE_PLACEHOLDERS": "0",
        "HISTORICAL_RESEARCH_APPROVED": "0",
        "SCREENPLAY_APPROVED": "0",
        "AMHARIC_REVIEW_APPROVED": "0",
        "ENGLISH_SUBTITLE_REVIEW_APPROVED": "0",
        "IMAGE_KEYFRAMES_APPROVED": "0",
        "MUSIC_LICENSE_REVIEWED": "0",
    }
    seen = set()
    out = []
    for line in lines:
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or "=" not in line:
            out.append(line); continue
        key = line.split("=", 1)[0].strip()
        if key in values:
            # Preserve non-empty user overrides, except generated path defaults that should track the chosen install.
            current = line.split("=", 1)[1].strip()
            if key in {"WAN_REPO_DIR", "WAN_CKPT_DIR", "WAN_PYTHON"} or not current:
                line = f"{key}={values[key]}"
            seen.add(key)
        out.append(line)
    for key, value in values.items():
        if key not in seen and not any(x.startswith(key + "=") for x in out):
            out.append(f"{key}={value}")
    # Create a local-only ACE-Step API key if the template is blank. This key is
    # not a third-party credential; it protects the localhost generation endpoint.
    ace_key = ""
    for line in out:
        if line.startswith("ACE_STEP_API_KEY="):
            ace_key = line.split("=", 1)[1].strip()
            break
    if not ace_key:
        ace_key = secrets.token_urlsafe(32)
        replaced = False
        for index, line in enumerate(out):
            if line.startswith("ACE_STEP_API_KEY="):
                out[index] = f"ACE_STEP_API_KEY={ace_key}"
                replaced = True
                break
        if not replaced:
            out.append(f"ACE_STEP_API_KEY={ace_key}")
    env_file.write_text("\n".join(out) + "\n", encoding="utf-8")
    print(f"Configured production defaults in {env_file}; third-party credentials and human approvals remain untouched.")


def install_project() -> None:
    base = python_for()
    vpy = ensure_venv(ROOT / ".venv", base)
    pip(vpy, "install", "--upgrade", "pip", "wheel")
    pip(vpy, "install", "-r", str(ROOT / "requirements.txt"))
    configure_env()
    for folder in ("outputs", "outputs/references", "outputs/keyframes", "outputs/shots",
                   "outputs/music", "outputs/narration", "outputs/assembly", "assets/characters",
                   "assets/keyframes", "assets/clips", "assets/narration"):
        (ROOT / folder).mkdir(parents=True, exist_ok=True)
    print(f"Film Studio Python environment ready: {vpy}")


def install_wan() -> None:
    if not shutil.which("git"):
        raise RuntimeError("Git is required. Install Git and rerun.")
    clone_or_check("https://github.com/Wan-Video/Wan2.2.git", WAN_HOME)
    if not (WAN_HOME / "generate.py").is_file():
        raise RuntimeError(f"Wan repository is missing generate.py: {WAN_HOME}")
    base = python_for()
    wpy = ensure_venv(WAN_HOME / ".venv", base)
    pip(wpy, "install", "--upgrade", "pip", "wheel")
    # CUDA-enabled PyTorch wheels include the CUDA runtime; a separate CUDA Toolkit
    # install is not required for normal inference. Override this URL if upstream
    # Wan requirements for the selected release require another supported wheel.
    torch_index = os.getenv("WAN_TORCH_INDEX_URL", "https://download.pytorch.org/whl/cu124")
    pip(wpy, "install", "torch", "torchvision", "torchaudio", "--index-url", torch_index)
    req = WAN_HOME / "requirements.txt"
    if req.exists():
        code = pip(wpy, "install", "-r", str(req), check=False)
        if code:
            print("WARNING: Full Wan requirements install failed. Retrying without flash-attn (often unavailable as a Windows wheel).")
            filtered = ROOT / "tools" / "wan-requirements-windows.txt"
            raw = req.read_text(encoding="utf-8").splitlines()
            filtered.write_text("\n".join(x for x in raw if not x.strip().lower().startswith(("flash-attn", "flash_attn"))) + "\n", encoding="utf-8")
            pip(wpy, "install", "-r", str(filtered))
    pip(wpy, "install", "huggingface_hub[cli]")
    ckpt = WAN_HOME / "Wan2.2-TI2V-5B"
    ckpt.mkdir(parents=True, exist_ok=True)
    if os.getenv("SKIP_WAN_MODEL_DOWNLOAD", "0").lower() not in {"1", "true", "yes"}:
        run([str(wpy), "-c", "from huggingface_hub import snapshot_download; snapshot_download('Wan-AI/Wan2.2-TI2V-5B', local_dir=r'" + str(ckpt) + "')"])
    configure_env()
    print(f"Wan 2.2 environment: {wpy}\nWan checkpoint: {ckpt}")


def install_ace() -> None:
    if not shutil.which("git"):
        raise RuntimeError("Git is required. Install Git and rerun.")
    clone_or_check("https://github.com/ace-step/ACE-Step-1.5.git", ACE_HOME)
    base = python_for()
    helper = ensure_venv(ROOT / ".venv", base)
    pip(helper, "install", "uv")
    uv = shutil.which("uv")
    if not uv:
        # uv is also exposed through the project virtual environment's Scripts folder.
        candidate = ROOT / ".venv" / "Scripts" / "uv.exe"
        uv = str(candidate) if candidate.exists() else None
    if not uv:
        raise RuntimeError("uv was installed but could not be located. Reopen the terminal and rerun --ace.")
    run([uv, "sync"], cwd=ACE_HOME)
    print(f"ACE-Step 1.5 environment prepared at {ACE_HOME}")
    download_models = os.getenv("DOWNLOAD_ACE_MODELS", "").lower() in {"1", "true", "yes"}
    if not download_models and sys.stdin.isatty():
        answer = input("Download ACE-Step model weights now? This may require several GB [y/N]: ").strip().lower()
        download_models = answer in {"y", "yes"}
    if download_models:
        run([uv, "run", "acestep-download"], cwd=ACE_HOME)
    else:
        print("ACE-Step model download skipped. Run from ACE-Step folder: uv run acestep-download")
    configure_env()


def main() -> int:
    parser = argparse.ArgumentParser()
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--project-only", action="store_true")
    group.add_argument("--wan", action="store_true")
    group.add_argument("--ace", action="store_true")
    group.add_argument("--configure", action="store_true")
    args = parser.parse_args()
    try:
        if args.project_only: install_project()
        elif args.wan: install_wan()
        elif args.ace: install_ace()
        else: configure_env()
        return 0
    except Exception as exc:
        print(f"SETUP ERROR: {type(exc).__name__}: {exc}", file=sys.stderr)
        with LOG.open("a", encoding="utf-8") as log:
            log.write(f"SETUP ERROR: {type(exc).__name__}: {exc}\n")
        return 1

if __name__ == "__main__":
    raise SystemExit(main())
