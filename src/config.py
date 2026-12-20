import os
from pathlib import Path
from dotenv import load_dotenv

MAX_BITS = 1000
CIRCUIT_WIDTH = 20

load_dotenv(Path(__file__).resolve().parent.parent / ".env")
# "classical", "simulator", "ibm"
BACKEND = os.getenv("RANQ_BACKEND", "simulator")
IBM_TOKEN = os.getenv("IBM_TOKEN")
IBM_CRN = os.getenv("IBM_CRN")
# Anchored to the repo root so the log lands in one place wherever the app is started.
LOG_FILE = Path(__file__).resolve().parent.parent / "calls.jsonl"
