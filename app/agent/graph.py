from functools import lru_cache

from langgraph.graph import StateGraph, START, END

from app.agent.state import AgentState

from app.agent.nodes import (
    claim_lookup_node,
    preliminary_check_node,
    payer_lookup_node,
    retrieval_node,
    reasoning_node,
    business_rules_node,
    finalize_node
)

from app.schemas import TriageResult


def route_next(state: AgentState):

    if state.get("early_exit", False):
        return "finalize"

    return "continue"


@lru_cache(maxsize=1)
def build_graph():

    workflow = StateGraph(AgentState)

    # Register nodes
    workflow.add_node("claim_lookup", claim_lookup_node)
    workflow.add_node("preliminary_check", preliminary_check_node)
    workflow.add_node("payer_lookup", payer_lookup_node)
    workflow.add_node("retrieval", retrieval_node)
    workflow.add_node("reasoning", reasoning_node)
    workflow.add_node("business_rules", business_rules_node)
    workflow.add_node("finalize", finalize_node)

    # Entry point
    workflow.add_edge(START, "claim_lookup")

    # Conditional edges
    workflow.add_conditional_edges(
        "claim_lookup",
        route_next,
        {
            "continue": "preliminary_check",
            "finalize": "finalize"
        }
    )

    workflow.add_conditional_edges(
        "preliminary_check",
        route_next,
        {
            "continue": "payer_lookup",
            "finalize": "finalize"
        }
    )

    workflow.add_conditional_edges(
        "payer_lookup",
        route_next,
        {
            "continue": "retrieval",
            "finalize": "finalize"
        }
    )

    workflow.add_conditional_edges(
        "retrieval",
        route_next,
        {
            "continue": "reasoning",
            "finalize": "finalize"
        }
    )

    workflow.add_conditional_edges(
        "reasoning",
        route_next,
        {
            "continue": "business_rules",
            "finalize": "finalize"
        }
    )

    # Final edges
    workflow.add_edge("business_rules", "finalize")
    workflow.add_edge("finalize", END)

    return workflow.compile()


def triage_claim(line_id: str) -> TriageResult:

    line_id = line_id.strip()

    if not line_id:
        raise ValueError("Line ID cannot be empty")

    graph = build_graph()

    initial_state = {
        "line_id": line_id,
        "early_exit": False
    }

    final_state = graph.invoke(initial_state)

    return final_state["result"]


if __name__ == "__main__":

    from app.tools.data_loader import get_open_denials

    graph = build_graph()

    print("LangGraph compiled successfully.")

    # Test invalid claim
    print("\nInvalid claim test:")

    result = triage_claim("INVALID_ID")

    print(result.model_dump_json(indent=2))

    # Test an actual open denial
    denials = get_open_denials()

    sample_id = denials.iloc[0]["line_id"]

    print("\nEnd-to-end claim triage:")

    result = triage_claim(sample_id)

    print(result.model_dump_json(indent=2))

    