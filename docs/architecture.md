# RanQ #
RanQ is an open source Godot extension that provides the true randomness of quantum measurement for procedural generation. It uses Qiskit to interact with the quantum computer (or simulation) and a FastAPI interface for Godot. The service provides raw random bits; the game decides what they mean.

Basic Pipeline:
Quantum Service <-> Qiskit <-> FastAPI <-> Godot

# Components #
## Quantum Computer/Simulator ##
This part of the extension is where the true randomness happens. By either simulating or connecting to a quantum computer, we measure the state of its qubits to produce raw random bits.

## Qiskit ##
Qiskit helps us build and run the circuits for quantum computers so that we can get the measured bits back.

## FastAPI ##
FastAPI is the middle layer that receives bit requests, selects the backend based on server config, and returns the raw bits. It sets up the communication between Qiskit and Godot.

## Godot ##
Godot is an open source game engine which the extension is based on. It requests raw bits from the service and runs its own generation logic on them, deciding what each bit means. Godot won't know a quantum backend exists, it just asks for bits.

# Connections #
## Godot to FastAPI ##
Godot submits a bit request through FastAPI and polls for the result, while FastAPI runs the Qiskit circuit. Godot then does all the generation on its side.

## FastAPI to Qiskit ##
FastAPI delivers the requests to Qiskit's quantum circuits, and the reverse. Both live in the same service as both are Python based.

## Qiskit to Quantum Computer/Simulator ##
Qiskit authenticates with an API token and instance CRN, picks a backend (a real machine or a simulator), transpiles the circuit so it matches that specific hardware's layout, submits it as a job, and because real hardware has a queue, hands back a job id at once instead of waiting. Godot polls until the job is done and the bits are ready.

# Design Choices #
## Raw Bits, Not Game Content ##
The service returns raw quantum bits rather than finished game content like enemies or items. The game reads those bits and runs its own generation logic to decide what they mean.

This keeps RanQ general. The service knows nothing about wings, enemies, or any game-specific idea, so any game can use it, not just our roguelike. It also keeps the generation logic in the game where the game knowledge lives, and it is efficient since the service only ever measures qubits and hands back bits.

## Provider Abstraction ##
Instead of just connecting to a quantum computer or running on simulation, the extension is a swappable interface with classical, simulator, and real hardware implementations behind it.

This lets us test and develop without any quantum hardware since the classical and simulator backends run locally for free, and it makes the research comparison easy because switching from classical to quantum is just a config change rather than a rewrite.

## Server-Side Backend Selection ##
The caller never picks the backend. The active backend (classical, simulator, or real hardware) is chosen by server config. The game just asks for bits and does not know or care which backend served them.

The backend is set with the `RANQ_BACKEND` setting (`classical`, `simulator` or `ibm`). It defaults to `simulator`, so nobody needs an account or any setup to try RanQ. The setting can live in `.env` or be set in the terminal, and a terminal value wins over the file. RanQ loads `.env` from the repo root on its own. The value is read once at startup, so switching backend means restarting the server, and an unknown value stops the server at startup with an error that lists the valid names.

Requests are also capped at a configurable limit set in server config, to prevent a single request from asking for an unreasonable amount of bits. The exact request and response shapes are defined in api_contract.md.

## Only The Active Backend Is Created ##
The server only creates the provider that server config selects. The other providers are never created, so their requirements never apply.

This means IBM credentials are only needed when the IBM backend is selected. Anyone using the classical or simulator backend, for development, testing, or just trying RanQ out, does not need an IBM account or a filled in .env. It also keeps CI free of secrets.

## The Endpoint Is The Only Way In ##
All validation (the bit cap, non-negative counts, non-empty group names) lives at the API layer. Providers trust their input and do not re-check it, so they must only be called with requests that have already passed through the endpoint's validation.

This keeps the rules in one place instead of repeating them in every provider. Anything that wraps or calls providers, such as the research logging layer, has to use the same validated input rather than calling a provider with raw values.

## Classical Baseline ##
The classical backend is the control for the research comparison. It uses Python's `random.randint`, which is a pseudo-random generator, so it produces bits that look random but come from a deterministic algorithm. The simulator and hardware backends produce bits from quantum measurement. Because all three sit behind the same provider interface and the same logging wrapper, the same request produces the same log fields on every backend, and the rows can be compared directly. Join each `submit` line to its `done` line on `job_id`, then filter by `provider`.

## Logging Wrapper ##
`LoggingWrapper` sits between the endpoint and the active provider. The endpoint talks to the wrapper, and the wrapper forwards every call to the real provider and returns its answer untouched, so the `/quantum/bits` response never changes. Because the wrapper only depends on the provider interface, it works around any provider without changes inside them.

It appends one JSON object per line to `calls.jsonl` in the repo root (the path is `LOG_FILE` in config, and the file is gitignored). There are three events:
- `submit`: the requested `groups`.
- `done`: the returned `bits` and `duration_s`, which on real hardware includes the queue time.
- `failed`: the `error` text and `duration_s`. The error is still raised, so the API returns its 502 as before.

Every line also holds `job_id`, `provider`, `machine` and `timestamp`. The `job_id` is the wrapper's own, shared by the `submit` and `done`/`failed` lines of one job. `provider` is `classical`, `simulator` or `ibm`. `machine` is the actual backend that served the job, for example the IBM chip picked by `least_busy`, and equals `provider` for the local backends. Polls that find the job still pending are not logged.

## REST as The Bridge ##
Godot and the quantum service talk over REST (HTTP/JSON on localhost), which is enough because generation happens at discrete moments, not every frame.

## Building a Plugin Rather Than an Engine ##
As a small team, we do not have the manpower nor the time to develop and test a game engine. Instead of writing one, we use Godot, which is open source. In addition, we only plan to integrate quantum computers/simulators for generation. So writing a whole engine just to test procedural generation does not make sense.

## Separating Godot From The Quantum Service ##
We separated Godot from the quantum service as both are independent processes in two different languages. The benefit is that neither depends on the other's internals, which allows us to be more flexible. We can rewrite either of the two, or both, and the other wouldn't be affected as long as the REST contract is untouched.