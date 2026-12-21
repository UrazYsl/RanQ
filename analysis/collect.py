"""One-off collector for issue 52. Usage: python collect.py <requests> <bits_per_request> [url]

Sends identical requests to a running RanQ server and waits for each job, so the
logging wrapper records every one. The backend is whatever the server was started with.
"""

import sys
import time

import httpx

n_requests = int(sys.argv[1])
bits = int(sys.argv[2])
url = sys.argv[3] if len(sys.argv) > 3 else "http://127.0.0.1:8000"

with httpx.Client(base_url=url, timeout=30) as c:
    for i in range(1, n_requests + 1):
        job = c.post("/quantum/bits", json={"groups": {"bits": bits}})
        job.raise_for_status()
        job_id = job.json()["job_id"]
        backend = job.json()["backend"]
        while True:
            r = c.get(f"/quantum/bits/{job_id}")
            if r.status_code != 200:
                print(
                    f"request {i}: job {job_id} failed with {r.status_code}: {r.text}"
                )
                break
            if r.json()["status"] == "done":
                print(f"request {i}/{n_requests} done on {backend}")
                break
            time.sleep(5)
