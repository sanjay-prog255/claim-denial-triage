import os
from pathlib import Path
from datetime import date
from dotenv import load_dotenv

load_dotenv()

# Project root directory
BASE_DIR = Path(__file__).resolve().parent.parent

# Configurable resource directory
RESOURCE_DIR = Path(
    os.getenv("RESOURCE_DIR", str(BASE_DIR / "resources"))
)

# Data file paths
DENIALS_PATH = RESOURCE_DIR / "data" / "denials.csv"
PAYERS_PATH = RESOURCE_DIR / "data" / "payers.csv"
KB_DIR = RESOURCE_DIR / "kb"
EVAL_PATH = RESOURCE_DIR / "eval" / "labeled_sample.csv"

# Reference date specified in the assignment
AS_OF_DATE = date(2026, 10, 30)

# LLM configuration
GROQ_MODEL = os.getenv("GROQ_MODEL")

