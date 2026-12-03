import os

from functools import lru_cache
from langchain_groq import ChatGroq

from app.config import GROQ_MODEL


@lru_cache(maxsize=1)
def get_llm():

    api_key = os.getenv("GROQ_API_KEY")

    if not api_key:
        raise ValueError("GROQ_API_KEY is not configured")

    if not GROQ_MODEL:
        raise ValueError("GROQ_MODEL is not configured")

    return ChatGroq(
        model=GROQ_MODEL,
        temperature=0,
        timeout=60,
        max_retries=2
    )


if __name__ == "__main__":

    llm = get_llm()

    print("Provider: Groq")
    print("Model:", GROQ_MODEL)

    response = llm.invoke(
        "Reply with only the word CONNECTED."
    )

    print("Response:", response.content)

    print(
        "Cached instance:",
        get_llm() is llm
    )