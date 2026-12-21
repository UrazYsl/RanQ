# Findings

Phase 4 research: do the classical, simulator and hardware backends produce bits that can be told apart by basic randomness tests?

## Method

- **Data:** 10 requests of 1000 bits on each backend, 10,000 bits per backend, collected on 2026-12-20 with `analysis/collect.py` (see `data_collection.md`). Every request was identical, and every call was recorded by the logging wrapper.
- **Backends:** `classical` (Python's `random.randint`, a pseudo-random generator), `simulator` (Qiskit Aer running the same Hadamard circuit locally) and `ibm` (real hardware, all 30 jobs ran on `ibm_kingston`).
- **Analysis:** `analysis/analyze.py` joins the finished jobs of each backend into one bit string and reports the fraction of ones plus two tests from NIST SP 800-22. The frequency (monobit) test checks whether ones and zeros are balanced. The runs test checks whether the bits switch between 0 and 1 about as often as random bits should. Each test gives a p-value. Below 0.01 counts as evidence against randomness. At or above 0.01 there is no such evidence, which is not a proof of randomness.

## Results

| backend | bits | ones | fraction of ones | monobit p | runs p |
|---|---|---|---|---|---|
| classical | 10,000 | 5,044 | 0.5044 | 0.379 | 0.121 |
| simulator | 10,000 | 5,040 | 0.5040 | 0.424 | 0.553 |
| ibm | 10,000 | 4,966 | 0.4966 | 0.497 | 0.296 |

All three backends pass both tests. The fraction of ones is within 0.5 percentage points of 0.5 on every backend, and the differences between backends are well inside the normal sampling noise for 10,000 bits (one standard deviation is about 50 ones, or 0.5 percentage points).

Hardware jobs took about 10 seconds each, with two taking about 80 seconds, so the queue was short on the day of collection.

## Limits

- **The tests cannot tell a good pseudo-random generator from quantum randomness.** A well-made classical generator passes these tests too, so passing says nothing about the source. These results do not show a quantum advantage.
- **The simulator is not a source of true randomness.** As far as we know, Qiskit Aer draws its measurement outcomes from a software random number generator, so the "quantum" simulator is pseudo-random under the hood. This is worth checking against the Aer documentation before it is cited.
- **Small sample.** 10,000 bits per backend can only detect fairly large biases. Subtle flaws would need far more data.
- **Two tests only.** Passing the frequency and runs tests does not cover other patterns, for example correlations between bits that are far apart.
- **One chip, one day.** All hardware bits came from `ibm_kingston` on a single day. Real devices drift, and readout errors can bias results on other chips or at other times.
- **No correction for several tests.** Six p-values were computed, and a single low p-value among many would not by itself be strong evidence.
- **Each request was a fresh job.** The comparison used 1000-bit requests. Other request sizes were not tested.
