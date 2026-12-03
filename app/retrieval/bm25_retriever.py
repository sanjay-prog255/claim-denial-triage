import re
from datetime import date
from rank_bm25 import BM25Okapi

from app.retrieval.kb_loader import split_markdown
from app.retrieval.policy_selector import select_policy


def tokenize(text):
    return re.findall(r"[a-z0-9]+", text.lower())


def retrieve_bm25(query, sections, top_k=3):

    if not sections or not query.strip():
        return []

    corpus = [
        tokenize(section["heading"] + " " + section["content"])
        for section in sections
    ]

    bm25 = BM25Okapi(corpus)

    scores = bm25.get_scores(tokenize(query))

    ranked_indices = sorted(
        range(len(scores)),
        key=lambda i: scores[i],
        reverse=True
    )

    results = []

    for index in ranked_indices[:top_k]:

        if scores[index] <= 0:
            continue

        result = dict(sections[index])
        result["score"] = float(scores[index])

        results.append(result)

    return results


if __name__ == "__main__":

    policy = select_policy(
        "PYR-101",
        date(2026, 8, 15)
    )

    if policy["success"]:

        sections = split_markdown(
            policy["content"],
            policy["citation"]
        )

        query = "CARC 197 prior authorization retro authorization"

        results = retrieve_bm25(query, sections)

        print("Query:", query)
        print("Policy:", policy["filename"])
        print("-" * 40)

        for result in results:
            print("Heading:", result["heading"])
            print("Score:", round(result["score"], 4))
            print("Citation:", result["citation"])
            print("-" * 40)

    else:
        print("Error:", policy["error"])

        