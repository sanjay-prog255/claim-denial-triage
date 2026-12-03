from decimal import InvalidOperation
from app.tools.data_loader import load_denials, preprocess_denial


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

    if len(matches) > 1:
        return {
            "success": False,
            "error": "Duplicate claim line ID"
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

    print("Claim lookup successful:", result["success"])

    invalid_result = lookup_claim("INVALID_ID")

    print("Invalid claim test:", invalid_result)

    