from decimal import InvalidOperation

from app.tools.data_loader import (
    load_denials,
    preprocess_denial
)


def lookup_claim(line_id: str):

    denials = load_denials()

    matches = denials[
        denials["line_id"] == line_id.strip()
    ]

    if matches.empty:

        return {
            "success": False,
            "error": "Claim line not found"
        }

    # Remove only completely identical records
    matches = matches.drop_duplicates()

    # Conflicting records must not be resolved arbitrarily
    if len(matches) > 1:

        return {
            "success": False,
            "error": "Conflicting records for the same claim line ID"
        }

    try:

        record = preprocess_denial(matches.iloc[0])

        return {
            "success": True,
            "data": record
        }

    except (ValueError, InvalidOperation, KeyError):

        return {
            "success": False,
            "error": "Invalid claim data"
        }


if __name__ == "__main__":

    denials = load_denials()

    sample_id = denials.iloc[0]["line_id"]

    result = lookup_claim(sample_id)

    print("Normal claim lookup:", result["success"])

    duplicate_ids = [
        "DL-0071",
        "DL-0111",
        "DL-0113",
        "DL-0176",
        "DL-0244"
    ]

    print("\nIdentical duplicate tests:")

    for line_id in duplicate_ids:

        result = lookup_claim(line_id)

        print(line_id, ":", result["success"])

    print("\nInvalid claim test:")

    print(lookup_claim("INVALID_ID"))

    