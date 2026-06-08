from pathlib import Path

import pytest

from circuit import Circuit


PROJECT_ROOT = Path(__file__).resolve().parents[1]


def load_circuit(filename):
    return Circuit.from_json(PROJECT_ROOT / filename)


def test_and_or_not_truth_table():
    circuit = load_circuit("and_or_not.json")

    expected_outputs = {
        (0, 0, 0): 1,
        (0, 0, 1): 0,
        (0, 1, 0): 1,
        (0, 1, 1): 0,
        (1, 0, 0): 1,
        (1, 0, 1): 0,
        (1, 1, 0): 1,
        (1, 1, 1): 1,
    }

    for (a, b, c), expected in expected_outputs.items():
        result = circuit.evaluate({"A": a, "B": b, "C": c})
        assert result == {"OUT": expected}


def test_fault_injection_on_primary_input():
    circuit = load_circuit("and_or_not.json")

    # Without the fault: A=1, B=1, C=1 => OUT = (1 AND 1) OR NOT(1) = 1
    good_outputs = circuit.evaluate({"A": 1, "B": 1, "C": 1})

    # With A stuck-at-0: OUT = (0 AND 1) OR NOT(1) = 0
    faulty_outputs = circuit.evaluate(
        {"A": 1, "B": 1, "C": 1},
        fault={"wire": "A", "stuck_at": 0},
    )

    assert good_outputs == {"OUT": 1}
    assert faulty_outputs == {"OUT": 0}


def test_fault_injection_on_internal_wire():
    circuit = load_circuit("and_or_not.json")

    # Without the fault: A=1, B=1, C=1 => AB=1, OUT=1
    good_outputs = circuit.evaluate({"A": 1, "B": 1, "C": 1})

    # With AB stuck-at-0: OUT = 0 OR NOT(1) = 0
    faulty_outputs = circuit.evaluate(
        {"A": 1, "B": 1, "C": 1},
        fault={"wire": "AB", "stuck_at": 0},
    )

    assert good_outputs == {"OUT": 1}
    assert faulty_outputs == {"OUT": 0}


def test_missing_input_raises_value_error():
    circuit = load_circuit("and_or_not.json")

    with pytest.raises(ValueError, match="Missing input value for C"):
        circuit.evaluate({"A": 1, "B": 0})


def test_generate_stuck_at_faults_contains_both_fault_types_for_each_wire():
    circuit = load_circuit("and_or_not.json")

    wires = circuit.get_all_wires()
    faults = circuit.generate_stuck_at_faults()

    assert len(faults) == 2 * len(wires)

    for wire in wires:
        assert {"wire": wire, "stuck_at": 0} in faults
        assert {"wire": wire, "stuck_at": 1} in faults


def test_parity_checker_truth_table():
    circuit = load_circuit("parity_checker.json")

    expected_outputs = {
        (0, 0, 0): 0,
        (0, 0, 1): 1,
        (0, 1, 0): 1,
        (0, 1, 1): 0,
        (1, 0, 0): 1,
        (1, 0, 1): 0,
        (1, 1, 0): 0,
        (1, 1, 1): 1,
    }

    for (a, b, c), expected in expected_outputs.items():
        result = circuit.evaluate({"A": a, "B": b, "C": c})
        assert result == {"PARITY": expected}


def test_redundant_circuit_truth_table():
    circuit = load_circuit("redundant_circuit.json")

    expected_outputs = {
        (0, 0): 0,
        (0, 1): 0,
        (1, 0): 1,
        (1, 1): 1,
    }

    for (a, b), expected in expected_outputs.items():
        result = circuit.evaluate({"A": a, "B": b})
        assert result == {"OUT": expected}


def test_ripple_adder_2bit_matches_integer_addition():
    circuit = load_circuit("ripple_adder_2bit.json")

    for a in range(4):
        for b in range(4):
            for cin in [0, 1]:
                input_vector = {
                    "A0": a & 1,
                    "A1": (a >> 1) & 1,
                    "B0": b & 1,
                    "B1": (b >> 1) & 1,
                    "Cin": cin,
                }

                outputs = circuit.evaluate(input_vector)

                actual = (
                    outputs["S0"]
                    + 2 * outputs["S1"]
                    + 4 * outputs["Cout"]
                )

                expected = a + b + cin

                assert actual == expected


def test_4_bit_cla_matches_integer_addition():
    circuit = load_circuit("4_bit_cla.json")

    for a in range(16):
        for b in range(16):
            for cin in [0, 1]:
                input_vector = {
                    "A0": a & 1,
                    "A1": (a >> 1) & 1,
                    "A2": (a >> 2) & 1,
                    "A3": (a >> 3) & 1,
                    "B0": b & 1,
                    "B1": (b >> 1) & 1,
                    "B2": (b >> 2) & 1,
                    "B3": (b >> 3) & 1,
                    "Cin": cin,
                }

                outputs = circuit.evaluate(input_vector)

                actual = (
                    outputs["S0"]
                    + 2 * outputs["S1"]
                    + 4 * outputs["S2"]
                    + 8 * outputs["S3"]
                    + 16 * outputs["Cout"]
                )

                expected = a + b + cin

                assert actual == expected