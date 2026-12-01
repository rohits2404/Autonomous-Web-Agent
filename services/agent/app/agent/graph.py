from langgraph.graph import END, START, StateGraph

from app.agent import nodes
from app.agent.state import AgentState
from app.schemas.action import ActionType, AgentAction


def _route_after_guardrail(state: AgentState) -> str:
    if state.get("status") == "rejected":
        return "complete"
    return "continue"


def _route_after_act(state: AgentState) -> str:
    action = AgentAction.model_validate(state["proposed_action"])
    if action.action_type in (ActionType.DONE, ActionType.NEED_HUMAN):
        return "terminal"
    return "execute"


def _route_after_evaluate(state: AgentState) -> str:
    status = state.get("status") or "running"
    if status == "max_steps_reached":
        return "extract"
    if status in ("error", "done", "need_human"):
        return "complete"
    if state.get("step_count", 0) >= state.get("max_steps", 25):
        return "extract"
    return "observe"


def build_agent_work_graph():
    """Browser loop: plan → observe → act → (execute → evaluate)* → complete."""
    graph = StateGraph(AgentState)

    graph.add_node("plan", nodes.plan_node)
    graph.add_node("observe", nodes.observe_node)
    graph.add_node("act", nodes.act_node)
    graph.add_node("execute", nodes.execute_node)
    graph.add_node("terminal", nodes.record_terminal_node)
    graph.add_node("evaluate", nodes.evaluate_node)
    graph.add_node("extract", nodes.extract_node)
    graph.add_node("complete", nodes.complete_node)

    graph.add_edge(START, "plan")
    graph.add_edge("plan", "observe")
    graph.add_edge("observe", "act")
    graph.add_conditional_edges("act", _route_after_act, {"terminal": "terminal", "execute": "execute"})
    graph.add_edge("execute", "evaluate")
    graph.add_conditional_edges(
        "evaluate",
        _route_after_evaluate,
        {"observe": "observe", "extract": "extract", "complete": "complete"},
    )
    graph.add_edge("terminal", "extract")
    graph.add_edge("extract", "complete")
    graph.add_edge("complete", END)

    return graph.compile()


def build_agent_graph():
    """
    Full agent pipeline: guardrail (no LLM) then browser work graph.

    The runner invokes `guardrail` before opening Playwright, then compiles
    `build_agent_work_graph()` for the remaining nodes.
    """
    graph = StateGraph(AgentState)
    graph.add_node("guardrail", nodes.guardrail_node)
    graph.add_node("complete", nodes.complete_node)
    graph.add_edge(START, "guardrail")
    graph.add_conditional_edges(
        "guardrail",
        _route_after_guardrail,
        {"complete": "complete", "continue": END},
    )
    graph.add_edge("complete", END)
    return graph.compile()