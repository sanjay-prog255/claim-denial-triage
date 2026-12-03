from app.tools.data_loader import load_payers


def normalize_name(name):
    return " ".join(name.strip().casefold().split())


def lookup_payer(payer_name: str):
    payers = load_payers()
    search_name = normalize_name(payer_name)

    matches = []

    for _, row in payers.iterrows():

        names = [row["payer_name"]]
        names.extend(row["aliases"].split("|"))

        normalized_names = {
            normalize_name(name)
            for name in names
            if name.strip()
        }

        if search_name in normalized_names:
            matches.append(dict(row))

    if not matches:
        return {
            "success": False,
            "error": "Unknown payer"
        }

    if len(matches) > 1:
        return {
            "success": False,
            "error": "Ambiguous payer name"
        }

    try:
        payer = matches[0]

        payer["appeal_window_days"] = int(
            payer["appeal_window_days"]
        )

        payer["timely_filing_days"] = int(
            payer["timely_filing_days"]
        )

        payer["window_type"] = (
            payer["window_type"].strip().lower()
        )

        if payer["window_type"] not in {"calendar", "business"}:
            raise ValueError("Invalid window type")

        if min(
            payer["appeal_window_days"],
            payer["timely_filing_days"]
        ) <= 0:
            raise ValueError("Invalid deadline window")

        return {
            "success": True,
            "data": payer
        }

    except (ValueError, KeyError):
        return {
            "success": False,
            "error": "Invalid payer data"
        }


if __name__ == "__main__":
    payers = load_payers()

    for _, row in payers.iterrows():

        result = lookup_payer(row["payer_name"])
        print("Payer:", row["payer_name"])
        print("Lookup successful:", result["success"])

        for alias in row["aliases"].split("|"):
            if alias.strip():
                result = lookup_payer(alias)
                print("Alias:", alias)
                print("Alias resolved:", result["success"])

        print("-" * 40)

    print("Unknown payer test:", lookup_payer("UNKNOWN_PAYER"))


    