from itertools import product
from pathlib import Path
from time import perf_counter

from circuit import Circuit
from sat_encoder import sat_based_atpg


CIRCUIT_FILES = [
    "ripple_adder_2bit.json",
    "redundant_circuit.json",
    "and_or_not.json",
    "parity_checker.json",
    "4_bit_cla.json",
]


def outputs_differ(good_outputs, faulty_outputs):
    for output_name in good_outputs:
        if good_outputs[output_name] != faulty_outputs[output_name]:
            return True

    return False


def brute_force_atpg(circuit, fault):
    input_names = circuit.inputs

    for bits in product([0, 1], repeat=len(input_names)):
        test_vector = dict(zip(input_names, bits))

        good_outputs = circuit.evaluate(test_vector)
        faulty_outputs = circuit.evaluate(test_vector, fault=fault)

        if outputs_differ(good_outputs, faulty_outputs):
            return True

    return False


def benchmark_circuit(circuit_file):
    circuit = Circuit.from_json(circuit_file)
    faults = circuit.generate_stuck_at_faults()

    sat_detected = 0
    brute_detected = 0
    mismatches = 0

    sat_start = perf_counter()

    sat_results = {}

    for fault in faults:
        key = (fault["wire"], fault["stuck_at"])

        # SAT-based ATPG rebuilds the SAT encoding for every fault.
        sat_result = sat_based_atpg(circuit, fault)
        sat_results[key] = sat_result["detected"]

        if sat_result["detected"]:
            sat_detected += 1

    sat_time = perf_counter() - sat_start

    brute_start = perf_counter()

    for fault in faults:
        key = (fault["wire"], fault["stuck_at"])

        # Fairness adjustment:
        # reload/rebuild the circuit object for every fault,
        # similar to how SAT rebuilds the CNF encoding for every fault.
        rebuilt_circuit = Circuit.from_json(circuit_file)

        brute_result = brute_force_atpg(rebuilt_circuit, fault)

        if brute_result:
            brute_detected += 1

        if brute_result != sat_results[key]:
            mismatches += 1

    brute_time = perf_counter() - brute_start

    coverage = sat_detected / len(faults) * 100 if faults else 0

    return {
        "circuit": circuit.name,
        "inputs": len(circuit.inputs),
        "outputs": len(circuit.outputs),
        "gates": len(circuit.gates),
        "faults": len(faults),
        "sat_detected": sat_detected,
        "brute_detected": brute_detected,
        "coverage": coverage,
        "sat_time": sat_time,
        "brute_time": brute_time,
        "mismatches": mismatches,
    }

def print_table(rows):
    headers = [
        "Circuit",
        "Inputs",
        "Outputs",
        "Gates",
        "Faults",
        "SAT detected",
        "Coverage",
        "SAT time (s)",
        "Brute time (s)",
        "Mismatches",
    ]

    table_rows = []

    for row in rows:
        table_rows.append([
            row["circuit"],
            str(row["inputs"]),
            str(row["outputs"]),
            str(row["gates"]),
            str(row["faults"]),
            str(row["sat_detected"]),
            f"{row['coverage']:.2f}%",
            f"{row['sat_time']:.6f}",
            f"{row['brute_time']:.6f}",
            str(row["mismatches"]),
        ])

    widths = [
        max(len(headers[i]), *(len(row[i]) for row in table_rows))
        for i in range(len(headers))
    ]

    header_line = " | ".join(headers[i].ljust(widths[i]) for i in range(len(headers)))
    separator = "-+-".join("-" * widths[i] for i in range(len(headers)))

    print(header_line)
    print(separator)

    for row in table_rows:
        print(" | ".join(row[i].ljust(widths[i]) for i in range(len(headers))))


def write_csv(rows, output_path="benchmark_results.csv"):
    with open(output_path, "w") as f:
        f.write(
            "circuit,inputs,outputs,gates,faults,sat_detected,"
            "brute_detected,coverage,sat_time,brute_time,mismatches\n"
        )

        for row in rows:
            f.write(
                f"{row['circuit']},{row['inputs']},{row['outputs']},"
                f"{row['gates']},{row['faults']},{row['sat_detected']},"
                f"{row['brute_detected']},{row['coverage']:.2f},"
                f"{row['sat_time']:.8f},{row['brute_time']:.8f},"
                f"{row['mismatches']}\n"
            )

    print(f"\nSaved benchmark results to {output_path}")


def main():
    rows = []

    for circuit_file in CIRCUIT_FILES:
        path = Path(circuit_file)

        if not path.exists():
            print(f"Skipping missing file: {circuit_file}")
            continue

        rows.append(benchmark_circuit(circuit_file))

    print("\nATPG Benchmark Results\n")
    print_table(rows)
    write_csv(rows)


if __name__ == "__main__":
    main()
