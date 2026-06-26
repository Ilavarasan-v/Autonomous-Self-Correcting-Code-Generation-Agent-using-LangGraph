"""
CLI entry point.

Usage:
    python main.py "Write a function is_palindrome(s) -> bool ..."
    python main.py "Add input validation to the parser" --workspace ./my_project
"""

import argparse
import os
import sys
import time

from dotenv import load_dotenv

from src.graph import build_graph

load_dotenv()


def run(task: str, workspace: str = None, max_iterations: int = None) -> None:
    max_iterations = max_iterations or int(os.getenv("MAX_ITERATIONS", "5"))

    if workspace is None:
        run_id = time.strftime("%Y%m%d-%H%M%S")
        workspace = os.path.join("runs", run_id)
    os.makedirs(workspace, exist_ok=True)
    workspace = os.path.abspath(workspace)

    app = build_graph()

    initial_state = {
        "task": task,
        "workspace_dir": workspace,
        "max_iterations": max_iterations,
        "plan": "",
        "test_writer_summary": "",
        "coder_summary": "",
        "error_summary": None,
        "test_output": "",
        "test_passed": False,
        "iteration": 0,
        "history": [],
        "done": False,
        "final_message": "",
    }

    print(f"\n🚀 Task: {task}")
    print(f"📁 Workspace: {workspace}\n")

    final_state = None
    for event in app.stream(initial_state, stream_mode="updates", config={"recursion_limit": 100}):
        for node_name, update in event.items():
            print(f"--- {node_name} ---")
            if node_name == "planner":
                print(update["plan"])
            elif node_name == "test_writer":
                print(update["test_writer_summary"])
            elif node_name == "coder":
                print(update["coder_summary"])
            elif node_name == "sandbox_runner":
                status = "PASSED" if update["test_passed"] else "FAILED"
                print(f"[iteration {update['iteration']}] tests {status}")
                print(update["test_output"])
            elif node_name == "diagnoser":
                print(update["error_summary"])
            elif node_name == "finalizer":
                print(update["final_message"])
                final_state = update
            print()

    if final_state is None:
        print("Graph finished without reaching the finalizer node.")
    print(f"📁 Inspect the generated project at: {workspace}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="LangGraph autonomous coding agent")
    parser.add_argument("task", help="Natural-language description of the coding task")
    parser.add_argument(
        "--workspace",
        default=None,
        help="Directory to work in (created if missing). Defaults to a new "
             "timestamped folder under ./runs/. Pass an existing project "
             "directory to work on existing code.",
    )
    parser.add_argument(
        "--max-iterations", type=int, default=None,
        help="Override MAX_ITERATIONS from .env for this run.",
    )
    args = parser.parse_args()

    run(args.task, workspace=args.workspace, max_iterations=args.max_iterations)
