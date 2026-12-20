import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
import pytest
import quantumproviders


# Send the call log to a temp file so tests never write to the real calls.jsonl.
@pytest.fixture(autouse=True)
def temp_log_file(tmp_path, monkeypatch):
    monkeypatch.setattr(quantumproviders, "LOG_FILE", tmp_path / "calls.jsonl")
