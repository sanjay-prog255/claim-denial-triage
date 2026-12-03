import pandas as pd
from decimal import Decimal
from datetime import date
from app.config import DENIALS_PATH, PAYERS_PATH


# Load denial records
def load_denials():
    return pd.read_csv(
        DENIALS_PATH,
        dtype=str,
        keep_default_na=False
    )


# Load payer records
def load_payers():
    return pd.read_csv(
        PAYERS_PATH,
        dtype=str,
        keep_default_na=False
    )


# Convert currency string into Decimal
def parse_amount(amount):
    cleaned = amount.replace("$", "").replace(",", "").strip()
    return Decimal(cleaned)


# Convert string into date
def parse_date(value):
    return date.fromisoformat(value.strip())


# Convert semicolon-separated codes into a list
def parse_codes(value):
    return [
        code.strip()
        for code in value.split(";")
        if code.strip()
    ]


# Preprocess an individual denial record
def preprocess_denial(row):
    record = dict(row)

    record["billed_amount"] = parse_amount(record["billed_amount"])
    record["dos"] = parse_date(record["dos"])
    record["denial_date"] = parse_date(record["denial_date"])
    record["modifiers"] = parse_codes(record["modifiers"])
    record["icd10"] = parse_codes(record["icd10"])

    return record


# Retrieve only open denials
def get_open_denials():
    denials = load_denials()
    return denials[denials["status"] == "OPEN"].copy()


# Test data loading and preprocessing
if __name__ == "__main__":
    denials = load_denials()
    payers = load_payers()

    print("Denials loaded:", len(denials))
    print("Payers loaded:", len(payers))
    print("Open denials:", len(get_open_denials()))

    print("Amount parsing:", parse_amount("$1,250.50"))
    print("Date parsing:", parse_date("2026-07-15"))
    print("Code parsing:", parse_codes("59;XE"))

    