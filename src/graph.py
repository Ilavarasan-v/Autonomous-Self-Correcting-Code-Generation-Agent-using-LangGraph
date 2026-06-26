"""
Builds and compiles the LangGraph StateGraph for the coding agent.

Graph shape (unchanged from v1 -- only what happens INSIDE coder/test_writer
changed, not the graph topology):

    planner -> test_writer -> coder -> sandbox_runner --(pass)--> finalizer -> END
                                            |
                                         (fail, retries left)
                                            v
                                        diagnoser -> coder   (loop)
                                            |
                                  (fail, no retries left)
                                            v
                                        finalizer -> END
"""

from langgraph.graph import StateGraph, END

from .state import AgentState
from .nodes import (
    planner_node,
    test_writer_node,
    coder_node,
    sandbox_runner_node,
    diagnoser_node,
    finalizer_node,
)


def route_after_sandbox(state: AgentState) -> str:
    if state["test_passed"]:
        return "finalizer"
    if state["iteration"] >= state["max_iterations"]:
        return "finalizer"
    return "diagnoser"


def build_graph():
    graph = StateGraph(AgentState)

    graph.add_node("planner", planner_node)
    graph.add_node("test_writer", test_writer_node)
    graph.add_node("coder", coder_node)
    graph.add_node("sandbox_runner", sandbox_runner_node)
    graph.add_node("diagnoser", diagnoser_node)
    graph.add_node("finalizer", finalizer_node)

    graph.set_entry_point("planner")
    graph.add_edge("planner", "test_writer")
    graph.add_edge("test_writer", "coder")
    graph.add_edge("coder", "sandbox_runner")

    graph.add_conditional_edges(
        "sandbox_runner",
        route_after_sandbox,
        {
            "diagnoser": "diagnoser",
            "finalizer": "finalizer",
        },
    )

    graph.add_edge("diagnoser", "coder")
    graph.add_edge("finalizer", END)

    return graph.compile()
