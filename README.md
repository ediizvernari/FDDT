# SAT-Based ATPG for Stuck-At Fault Detection

## Overview

This project implements Automatic Test Pattern Generation (ATPG) for combinational digital circuits using Boolean satisfiability (SAT).

The objective is to detect stuck-at faults, where a wire is permanently fixed to logic `0` or logic `1`.

For each fault, the project checks whether there exists an input vector that makes the faulty circuit produce a different output from the fault-free circuit.

Two approaches are implemented:

* **Brute-force ATPG**: tries all possible input combinations.
* **SAT-based ATPG**: encodes the problem into CNF and solves it using Glucose3 from PySAT.

If the SAT formula is satisfiable, a detecting test vector exists.

If the SAT formula is unsatisfiable, the fault is undetectable or redundant.

---

## Project Structure

```text
FDDT/
├── circuit.py
├── sat_encoder.py
├── main.py
├── benchmark.py
├── visualize_circuits.py
├── requirements.txt
├── benchmark_results.csv
├── *.json
├── circuit_plots/
└── tests/
    ├── conftest.py
    ├── test_circuit.py
    └── test_sat_atpg.py
```

---

## Source Files

### `circuit.py`

Defines the `Circuit` class.

It loads circuits from JSON files, evaluates circuit outputs, injects stuck-at faults, and generates all stuck-at-0 and stuck-at-1 faults for every wire.

It supports gates such as `AND`, `OR`, `NOT`, `XOR`, `NAND`, and `NOR`.

This file is the base circuit simulator used by the rest of the project.

### `sat_encoder.py`

Implements the SAT-based ATPG method.

For one selected stuck-at fault, it builds a CNF formula containing:

* the fault-free circuit;
* the faulty circuit with the selected stuck-at fault;
* an output-difference condition.

The SAT solver checks whether an input vector exists that makes at least one output different between the two circuits.

Main function:

```python
sat_based_atpg(circuit, fault)
```

The solver checks one fault at a time.

### `main.py`

Runs demonstration examples.

It shows brute-force ATPG, SAT-based ATPG, generated test vectors, fault coverage, SAT/brute-force comparison, and an undetectable redundant fault example.

This file is useful for understanding the behavior of the implementation.

### `benchmark.py`

Runs benchmark experiments on all circuit JSON files.

For each circuit, it generates all stuck-at faults and checks them using both SAT-based ATPG and brute-force ATPG.

It reports:

* number of inputs, outputs, gates, and faults;
* number of SAT-detected faults;
* fault coverage;
* SAT runtime;
* brute-force runtime;
* mismatches between SAT and brute force.

It also saves the results to:

```text
benchmark_results.csv
```

A mismatch count of `0` means both approaches classified the faults in the same way.

### `visualize_circuits.py`

Generates circuit diagrams from the JSON files.

It uses `networkx` and `matplotlib`.

The generated images are saved in:

```text
circuit_plots/
```

This file is optional for running the ATPG algorithm, but useful for documentation.

---

## Circuit Files

The JSON files describe the benchmark circuits.

Included circuits:

* `ripple_adder_2bit.json`
* `redundant_circuit.json`
* `and_or_not.json`
* `parity_checker.json`
* `4_bit_cla.json`

Each JSON file contains the circuit name, inputs, outputs, and gate list.

---

## Test Files

### `tests/conftest.py`

Configures pytest imports by adding the project root to the Python path.

### `tests/test_circuit.py`

Tests circuit loading, logic evaluation, stuck-at fault injection, missing input validation, and fault generation.

### `tests/test_sat_atpg.py`

Tests the SAT-based ATPG implementation.

It verifies that SAT-based ATPG matches brute-force ATPG for all generated faults and that SAT-generated test vectors actually detect the faults.

It also checks a redundant undetectable fault case.

---

## Installation

Python 3.9 or newer is recommended.

Create a virtual environment:

```bash
python3 -m venv venv
```

Activate it on macOS or Linux:

```bash
source venv/bin/activate
```

Activate it on Windows:

```bash
venv\Scripts\activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Main dependencies:

```text
python-sat[pblib,aiger]
pytest
matplotlib
networkx
```

---

## Running the Project

Run the demonstration:

```bash
python3 main.py
```

Run the benchmark:

```bash
python3 benchmark.py
```

Run the automated tests:

```bash
python3 -m pytest
```

Generate circuit diagrams:

```bash
python3 visualize_circuits.py
```

---

## Result Interpretation

For each stuck-at fault, the SAT solver receives clauses for:

```text
fault-free circuit
faulty circuit
output difference
```

The solver does not directly understand circuits; it only solves the generated CNF formula.

In this project:

```text
SAT   = a detecting input vector exists
UNSAT = no detecting input vector exists
```

The brute-force method is used as a baseline.

The tests validate correctness, while the benchmark provides coverage and runtime results.
