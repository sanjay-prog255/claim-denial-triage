from app.llm.provider import get_llm
from app.llm.prompts import build_messages
from app.schemas import LLMRecommendation


def generate_recommendation(claim, payer, evidence):

    if not evidence:
        return LLMRecommendation(
            action=None,
            reason="Insufficient policy evidence for a recommendation.",
            citations=[]
        )

    try:

        llm = get_llm()

        structured_llm = llm.with_structured_output(
            LLMRecommendation,
            method="function_calling"
        )

        messages = build_messages(
            claim,
            payer,
            evidence
        )

        recommendation = structured_llm.invoke(messages)

        if not isinstance(recommendation, LLMRecommendation):
            raise ValueError("Invalid structured recommendation")

        # Validate citations against retrieved evidence
        allowed_citations = {
            item["citation"]
            for item in evidence
        }

        invalid_citations = [
            citation
            for citation in recommendation.citations
            if citation not in allowed_citations
        ]

        if invalid_citations:
            return LLMRecommendation(
                action=None,
                reason=(
                    "The recommendation contains unsupported "
                    "citations. Refer to a senior biller."
                ),
                citations=[]
            )

        # Every recommended action requires evidence
        if (
            recommendation.action is not None
            and not recommendation.citations
        ):
            return LLMRecommendation(
                action=None,
                reason="The recommendation lacks supporting citations.",
                citations=[]
            )

        # Remove duplicate citations
        recommendation.citations = list(
            dict.fromkeys(recommendation.citations)
        )

        return recommendation

    except Exception:

        # Do not expose raw API errors or claim information
        return LLMRecommendation(
            action=None,
            reason=(
                "Unable to generate a reliable AI recommendation. "
                "Refer to a senior biller."
            ),
            citations=[]
        )


if __name__ == "__main__":

    from datetime import date
    from app.retrieval.hybrid_retriever import retrieve_hybrid

    claim = {
        "dos": date(2026, 8, 15),
        "denial_date": date(2026, 9, 1),
        "cpt": "70553",
        "modifiers": [],
        "carc": "197",
        "rarc": ""
    }

    payer = {
        "payer_id": "PYR-101",
        "payer_name": "Bluebonnet Health Plan"
    }

    retrieval = retrieve_hybrid(claim, payer)

    if retrieval["success"]:

        recommendation = generate_recommendation(
            claim,
            payer,
            retrieval["evidence"]
        )

        print("Selected policy:", retrieval["policy"])

        print("\nAI Recommendation:")

        print(
            recommendation.model_dump_json(indent=2)
        )

    else:
        print("Retrieval failed:", retrieval["error"])