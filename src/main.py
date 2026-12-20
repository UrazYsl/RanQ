from uuid import uuid4

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, AfterValidator
from typing import Annotated

from config import MAX_BITS, BACKEND
from quantumproviders import (
    ClassicalProvider,
    SimulatorProvider,
    IBMProvider,
    LoggingWrapper,
)

app = FastAPI()
# Using classes instead of objects, as I don't want creating and entering IBM account details required if you don't intend on using the hardware.
providers = {
    "classical": ClassicalProvider,
    "simulator": SimulatorProvider,
    "ibm": IBMProvider,
}
if BACKEND not in list(providers):
    raise ValueError(
        f"Unknown RANQ_BACKEND: {BACKEND}. Choose one of: {','.join(providers)}"
    )
active_provider = LoggingWrapper(providers[BACKEND]())


def int_validation(value: int) -> int:
    if value < 0:
        raise ValueError("Value must be larger or equal to 0")
    return value


def str_validation(attribute: str) -> str:
    if attribute == "":
        raise ValueError("Attribute name must not be empty")
    return attribute


def dict_validation(groups: dict[str, int]) -> dict:
    totl = sum(groups.values())
    if totl > MAX_BITS:
        raise ValueError(f"Total value cannot be larger than max bits: {MAX_BITS}")
    return groups


# No entanglement and other fancy stuff yet
# Dict validates separately for max bit count, int checks for negative values.
class QInput(BaseModel):
    groups: Annotated[
        dict[
            Annotated[str, AfterValidator(str_validation)],
            Annotated[int, AfterValidator(int_validation)],
        ],
        AfterValidator(dict_validation),
    ]


# Basic health check
@app.get("/")
def read_root():
    return {"status": "ok"}


# Submit a bit request and return a job id at once, so a long hardware queue never holds the connection.
# Not using async because submit() can compute, and the thread pool keeps that off the event loop.
# ponytail: jobs live in memory and are lost on restart, a result is delivered once then dropped.
jobs: dict[str, object] = {}


@app.post("/quantum/bits", status_code=202)
def submit(qinput: QInput):
    job_id = uuid4().hex
    jobs[job_id] = active_provider.submit(qinput.groups)
    return {"job_id": job_id, "backend": active_provider.name}


# Poll for the result: "pending" until the provider has the bits, then "done" with them.
@app.get("/quantum/bits/{job_id}")
def poll(job_id: str):
    if job_id not in jobs:
        raise HTTPException(status_code=404, detail="Unknown job id")
    try:
        bits = active_provider.poll(jobs[job_id])
    except Exception as e:
        del jobs[job_id]
        raise HTTPException(status_code=502, detail=f"Job failed: {e}")
    if bits is None:
        return {"status": "pending", "backend": active_provider.name}
    del jobs[job_id]
    return {"status": "done", "bits": bits, "backend": active_provider.name}
