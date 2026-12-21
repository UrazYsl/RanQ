# Data Collection

How the Phase 4 dataset is produced. The service logs every call to `calls.jsonl` in the repo root (see "Logging Wrapper" in `architecture.md`). A collection run only has to send identical requests to each backend.

## Sample size

10 requests of 1000 bits per backend, 10,000 bits each. The same request (`{"groups": {"bits": 1000}}`) is sent on every backend. 1000 is the per-request cap.

## Running it

`analysis/collect.py` sends the requests to a running server and waits for each job to finish. It does not touch the bits, because the logging wrapper records everything. The backend is whatever the server was started with, so do one run per backend.

1. From `src/`, start the server with one backend: `RANQ_BACKEND=classical uv run uvicorn main:app`
2. In a second terminal, from the repo root: `uv run python analysis/collect.py 10 1000`
3. Stop the server and repeat with `simulator` and `ibm`.

The two arguments are the number of requests and the bits per request. An optional third argument is the server URL (default `http://127.0.0.1:8000`). The `ibm` backend needs `IBM_TOKEN` and `IBM_CRN` in `.env`, and the script waits as long as the hardware queue takes.

## Using the data

Copy `calls.jsonl` to a dated read-only file outside the repo and analyse that copy, so later test runs cannot mix into the results. To compare backends, load the file with pandas (`read_json` with `lines=True`), join each `submit` line to its `done` line on `job_id`, and filter by `provider`. `machine` names the exact IBM chip.
