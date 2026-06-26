"""
Node functions for the coding agent graph.

v2 change: `coder_node` and `test_writer_node` are no longer single LLM calls
that return a code string. They're ReAct-style tool-calling agents (built
with langgraph.prebuilt.create_react_agent) given list_files/read_file/
write_file tools scoped to the run's workspace directory. They decide for
themselves what files to inspect and write, then return a short text summary
of what they did -- the actual result lives on disk in workspace_dir.
"""

import os
from typing import Dict, Any

from langchain_groq import ChatGroq
from langchain_core.messages import HumanMessage, SystemMessage
from langgraph.prebuilt import create_react_agent

from .state import AgentState
from .sandbox import run_in_sandbox
from .tools import build_tools, workspace_snapshot

# --- Primary / fallback LLM (see README for details) -----------------------
GROQ_MODEL = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")

primary_llm = ChatGroq(model=GROQ_MODEL, temperature=0, api_key=os.getenv("GROQ_API_KEY"))
# fallback_llm disabled — using Groq only
llm = primary_llm


# ---------------------------------------------------------------------------
# Nodes
# ---------------------------------------------------------------------------

def planner_node(state: AgentState) -> Dict[str, Any]:
    prompt = (
        "You are a senior software engineer planning a coding task that will "
        "be implemented inside a project directory.\n\n"
        f"Task: {state['task']}\n\n"
        "Write a short, concrete plan (5-8 bullets) covering: files to "
        "create, function/class signatures, key edge cases, and what should "
        "be unit-tested. Do not write code yet, only the plan."
    )
    response = llm.invoke([HumanMessage(content=prompt)])
    return {"plan": response.content}


def _run_tool_agent(state: AgentState, system_prompt: str) -> str:
    """Runs a fresh tool-calling agent bound to this run's workspace and
    returns its final text reply (a short summary, not code)."""
    tools = build_tools(state["workspace_dir"])
    agent = create_react_agent(llm, tools)
    result = agent.invoke({
        "messages": [
            SystemMessage(content=system_prompt),
            HumanMessage(content=f"Task: {state['task']}\n\nPlan:\n{state['plan']}"),
        ]
    })
    final_message = result["messages"][-1]
    return getattr(final_message, "content", str(final_message))


def test_writer_node(state: AgentState) -> Dict[str, Any]:
    system_prompt = (
        "You are writing pytest tests for the given task, inside a project "
        "workspace directory. Use list_files and read_file to check what "
        "already exists before deciding where to put your test file "
        "(pytest convention: test_*.py, e.g. test_solution.py). Use "
        "write_file to save it. Cover normal cases AND the edge cases named "
        "in the plan. Assume the solution module/function names will match "
        "the plan. When finished, reply with a ONE-SENTENCE summary of what "
        "you wrote and where -- do not include code in your final reply."
    )
    summary = _run_tool_agent(state, system_prompt)
    return {"test_writer_summary": summary}


def coder_node(state: AgentState) -> Dict[str, Any]:
    retry_context = ""
    if state.get("error_summary"):
        retry_context = (
            f"\n\nThe previous attempt failed. Diagnosis of why:\n"
            f"{state['error_summary']}\n\n"
            "Use read_file to look at the relevant existing file(s) before "
            "changing them, then fix the issue. Keep existing public "
            "function/class names so the existing tests still apply, unless "
            "the diagnosis says otherwise."
        )

    system_prompt = (
        "You are implementing the given task and plan inside a project "
        "workspace directory. FIRST use list_files and read_file to check "
        "what already exists -- especially any test_*.py file the test "
        "author already wrote -- so your implementation's names and "
        "signatures match what the tests expect. THEN use write_file to "
        "create or update the source file(s)."
        f"{retry_context}\n\n"
        "When finished, reply with a ONE-SENTENCE summary of what files you "
        "wrote or changed -- do not include code in your final reply."
    )
    summary = _run_tool_agent(state, system_prompt)
    return {"coder_summary": summary}


def sandbox_runner_node(state: AgentState) -> Dict[str, Any]:
    result = run_in_sandbox(state["workspace_dir"])
    iteration = state.get("iteration", 0) + 1

    history_entry = {
        "iteration": iteration,
        "backend": result.backend,
        "test_output": result.output,
        "passed": result.passed,
    }
    history = state.get("history", []) + [history_entry]

    return {
        "test_output": result.output,
        "test_passed": result.passed,
        "iteration": iteration,
        "history": history,
    }


def diagnoser_node(state: AgentState) -> Dict[str, Any]:
    snapshot = workspace_snapshot(state["workspace_dir"])
    prompt = (
        "These pytest results show a failure. Diagnose the ROOT CAUSE "
        "concisely (2-4 sentences), naming the specific file responsible, so "
        "another engineer can fix it. Do not rewrite the code yourself.\n\n"
        f"Current workspace files:\n{snapshot}\n\n"
        f"Test output:\n{state['test_output']}"
    )
    response = llm.invoke([HumanMessage(content=prompt)])
    return {"error_summary": response.content}


def finalizer_node(state: AgentState) -> Dict[str, Any]:
    snapshot = workspace_snapshot(state["workspace_dir"], max_chars=4000)
    if state["test_passed"]:
        message = (
            f"✅ Task completed successfully in {state['iteration']} "
            f"iteration(s).\nWorkspace: {state['workspace_dir']}\n\n"
            f"Final files:\n\n{snapshot}"
        )
    else:
        message = (
            f"⚠️ Reached max_iterations ({state['max_iterations']}) without "
            f"passing tests.\nWorkspace: {state['workspace_dir']}\n\n"
            f"Last test output:\n{state['test_output']}\n\n"
            f"Final files:\n\n{snapshot}"
        )
    return {"done": True, "final_message": message}