"""
AgentState: the single source of truth passed between every node in the graph.

v2 change: instead of holding code as an in-memory string, the agent now
operates over a real `workspace_dir` on disk. The planner/coder/test_writer
nodes read and write actual files there via tools; the sandbox runs pytest
against that directory (in Docker, when available).
"""

from typing import TypedDict, List, Optional, Dict, Any


class AgentState(TypedDict):
    # --- input ---
    task: str                       # the original natural-language task
    workspace_dir: str              # absolute path to the project directory
    max_iterations: int             # safety cap on the fix loop

    # --- working state ---
    plan: str                       # high-level approach produced by planner
    test_writer_summary: str        # short report from the test-writing agent
    coder_summary: str              # short report from the coding agent
    error_summary: Optional[str]    # diagnosis from the last failed run, fed
                                     # back into the coder on retry

    # --- sandbox results ---
    test_output: str                # raw stdout+stderr from the last test run
    test_passed: bool
    iteration: int                  # number of coder/test cycles completed

    # --- bookkeeping ---
    history: List[Dict[str, Any]]   # one entry per iteration, for debugging/UI
    done: bool                      # set by finalizer
    final_message: str              # human-readable summary returned to caller
