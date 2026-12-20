# RanQ API Contract

The contract between Godot (the game) and the RanQ quantum service. The service provides raw quantum random bits. It knows nothing about what the bits mean; the game decides how to interpret them.

## Endpoints

Bits are requested as a job, because a real hardware queue can take minutes to hours and a single open request would time out.

```
POST /quantum/bits            submit a request, returns a job id at once (202)
GET  /quantum/bits/{job_id}   poll the job until it is done
```

## Request

```json
{ "groups": { "attr1": 3, "attr2": 2, "attr3": 3 } }```

`groups` is a list of group sizes. Each key is a name of an attribute you choose, and its value is how many bits that group needs.
The names are just labels for you to to identify each group, which the service won't know.
The example above asks for three groups: attr1 (3 bits), attr2 (2 bits), and attr3 (3 bits), for 8 bits total.

## Response

Submitting returns immediately:

```json
{ "job_id": "9f1c...", "backend": "ibm" }
```

Polling returns `{ "status": "pending", "backend": "ibm" }` while the job is queued or running, then once it is done:

```json
{ "status": "done", "bits": { "attr1": "011", "attr2": "01", "attr3": "001" }, "backend": "simulator" }
```

A result is delivered once, then the job is dropped. An unknown or already delivered job id returns 404. A job that errored or was cancelled on the hardware returns 502. Classical and simulator jobs finish instantly, so the first poll is already `done`. Jobs are kept in memory and are lost if the service restarts.

`bits` returns one bit string per requested group, under the same name. Each is a string of "0" and "1" of the requested length.
`backend` names the provider that produced the bits (`classical`, `simulator`, or `ibm`). Used for logging and the research comparison.

## Rules

- Total bits requested (sum of `groups` values) is capped at 1000. Set in server config, changeable.
- Backend is chosen server-side via the `RANQ_BACKEND` setting (default `simulator`). The caller never specifies it.
- Bits are always returned as strings of "0" and "1".
- Each requested group name appears in the response under the same name. Groups are independent, so a problem with one does not shift or affect the others.
- The caller interprets the bits. The service knows nothing game-specific.

## Usage example

To generate an enemy with three single-bit attributes (wings, armored, ranged) and one two-bit attribute (size), the game sends:

```json
{ "groups": { "wings": 1, "armored": 1, "ranged": 1, "size": 2 } }
```

and reads the response chunks in order: chunk 0 is wings, chunk 1 is armored, chunk 2 is ranged, chunk 3 is size (read as a 2-bit value). The mapping from bits to meaning lives entirely in the game.