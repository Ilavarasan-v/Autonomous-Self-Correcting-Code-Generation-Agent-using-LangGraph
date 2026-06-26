"""
File tools given to the coder/test_writer agents, scoped to a single
workspace directory.

Security note: `_safe_path()` resolves every requested path against the
workspace root and rejects anything that resolves outside of it (blocking
`../../etc/passwd`-style escapes). This protects the HOST filesystem from a
misbehaving agent. It does NOT make it safe to *execute* untrusted code
outside a container -- that's what src/sandbox.py's Docker isolation is for.
These two protections are independent and both matter.
"""

import os
from pathlib import Path
from typing import List

from langchain_core.tools import tool

IGNORED_DIRS = {".git", "__pycache__", ".venv", "venv", "node_modules"}


def _safe_path(workspace_dir: str, rel_path: str) -> Path:
    base = Path(workspace_dir).resolve()
    target = (base / rel_path).resolve()
    if base != target and base not in target.parents:
        raise ValueError(
            f"Path '{rel_path}' resolves outside the workspace directory "
            f"and was blocked."
        )
    return target


def build_tools(workspace_dir: str) -> List:
    """Returns a fresh set of list_files/read_file/write_file tools bound to
    this specific workspace_dir via closure. Call once per agent run."""

    @tool
    def list_files(directory: str = ".") -> str:
        """List all files under the given directory inside the project
        workspace (relative path; default '.' lists the whole workspace)."""
        try:
            target = _safe_path(workspace_dir, directory)
        except ValueError as e:
            return str(e)
        if not target.exists():
            return f"Path '{directory}' does not exist yet."

        entries = []
        for root, dirs, files in os.walk(target):
            dirs[:] = [d for d in dirs if d not in IGNORED_DIRS]
            for f in files:
                rel = os.path.relpath(os.path.join(root, f), workspace_dir)
                entries.append(rel)
        return "\n".join(sorted(entries)) if entries else "(empty)"

    @tool
    def read_file(path: str) -> str:
        """Read and return the full contents of a file, given a path
        relative to the project workspace root."""
        try:
            target = _safe_path(workspace_dir, path)
        except ValueError as e:
            return str(e)
        if not target.exists():
            return f"File '{path}' does not exist."
        try:
            return target.read_text()
        except Exception as e:  # noqa: BLE001
            return f"Error reading '{path}': {e}"

    @tool
    def write_file(path: str, content: str) -> str:
        """Write `content` to a file at `path` (relative to the project
        workspace root). Creates parent directories if needed. Overwrites
        the file if it already exists."""
        try:
            target = _safe_path(workspace_dir, path)
        except ValueError as e:
            return str(e)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content)
        return f"Wrote {len(content)} characters to '{path}'."

    return [list_files, read_file, write_file]


def workspace_snapshot(workspace_dir: str, max_chars: int = 6000) -> str:
    """Builds a text snapshot of every source file in the workspace, for
    feeding to the diagnoser/finalizer (which don't get tool access -- they
    just need to read the current state of the project)."""
    chunks: List[str] = []
    total = 0
    source_exts = (".py", ".txt", ".md", ".cfg", ".toml", ".ini")

    for root, dirs, files in os.walk(workspace_dir):
        dirs[:] = [d for d in dirs if d not in IGNORED_DIRS]
        for f in sorted(files):
            if not f.endswith(source_exts):
                continue
            full_path = Path(root, f)
            rel = os.path.relpath(full_path, workspace_dir)
            try:
                content = full_path.read_text()
            except Exception:
                continue
            block = f"--- {rel} ---\n{content}\n"
            if total + len(block) > max_chars:
                chunks.append(f"...(truncated; workspace exceeds {max_chars} chars)...")
                return "\n".join(chunks)
            chunks.append(block)
            total += len(block)

    return "\n".join(chunks) if chunks else "(no source files found)"
