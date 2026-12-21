import math
import sys

import pandas as pd


# Filters the log for finished jobs, returns the log as a DataFrame
def load_runs(path: str) -> pd.DataFrame:
    frame = pd.read_json(path, lines=True)
    return frame[frame["event"] == "done"]


def bit_strings(runs: pd.DataFrame) -> dict[str, str]:
    strings: dict[str, str] = {}
    for provider, d in zip(runs["provider"], runs["bits"]):
        strings[provider] = strings.get(provider, "") + "".join(d.values())
    return strings


def ones_fraction(bits: str) -> float:
    return bits.count("1") / len(bits)


# NIST SP 800-22 frequency (monobit) test: are ones and zeros balanced?
def monobit_p(bits: str) -> float:
    n = len(bits)
    s = bits.count("1") - bits.count("0")
    return math.erfc(abs(s) / math.sqrt(n) / math.sqrt(2))


# NIST SP 800-22 runs test: does the sequence switch between 0 and 1 as often as
# random bits should? A run is an unbroken stretch of the same bit.
def runs_p(bits: str) -> float:
    n = len(bits)
    pi = ones_fraction(bits)
    # The test is only valid when the ones fraction is near 1/2, otherwise it fails.
    if pi in (0.0, 1.0) or abs(pi - 0.5) >= 2 / math.sqrt(n):
        return 0.0
    runs = 1 + sum(a != b for a, b in zip(bits, bits[1:]))
    expected = 2 * n * pi * (1 - pi)
    return math.erfc(abs(runs - expected) / (2 * math.sqrt(2 * n) * pi * (1 - pi)))


def summary(strings: dict[str, str]) -> pd.DataFrame:
    rows = {
        name: {
            "bits": len(bits),
            "ones": bits.count("1"),
            "fraction_ones": ones_fraction(bits),
            "monobit_p": monobit_p(bits),
            "runs_p": runs_p(bits),
        }
        for name, bits in sorted(strings.items())
    }
    return pd.DataFrame.from_dict(rows, orient="index")


if __name__ == "__main__":
    table = summary(bit_strings(load_runs(sys.argv[1])))
    print(table.to_string(float_format=lambda x: f"{x:.4f}"))
    print("p >= 0.01 means no evidence against randomness. It does not prove it.")
