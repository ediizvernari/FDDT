from itertools import product

from circuit import Circuit
from sat_encoder import sat_based_atpg


def input_vector_to_string(vector):
    return " ".join(f"{key}={value}" for key, value in vector.items())


def outputs_differ(good_outputs, faulty_outputs):
    for output_name in good_outputs:
        if good_outputs[output_name] != faulty_outputs[output_name]:
            return True

    return False


def brute_force_atpg(circuit, fault):
    """
    Brute-force ATPG baseline.

    This tries every possible input vector and returns the first one
    that makes the good circuit and the faulty circuit produce different outputs.
    """

    input_names = circuit.inputs

    for bits in product([0, 1], repeat=len(input_names)):
        test_vector = dict(zip(input_names, bits))

        good_outputs = circuit.evaluate(test_vector)
        faulty_outputs = circuit.evaluate(test_vector, fault=fault)

        if outputs_differ(good_outputs, faulty_outputs):
            return {
                "detected": True,
                "test_vector": test_vector,
                "good_outputs": good_outputs,
                "faulty_outputs": faulty_outputs
            }

    return {
        "detected": False,
        "test_vector": None,
        "good_outputs": None,
        "faulty_outputs": None
    }


def run_single_fault_brute_force_demo(circuit):
    fault = {
        "wire": "C1",
        "stuck_at": 0
    }

    result = brute_force_atpg(circuit, fault)

    print("=" * 60)
    print("Brute-Force ATPG Demo")
    print("=" * 60)
    print(f"Circuit: {circuit.name}")
    print(f"Fault: {fault['wire']} stuck-at-{fault['stuck_at']}")

    if result["detected"]:
        print("Status: DETECTED")

        print("\nTest vector:")
        print(input_vector_to_string(result["test_vector"]))

        print("\nGood outputs:")
        print(result["good_outputs"])

        print("\nFaulty outputs:")
        print(result["faulty_outputs"])
    else:
        print("Status: UNDETECTABLE")


def run_single_fault_sat_demo(circuit):
    fault = {
        "wire": "C1",
        "stuck_at": 0
    }

    result = sat_based_atpg(circuit, fault)

    print("\n")
    print("=" * 60)
    print("SAT-Based ATPG Demo")
    print("=" * 60)
    print(f"Circuit: {circuit.name}")
    print(f"Fault: {fault['wire']} stuck-at-{fault['stuck_at']}")

    if result["detected"]:
        test_vector = result["test_vector"]

        good_outputs = circuit.evaluate(test_vector)
        faulty_outputs = circuit.evaluate(test_vector, fault=fault)

        print("SAT result: SAT")
        print("Status: DETECTED")

        print("\nGenerated test vector:")
        print(input_vector_to_string(test_vector))

        print("\nGood outputs:")
        print(good_outputs)

        print("\nFaulty outputs:")
        print(faulty_outputs)

        print("\nValidation:")
        if outputs_differ(good_outputs, faulty_outputs):
            print("The SAT-generated vector detects the fault.")
        else:
            print("ERROR: The SAT-generated vector does not detect the fault.")
    else:
        print("SAT result: UNSAT")
        print("Status: UNDETECTABLE")


def run_fault_coverage_report_with_sat(circuit):
    faults = circuit.generate_stuck_at_faults()

    detected_faults = []
    undetected_faults = []

    print("\n")
    print("=" * 60)
    print(f"SAT-Based Fault Coverage Report: {circuit.name}")
    print("=" * 60)

    for fault in faults:
        result = sat_based_atpg(circuit, fault)

        if result["detected"]:
            test_vector = result["test_vector"]
            good_outputs = circuit.evaluate(test_vector)
            faulty_outputs = circuit.evaluate(test_vector, fault=fault)

            if not outputs_differ(good_outputs, faulty_outputs):
                raise RuntimeError(
                    f"SAT result failed validation for "
                    f"{fault['wire']} stuck-at-{fault['stuck_at']}"
                )

            detected_faults.append((fault, result))
            status = "DETECTED"
        else:
            undetected_faults.append(fault)
            status = "UNDETECTABLE"

        fault_name = f"{fault['wire']} stuck-at-{fault['stuck_at']}"
        print(f"{fault_name:<25} {status}")

    total = len(faults)
    detected = len(detected_faults)
    coverage = detected / total * 100

    print("\nSummary:")
    print(f"Total faults:      {total}")
    print(f"Detected faults:   {detected}")
    print(f"Undetected faults: {len(undetected_faults)}")
    print(f"Fault coverage:    {coverage:.2f}%")

    if detected_faults:
        print("\nExample SAT-generated test vectors:")
        for fault, result in detected_faults[:5]:
            fault_name = f"{fault['wire']} stuck-at-{fault['stuck_at']}"
            vector = input_vector_to_string(result["test_vector"])
            print(f"{fault_name:<25} {vector}")

    if undetected_faults:
        print("\nUndetectable faults:")
        for fault in undetected_faults:
            fault_name = f"{fault['wire']} stuck-at-{fault['stuck_at']}"
            print(fault_name)


def compare_brute_force_and_sat(circuit):
    faults = circuit.generate_stuck_at_faults()

    print("\n")
    print("=" * 60)
    print(f"Brute Force vs SAT-Based ATPG Comparison: {circuit.name}")
    print("=" * 60)

    mismatches = 0

    for fault in faults:
        brute_result = brute_force_atpg(circuit, fault)
        sat_result = sat_based_atpg(circuit, fault)

        brute_detected = brute_result["detected"]
        sat_detected = sat_result["detected"]

        if brute_detected == sat_detected:
            status = "OK"
        else:
            status = "MISMATCH"
            mismatches += 1

        fault_name = f"{fault['wire']} stuck-at-{fault['stuck_at']}"
        print(
            f"{fault_name:<25} "
            f"Brute={str(brute_detected):<5} "
            f"SAT={str(sat_detected):<5} "
            f"{status}"
        )

    print("\nComparison summary:")
    print(f"Total faults checked: {len(faults)}")
    print(f"Mismatches:           {mismatches}")


def run_redundant_circuit_unsat_demo():
    circuit = Circuit.from_json("redundant_circuit.json")

    fault = {
        "wire": "AB",
        "stuck_at": 0
    }

    result = sat_based_atpg(circuit, fault)

    print("\n")
    print("=" * 60)
    print("UNSAT / Undetectable Fault Demo")
    print("=" * 60)
    print(f"Circuit: {circuit.name}")
    print("Logic: OUT = A OR (A AND B)")
    print("Simplified logic: OUT = A")
    print(f"Fault: {fault['wire']} stuck-at-{fault['stuck_at']}")

    if result["detected"]:
        test_vector = result["test_vector"]
        good_outputs = circuit.evaluate(test_vector)
        faulty_outputs = circuit.evaluate(test_vector, fault=fault)

        print("SAT result: SAT")
        print("Status: DETECTED")

        print("\nGenerated test vector:")
        print(input_vector_to_string(test_vector))

        print("\nGood outputs:")
        print(good_outputs)

        print("\nFaulty outputs:")
        print(faulty_outputs)
    else:
        print("SAT result: UNSAT")
        print("Status: UNDETECTABLE")
        print(
            "\nReason: the AB wire is redundant for this fault. "
            "Forcing AB to 0 does not change OUT for any input vector."
        )


def main():
    adder = Circuit.from_json("ripple_adder_2bit.json")

    run_single_fault_brute_force_demo(adder)
    run_single_fault_sat_demo(adder)
    run_fault_coverage_report_with_sat(adder)
    compare_brute_force_and_sat(adder)

    redundant_circuit = Circuit.from_json("redundant_circuit.json")

    run_redundant_circuit_unsat_demo()
    run_fault_coverage_report_with_sat(redundant_circuit)
    compare_brute_force_and_sat(redundant_circuit)


if __name__ == "__main__":
    main()