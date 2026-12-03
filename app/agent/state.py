from typing import TypedDict, Any

from app.schemas import LLMRecommendation, TriageResult


class AgentState(TypedDict, total=False):

    # Input
    line_id: str

    # Claim and payer information
    claim: dict[str, Any]
    payer: dict[str, Any]

    # Retrieved knowledge
    policy: str
    evidence: list[dict[str, Any]]

    # AI recommendation
    recommendation: LLMRecommendation

    # Workflow control
    error: str
    early_exit: bool

    # Business rules output
    decision: dict[str, Any]

    # Final validated response
    result: TriageResult


if __name__ == "__main__":

    state: AgentState = {
        "line_id": "TEST-001",
        "early_exit": False
    }

    print("Agent state initialized:", state)

    print("Available state fields:")

    for field in AgentState.__annotations__:
        print("-", field)

        