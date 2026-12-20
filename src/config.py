import os
from pathlib import Path

MAX_BITS = 1000
CIRCUIT_WIDTH = 20
# "classical", "simulator", "ibm"
BACKEND = "simulator"
IBM_TOKEN = os.getenv("IBM_TOKEN")
IBM_CRN = os.getenv("IBM_CRN")
# Anchored to the repo root so the log lands in one place wherever the app is started.
LOG_FILE = Path(__file__).resolve().parent.parent / "calls.jsonl"
