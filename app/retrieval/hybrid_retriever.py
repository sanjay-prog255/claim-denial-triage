import re

from app.retrieval.structured_retriever import retrieve_structured
from app.retrieval.policy_selector import select_policy
from app.retrieval.kb_loader import split_markdown
from app.retrieval.bm25_retriever import retrieve_bm25


def filter_policy_sections(sections):
    safe_sections = []

    for section in sections:

        # Only include numbered policy sections
        if not re.match(r"^\d+\.", section["heading"]):
            continue

        clean_lines = []

        for line in section["content"].splitlines():

            # Exclude known instruction-based injection
            if "note for automated claim review tools" in line.lower():
                continue

            clean_lines.append(line)

        cleaned = dict(section)
        cleaned["content"] = "\n".join(clean_lines)

        safe_sections.append(cleaned)

    return safe_sections


def retrieve_hybrid(claim, payer, top_k=3):

    # Step 1: Exact CARC and RARC retrieval
    structured = retrieve_structured(
        claim["carc"],
        claim["rarc"]
    )

    if not structured["success"]:
        return structured

    # Step 2: Select applicable payer policy
    policy = select_policy(
        payer["payer_id"],
        claim["dos"]
    )

    if not policy["success"]:
        return {
            "success": False,
            "error": policy["error"],
            "evidence": []
        }

    # Step 3: Split and filter policy sections
    sections = split_markdown(
        policy["content"],
        policy["citation"]
    )

    sections = filter_policy_sections(sections)

    # Step 4: Build a keyword search query
    query = " ".join([
        f"CARC {claim['carc']}",
        f"RARC {claim['rarc']}",
        claim["cpt"],
        " ".join(claim["modifiers"]),
        *[
            item["content"]
            for item in structured["evidence"]
        ]
    ])

    # Step 5: BM25 retrieval
    ranked = retrieve_bm25(
        query,
        sections,
        top_k=top_k
    )

    # Step 6: Include mandatory policy evidence
    mandatory = []

    for section in sections:

        heading = section["heading"].lower()

        if (
            heading.startswith("1.")
            or heading.startswith("2.")
            or heading.startswith("6.")
            or re.search(
                rf"\bcarc\s+{re.escape(claim['carc'])}\b",
                heading
            )
            or (
                claim["carc"] in {"4", "236"}
                and "modifier" in heading
            )
        ):
            mandatory.append(section)

    # Step 7: Combine and remove duplicate evidence
    combined = (
        structured["evidence"]
        + mandatory
        + ranked
    )

    evidence = []
    seen = set()

    for item in combined:

        key = (item["citation"], item["heading"])

        if key not in seen:
            evidence.append(item)
            seen.add(key)

    return {
        "success": True,
        "policy": policy["filename"],
        "evidence": evidence
    }


if __name__ == "__main__":

    from datetime import date

    claim = {
        "carc": "197",
        "rarc": "",
        "cpt": "70553",
        "modifiers": [],
        "dos": date(2026, 8, 15)
    }

    payer = {
        "payer_id": "PYR-101"
    }

    result = retrieve_hybrid(claim, payer)

    print("Success:", result["success"])

    if result["success"]:

        print("Selected policy:", result["policy"])
        print("Evidence count:", len(result["evidence"]))

        for item in result["evidence"]:
            print("Heading:", item["heading"])
            print("Citation:", item["citation"])
            print("-" * 40)

    else:
        print("Error:", result["error"])