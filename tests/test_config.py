import sys
import os
import importlib
from pathlib import Path

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
import dotenv
import config


# The real .env holds credentials, so the test only checks that config asks
# dotenv for the repo-root .env, wherever the app is started from.
def test_config_loads_env_file_from_repo_root(monkeypatch):
    paths = []
    monkeypatch.setattr(dotenv, "load_dotenv", lambda path: paths.append(Path(path)))
    importlib.reload(config)
    expected = Path(config.__file__).resolve().parent.parent / ".env"
    assert paths == [expected]
    monkeypatch.undo()
    importlib.reload(config)


def test_backend_defaults_to_simulator_and_reads_env_var(monkeypatch):
    monkeypatch.setattr(dotenv, "load_dotenv", lambda path: None)
    monkeypatch.delenv("RANQ_BACKEND", raising=False)
    importlib.reload(config)
    assert config.BACKEND == "simulator"
    monkeypatch.setenv("RANQ_BACKEND", "classical")
    importlib.reload(config)
    assert config.BACKEND == "classical"
    monkeypatch.undo()
    importlib.reload(config)
