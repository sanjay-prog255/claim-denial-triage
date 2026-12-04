from app.llm.provider import get_llm
from app.llm.prompts import build_messages
from app.schemas import LLMRecommendation


def generate_recommendation(claim, payer, evidence):

    if not evidence:
        return LLMRecommendation(
            action=None,
            reason="Insufficient supporting evidence.",
            citations=[]
        )

    try:
        llm = get_llm()

        structured_llm = llm.with_structured_output(
            LLMRecommendation,
            method="function_calling"
        )

        messages = build_messages(claim, payer, evidence)
        recommendation = structured_llm.invoke(messages)

        if not isinstance(recommendation, LLMRecommendation):
            raise ValueError("Invalid recommendation format")

        valid_citations = {
            item["citation"] for item in evidence
        }

        if any(
            citation not in valid_citations
            for citation in recommendation.citations
        ):
            raise ValueError("Invalid evidence citation")

        if recommendation.action is not None and not recommendation.citations:
            raise ValueError("Missing supporting citations")

        recommendation.citations = list(
            dict.fromkeys(recommendation.citations)
        )

        return recommendation

    except Exception as error:

        print("\n[LLM ERROR]")
        print("Error type:", type(error).__name__)

        status_code = getattr(error, "status_code", None)

        if isinstance(status_code, int):
            print("HTTP status:", status_code)

        response = getattr(error, "response", None)
        headers = getattr(response, "headers", {})

        if status_code == 429:

            print("\n[RATE LIMIT DIAGNOSTICS]")

            rate_limit_headers = [
                "retry-after",
                "x-ratelimit-limit-requests",
                "x-ratelimit-limit-tokens",
                "x-ratelimit-remaining-requests",
                "x-ratelimit-remaining-tokens",
                "x-ratelimit-reset-requests",
                "x-ratelimit-reset-tokens"
            ]

            for name in rate_limit_headers:
                value = headers.get(name)

                if value is not None:
                    print(f"{name}: {value}")

            message = str(error).lower()

            for limit in [
                "tokens per day",
                "tokens per minute",
                "requests per day",
                "requests per minute"
            ]:
                if limit in message:
                    print("Detected quota:", limit)

        return LLMRecommendation(
            action=None,
            reason=(
                "Unable to generate a reliable AI recommendation. "
                "Refer to a senior biller."
            ),
            citations=[]
        )