from app.agent.state import AgentState

from app.tools.claim_lookup import lookup_claim
from app.tools.payer_lookup import lookup_payer

from app.retrieval.hybrid_retriever import retrieve_hybrid

from app.llm.reasoner import generate_recommendation

from app.services.business_rules import (
    apply_business_rules,
    needs_review
)

from app.schemas import TriageResult


def claim_lookup_node(state: AgentState):

    result = lookup_claim(state["line_id"])

    if not result["success"]:
        return {
            "error": result["error"],
            "early_exit": True
        }

    return {
        "claim": result["data"]
    }


def preliminary_check_node(state: AgentState):

    claim = state["claim"]
    amount = claim["billed_amount"]

    if not amount.is_finite():

        return {
            "error": "Invalid billed amount.",
            "early_exit": True
        }

    if claim["status"] != "OPEN":

        return {
            "error": "Claim line is not open for triage.",
            "early_exit": True
        }

    # Credit adjustments do not require an LLM call
    if amount < 0:

        decision = apply_business_rules(
            "NO_ACTION",
            claim,
            {},
            "Credit adjustment."
        )

        return {
            "decision": decision,
            "early_exit": True
        }

    return {
        "early_exit": False
    }


def payer_lookup_node(state: AgentState):

    result = lookup_payer(
        state["claim"]["payer_name"]
    )

    if not result["success"]:

        return {
            "error": result["error"],
            "early_exit": True
        }

    return {
        "payer": result["data"]
    }


def retrieval_node(state: AgentState):

    try:

        result = retrieve_hybrid(
            state["claim"],
            state["payer"]
        )

    except (OSError, ValueError, KeyError, TypeError):

        return {
            "error": "Unable to retrieve reliable policy evidence.",
            "early_exit": True
        }

    if not result["success"]:

        return {
            "error": result["error"],
            "early_exit": True
        }

    return {
        "policy": result["policy"],
        "evidence": result["evidence"]
    }


def reasoning_node(state: AgentState):

    recommendation = generate_recommendation(
        state["claim"],
        state["payer"],
        state["evidence"]
    )

    if recommendation.action is None:

        return {
            "recommendation": recommendation,
            "error": recommendation.reason,
            "early_exit": True
        }

    return {
        "recommendation": recommendation
    }


def business_rules_node(state: AgentState):

    recommendation = state["recommendation"]

    decision = apply_business_rules(
        recommendation.action.value,
        state["claim"],
        state["payer"],
        recommendation.reason
    )

    return {
        "decision": decision
    }


def finalize_node(state: AgentState):

    recommendation = state.get("recommendation")

    citations = (
        list(recommendation.citations)
        if recommendation
        else []
    )

    if state.get("error"):

        decision = needs_review(
            state["error"]
        )

    else:

        decision = state.get("decision")

        if decision is None:

            decision = needs_review(
                "Unable to complete claim triage."
            )

    # Cite the general workflow rule when an action
    # changes because its deadline has expired.
    if (
        recommendation
        and recommendation.action is not None
        and decision["action"] == "WRITE_OFF_REQUEST"
        and recommendation.action.value != "WRITE_OFF_REQUEST"
    ):

        citations.append(
            "kb/carc_rarc_reference.md#working-a-denied-line"
        )

    # Credit adjustment and approval rules come
    # from the supplied data documentation.
    if (
        decision["status"] == "PENDING_APPROVAL"
        or (
            state.get("claim")
            and state["claim"]["billed_amount"].is_finite()
            and state["claim"]["billed_amount"] < 0
            and decision["action"] == "NO_ACTION"
        )
    ):

        citations.append("data/README.md")

    result = TriageResult(
        line_id=state["line_id"],
        action=decision["action"],
        deadline=decision["deadline"],
        status=decision["status"],
        reason=decision["reason"],
        citations=list(dict.fromkeys(citations))
    )

    return {
        "result": result
    }


if __name__ == "__main__":

    from decimal import Decimal

    # Test invalid claim lookup
    invalid_state = {
        "line_id": "INVALID_ID"
    }

    print(
        "Invalid claim test:",
        claim_lookup_node(invalid_state)
    )

    # Test credit adjustment
    credit_state = {
        "line_id": "TEST-CREDIT",
        "claim": {
            "status": "OPEN",
            "billed_amount": Decimal("-100.00")
        }
    }

    credit_result = preliminary_check_node(
        credit_state
    )

    credit_state.update(credit_result)

    final_credit = finalize_node(credit_state)

    print("\nCredit adjustment test:")

    print(
        final_credit["result"].model_dump_json(indent=2)
    )

    # Test human review
    review_state = {
        "line_id": "TEST-REVIEW",
        "error": "Unknown payer",
        "early_exit": True
    }

    final_review = finalize_node(review_state)

    print("\nHuman review test:")

    print(
        final_review["result"].model_dump_json(indent=2)
    )

    