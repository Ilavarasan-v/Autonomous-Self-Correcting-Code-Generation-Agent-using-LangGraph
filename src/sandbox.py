"""
Test execution sandbox.

Primary path: run pytest inside a Docker container with `--network none` and
the workspace mounted read-write at /app. This means generated code cannot
reach the network and is isolated from the host process -- a real safety
boundary, not just a temp directory.

Fallback path: if Docker isn't installed/running, or the sandbox image
hasn't been built, we fall back to running pytest directly via subprocess on
the host. This is UNSAFE for untrusted code and we print a loud warning
every time it's used so it's never silently relied upon.

Build the sandbox image once with:
    docker build -t coding-agent-sandbox ./docker
"""

import os
import shutil
import subprocess
from dataclasses import dataclass

DOCKER_IMAGE = os.getenv("DOCKER_SANDBOX_IMAGE", "coding-agent-sandbox")


@dataclass
class SandboxResult:
    passed: bool
    output: str
    backend: str  # "docker" or "subprocess"


def _docker_available() -> bool:
    if shutil.which("docker") is None:
        return False
    try:
        subprocess.run(["docker", "info"], capture_output=True, timeout=5, check=True)
        return True
    except Exception:
        return False


def _image_available(image: str) -> bool:
    try:
        result = subprocess.run(
            ["docker", "image", "inspect", image], capture_output=True, timeout=5
        )
        return result.returncode == 0
    except Exception:
        return False


def run_in_docker(workspace_dir: str, timeout: int) -> SandboxResult:
    abs_path = os.path.abspath(workspace_dir)
    try:
        result = subprocess.run(
            [
                "docker", "run", "--rm",
                "--network", "none",
                "-v", f"{abs_path}:/app",
                "-w", "/app",
                DOCKER_IMAGE,
                "python", "-m", "pytest", "-v",
            ],
            capture_output=True, text=True, timeout=timeout,
        )
        return SandboxResult(
            passed=result.returncode == 0,
            output=result.stdout + "\n" + result.stderr,
            backend="docker",
        )
    except subprocess.TimeoutExpired:
        return SandboxResult(
            passed=False,
            output=f"Execution timed out after {timeout}s (possible infinite loop).",
            backend="docker",
        )
    except Exception as e:  # noqa: BLE001
        return SandboxResult(passed=False, output=f"Docker sandbox error: {e}", backend="docker")


def run_in_subprocess(workspace_dir: str, timeout: int) -> SandboxResult:
    try:
        result = subprocess.run(
            ["python", "-m", "pytest", "-v"],
            cwd=workspace_dir, capture_output=True, text=True, timeout=timeout,
        )
        return SandboxResult(
            passed=result.returncode == 0,
            output=result.stdout + "\n" + result.stderr,
            backend="subprocess",
        )
    except subprocess.TimeoutExpired:
        return SandboxResult(
            passed=False,
            output=f"Execution timed out after {timeout}s.",
            backend="subprocess",
        )
    except Exception as e:  # noqa: BLE001
        return SandboxResult(passed=False, output=f"Subprocess sandbox error: {e}", backend="subprocess")


def run_in_sandbox(workspace_dir: str, timeout: int = 30) -> SandboxResult:
    if _docker_available() and _image_available(DOCKER_IMAGE):
        return run_in_docker(workspace_dir, timeout)

    print(
        "\n"
        "⚠️  WARNING: Docker sandbox unavailable (Docker not running, or image "
        f"'{DOCKER_IMAGE}' not built).\n"
        "    Falling back to UNSAFE subprocess execution -- generated code will "
        "run directly on this machine with NO isolation and full network access.\n"
        "    Build the safe sandbox with:\n"
        "        docker build -t coding-agent-sandbox ./docker\n"
    )
    return run_in_subprocess(workspace_dir, timeout)
