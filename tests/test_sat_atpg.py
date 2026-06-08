from itertools import product
from pathlib import Path

import pytest

pytest.importorskip("pysat")

from circuit import Circuit
from sat_encoder import sat_based_atpg


PROJECT_ROOT = Path(__file__).resolve().parents[1]

CIRCUIT_FILES = [
    "and_or_not.json",
    "parity_checker.json",
    "redundant_circuit.json",
    "ripple_adder_2bit.json",
    "4_bit_cla.json",
]


def load_circuit(filename):
    return Circuit.from_json(PROJECT_ROOT / filename)


def outputs_differ(good_outputs, faulty_outputs):
    return any(
        good_outputs[output_name] != faulty_outputs[output_name]
        for output_name in good_outputs
    )


def brute_force_atpg(circuit, fault):
    for bits in product([0, 1], repeat=len(circuit.inputs)):
        test_vector = dict(zip(circuit.inputs, bits))

        good_outputs = circuit.evaluate(test_vector)
        faulty_outputs = circuit.evaluate(test_vector, fault=fault)

        if outputs_differ(good_outputs, faulty_outputs):
            return {
                "detected": True,
                "test_vector": test_vector,
                "good_outputs": good_outputs,
                "faulty_outputs": faulty_outputs,
            }

    return {
        "detected": False,
        "test_vector": None,
        "good_outputs": None,
        "faulty_outputs": None,
    }


@pytest.mark.parametrize("circuit_file", CIRCUIT_FILES)
def test_sat_detection_matches_brute_force_for_all_faults(circuit_file):
    circuit = load_circuit(circuit_file)

    for fault in circuit.generate_stuck_at_faults():
        brute_result = brute_force_atpg(circuit, fault)
        sat_result = sat_based_atpg(circuit, fault)

        assert sat_result["detected"] == brute_result["detected"], (
            f"Mismatch for {circuit.name}: "
            f"{fault['wire']} stuck-at-{fault['stuck_at']}"
        )


def test_detected_sat_vectors_are_valid_for_all_faults():
    for circuit_file in CIRCUIT_FILES:
        circuit = load_circuit(circuit_file)

        for fault in circuit.generate_stuck_at_faults():
            sat_result = sat_based_atpg(circuit, fault)

            if not sat_result["detected"]:
                continue

            test_vector = sat_result["test_vector"]
            good_outputs = circuit.evaluate(test_vector)
            faulty_outputs = circuit.evaluate(test_vector, fault=fault)

            assert outputs_differ(good_outputs, faulty_outputs), (
                f"Invalid SAT vector for {circuit.name}: "
                f"{fault['wire']} stuck-at-{fault['stuck_at']}"
            )


def test_detected_sat_vectors_contain_all_primary_inputs():
    for circuit_file in CIRCUIT_FILES:
        circuit = load_circuit(circuit_file)

        for fault in circuit.generate_stuck_at_faults():
            sat_result = sat_based_atpg(circuit, fault)

            if not sat_result["detected"]:
                continue

            test_vector = sat_result["test_vector"]

            assert set(test_vector.keys()) == set(circuit.inputs)

            for value in test_vector.values():
                assert value in [0, 1]


def test_redundant_internal_fault_is_undetectable():
    circuit = load_circuit("redundant_circuit.json")
    fault = {"wire": "AB", "stuck_at": 0}

    sat_result = sat_based_atpg(circuit, fault)
    brute_result = brute_force_atpg(circuit, fault)

    assert sat_result["detected"] is False
    assert brute_result["detected"] is False