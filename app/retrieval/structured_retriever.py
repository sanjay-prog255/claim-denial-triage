from app.retrieval.kb_loader import load_reference


def retrieve_carc(carc: str):
    carc = str(carc).strip()
    sections = load_reference()

    for section in sections:
        if section["heading"] == f"CARC {carc}":
            return section

    return None


def retrieve_rarc(rarc: str):
    rarc = rarc.strip().upper()

    if not rarc:
        return None

    sections = load_reference()

    for section in sections:

        if section["heading"] != "Remittance Advice Remark Codes":
            continue

        for line in section["content"].splitlines():

            if not line.strip().startswith("|"):
                continue

            columns = line.strip().strip("|").split("|")

            if len(columns) != 2:
                continue

            code = columns[0].strip()
            description = columns[1].strip()

            if code == rarc:
                return {
                    "heading": f"RARC {rarc}",
                    "content": description,
                    "source": section["source"],
                    "citation": section["citation"]
                }

    return None


def retrieve_structured(carc: str, rarc: str = ""):

    carc_result = retrieve_carc(carc)

    if carc_result is None:
        return {
            "success": False,
            "error": "Unknown CARC code",
            "evidence": []
        }

    evidence = [carc_result]

    rarc_result = retrieve_rarc(rarc)

    if rarc_result:
        evidence.append(rarc_result)

    return {
        "success": True,
        "evidence": evidence
    }


if __name__ == "__main__":

    test_cases = [
        ("50", ""),
        ("16", "M76"),
        ("97", "M15"),
        ("197", ""),
        ("236", "M80"),
        ("999", ""),
        ("1970", "")
    ]

    for carc, rarc in test_cases:

        result = retrieve_structured(carc, rarc)

        print("CARC:", carc)
        print("RARC:", rarc)
        print("Success:", result["success"])

        if result["success"]:
            for item in result["evidence"]:
                print("Retrieved:", item["heading"])
                print("Citation:", item["citation"])
        else:
            print("Error:", result["error"])

        print("-" * 40)


        