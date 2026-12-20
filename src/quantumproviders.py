from qiskit import QuantumCircuit
from qiskit_aer import AerSimulator
from qiskit_ibm_runtime import QiskitRuntimeService, SamplerV2
from qiskit.transpiler import StagedPassManager
from qiskit.transpiler.preset_passmanagers import generate_preset_pass_manager
from random import randint
from math import ceil
from config import CIRCUIT_WIDTH, IBM_CRN, IBM_TOKEN, LOG_FILE
from datetime import datetime, timezone
import json


class QuantumProvider:
    name: str

    def __init__(self, name: str):
        self.name = name

    def generate_qubits(self, groups: dict[str, int]) -> dict[str, str]:
        raise NotImplementedError

    # Submit and poll keeps every backend behind the same non-blocking interface.
    # submit() returns a handle, poll(handle) returns the bits, or None while still queued.
    # Instant backends just compute in submit() and hand the result back as the handle.
    def submit(self, groups: dict[str, int]):
        return self.generate_qubits(groups)

    def poll(self, handle) -> dict[str, str] | None:
        return handle


class ClassicalProvider(QuantumProvider):
    def __init__(self):
        super().__init__("classical")

    def generate_qubits(self, groups: dict[str, int]) -> dict[str, str]:
        bits = {}
        bitstr = ""
        for attribute in groups:
            for _ in range(groups.get(attribute)):
                bitstr += str(randint(0, 1))
            bits[attribute] = bitstr
            bitstr = ""
        return bits


def circuit_builder() -> QuantumCircuit:
    # Hadamard Gate(h) puts each qubit into superposition
    # measure_all collapses them into bits
    qc = QuantumCircuit(CIRCUIT_WIDTH)
    for q in range(CIRCUIT_WIDTH):
        qc.h(q)
    qc.measure_all()
    return qc


def slice_bits(q_str: str, groups: dict[str, int]) -> dict[str, str]:
    group_results = {}
    iteration = 0
    for key in groups.keys():
        group_results[key] = q_str[iteration : iteration + groups[key]]
        iteration += groups[key]
    return group_results


class SimulatorProvider(QuantumProvider):
    def __init__(self):
        super().__init__("simulator")

    def generate_qubits(self, groups: dict[str, int]) -> dict[str, str]:
        total_random = sum(groups.values())
        q_str = ""
        # When total bits are 0, get_memory() crashes
        if total_random > 0:
            qc = circuit_builder()
            sim = AerSimulator()
            # Run enough shots to cover the total, concatenate, then slice into groups
            shots = ceil(total_random / CIRCUIT_WIDTH)
            job = sim.run(qc, shots=shots, memory=True)
            result = job.result()
            memory = result.get_memory()
            for measurement in memory:
                q_str += measurement

        return slice_bits(q_str, groups)


class IBMProvider(QuantumProvider):
    pass_manager: StagedPassManager

    def __init__(self):
        super().__init__("ibm")
        if not IBM_TOKEN:
            raise ValueError("IBM_TOKEN is required in the .env for IBM Provider")
        if not IBM_CRN:
            raise ValueError("IBM_CRN is required in the .env for IBM Provider")
        self.service = QiskitRuntimeService(
            channel="ibm_quantum_platform", token=IBM_TOKEN, instance=IBM_CRN
        )
        # least_busy() already filters for online providers that aren't simulations.
        self.backend = self.service.least_busy(min_num_qubits=CIRCUIT_WIDTH)
        self.pass_manager = generate_preset_pass_manager(
            backend=self.backend, optimization_level=1
        )

    def submit(self, groups: dict[str, int]):
        total_random = sum(groups.values())
        # When total bits are 0, there is nothing to submit
        if total_random == 0:
            return None, groups
        qc = circuit_builder()
        # Hardware only runs its native gates, so transpile before submitting
        isa_circuit = self.pass_manager.run(qc)
        # Run enough shots to cover the total, concatenate, then slice into groups
        shots = ceil(total_random / CIRCUIT_WIDTH)
        sampler = SamplerV2(mode=self.backend)
        return sampler.run([isa_circuit], shots=shots), groups

    def poll(self, handle) -> dict[str, str] | None:
        job, groups = handle
        if job is None:
            return slice_bits("", groups)
        if not job.in_final_state():
            return None
        # result() raises if the job errored or was cancelled
        result = job.result()
        # measure_all names its classical register "meas"
        q_str = "".join(result[0].data.meas.get_bitstrings())
        return slice_bits(q_str, groups)


class LoggingWrapper(QuantumProvider):
    provider: QuantumProvider

    def __init__(self, prov: QuantumProvider):
        self.provider = prov
        super().__init__(prov.name)

    def submit(self, groups: dict[str, int]):
        handle = self.provider.submit(groups)
        backend = getattr(self.provider, "backend", None)
        machine = backend.name if backend else self.name
        record = {
            "event": "submit",
            "provider": self.name,
            "machine": machine,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "groups": groups,
        }
        with open(LOG_FILE, "a") as f:
            f.write(json.dumps(record) + "\n")
        return handle

    def poll(self, handle) -> dict[str, str] | None:
        return self.provider.poll(handle)
