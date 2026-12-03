import pandas as pd
from app.config import DENIALS_PATH, PAYERS_PATH


def load_denials():
    return pd.read_csv(
        DENIALS_PATH,
        dtype=str,
        keep_default_na=False
    )


def load_payers():
    return pd.read_csv(
        PAYERS_PATH,
        dtype=str,
        keep_default_na=False
    )


if __name__ == "__main__":
    denials = load_denials()
    payers = load_payers()

    print("Denials loaded:", len(denials))
    print("Payers loaded:", len(payers))
    print("Denial columns:", denials.columns.tolist())

    