import sys
import os
import json

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "analysis"))
import pytest
import analyze


def write_log(path, lines):
    path.write_text("\n".join(json.dumps(line) for line in lines) + "\n")


def done(job_id, provider, bits):
    return {
        "event": "done",
        "job_id": job_id,
        "provider": provider,
        "bits": {"bits": bits},
    }


def test_load_runs_keeps_only_done_rows(tmp_path):
    log = tmp_path / "calls.jsonl"
    write_log(
        log,
        [
            {"event": "submit", "job_id": "a", "provider": "classical"},
            done("a", "classical", "01"),
            {"event": "submit", "job_id": "b", "provider": "ibm"},
            {"event": "failed", "job_id": "b", "provider": "ibm", "error": "x"},
        ],
    )
    runs = analyze.load_runs(log)
    assert list(runs["job_id"]) == ["a"]


def test_bit_strings_joins_jobs_per_provider(tmp_path):
    log = tmp_path / "calls.jsonl"
    write_log(
        log,
        [
            done("a", "classical", "01"),
            done("b", "ibm", "11"),
            done("c", "classical", "00"),
        ],
    )
    assert analyze.bit_strings(analyze.load_runs(log)) == {
        "classical": "0100",
        "ibm": "11",
    }


def test_ones_fraction():
    assert analyze.ones_fraction("0110") == 0.5
    assert analyze.ones_fraction("1110") == 0.75


# Worked examples from NIST SP 800-22 (sections 2.1.4 and 2.3.4).
def test_monobit_matches_nist_example():
    assert analyze.monobit_p("1011010101") == pytest.approx(0.527089, abs=1e-6)


def test_runs_matches_nist_example():
    assert analyze.runs_p("1001101011") == pytest.approx(0.147232, abs=1e-6)


def test_all_zeros_fail_both_tests():
    bits = "0" * 1000
    assert analyze.monobit_p(bits) < 0.01
    assert analyze.runs_p(bits) == 0.0


def test_alternating_bits_pass_monobit_but_fail_runs():
    bits = "01" * 500
    assert analyze.monobit_p(bits) == pytest.approx(1.0)
    assert analyze.runs_p(bits) < 0.01


def test_summary_has_one_row_per_backend():
    table = analyze.summary({"b": "0110", "a": "1111"})
    assert list(table.index) == ["a", "b"]
    assert table.loc["a", "ones"] == 4
    assert table.loc["b", "fraction_ones"] == 0.5
