from pysat.solvers import Glucose3


class SATEncoder:
    def __init__(self, circuit):
        self.circuit = circuit
        self.clauses = []
        self.var_counter = 1
        self.var_map = {}

    def new_var(self, name):
        if name not in self.var_map:
            self.var_map[name] = self.var_counter
            self.var_counter += 1

        return self.var_map[name]

    def good_var(self, wire):
        return self.new_var(f"good_{wire}")

    def faulty_var(self, wire, fault):
        """
        Primary inputs are shared between good and faulty circuits,
        except when the primary input itself is faulty.
        """

        if wire in self.circuit.inputs and wire != fault["wire"]:
            return self.good_var(wire)

        return self.new_var(f"faulty_{wire}")

    def add_clause(self, clause):
        self.clauses.append(clause)

    def force_value(self, var, value):
        if value == 1:
            self.add_clause([var])
        else:
            self.add_clause([-var])

    def encode_and(self, inputs, output):
        # output = input1 AND input2 AND ...
        # If output is true, all inputs must be true.
        for inp in inputs:
            self.add_clause([-output, inp])

        # If all inputs are true, output must be true.
        self.add_clause([-inp for inp in inputs] + [output])

    def encode_or(self, inputs, output):
        # output = input1 OR input2 OR ...
        # If any input is true, output must be true.
        for inp in inputs:
            self.add_clause([-inp, output])

        # If output is true, at least one input must be true.
        self.add_clause(inputs + [-output])

    def encode_not(self, inp, output):
        # output = NOT inp
        self.add_clause([inp, output])
        self.add_clause([-inp, -output])

    def encode_xor(self, a, b, output):
        # output = a XOR b
        self.add_clause([-a, -b, -output])
        self.add_clause([-a, b, output])
        self.add_clause([a, -b, output])
        self.add_clause([a, b, -output])

    def encode_nand(self, inputs, output):
        # output = NOT(input1 AND input2 AND ...)
        for inp in inputs:
            self.add_clause([output, inp])

        self.add_clause([-inp for inp in inputs] + [-output])

    def encode_nor(self, inputs, output):
        # output = NOT(input1 OR input2 OR ...)
        for inp in inputs:
            self.add_clause([-inp, -output])

        self.add_clause(inputs + [output])

    def encode_gate(self, gate_type, input_vars, output_var):
        if gate_type == "AND":
            self.encode_and(input_vars, output_var)

        elif gate_type == "OR":
            self.encode_or(input_vars, output_var)

        elif gate_type == "NOT":
            if len(input_vars) != 1:
                raise ValueError("NOT gate must have exactly one input")
            self.encode_not(input_vars[0], output_var)

        elif gate_type == "XOR":
            if len(input_vars) != 2:
                raise ValueError("XOR gate must have exactly two inputs")
            self.encode_xor(input_vars[0], input_vars[1], output_var)

        elif gate_type == "NAND":
            self.encode_nand(input_vars, output_var)

        elif gate_type == "NOR":
            self.encode_nor(input_vars, output_var)

        else:
            raise ValueError(f"Unsupported gate type: {gate_type}")

    def encode_good_circuit(self):
        for gate in self.circuit.gates:
            gate_type = gate["type"]
            gate_inputs = gate["inputs"]
            gate_output = gate["output"]

            input_vars = [self.good_var(wire) for wire in gate_inputs]
            output_var = self.good_var(gate_output)

            self.encode_gate(gate_type, input_vars, output_var)

    def encode_faulty_circuit(self, fault):
        for gate in self.circuit.gates:
            gate_type = gate["type"]
            gate_inputs = gate["inputs"]
            gate_output = gate["output"]

            input_vars = [self.faulty_var(wire, fault) for wire in gate_inputs]
            output_var = self.faulty_var(gate_output, fault)

            # If this gate output is the faulty wire, the normal logic is replaced
            # by the stuck-at value. Do not encode the normal gate behavior.
            if gate_output == fault["wire"]:
                continue

            self.encode_gate(gate_type, input_vars, output_var)

        # Force stuck-at fault in the faulty circuit.
        faulty_wire_var = self.faulty_var(fault["wire"], fault)
        self.force_value(faulty_wire_var, fault["stuck_at"])

    def encode_output_difference(self, fault):
        diff_vars = []

        for output_wire in self.circuit.outputs:
            good_output = self.good_var(output_wire)
            faulty_output = self.faulty_var(output_wire, fault)

            diff_var = self.new_var(f"diff_{output_wire}")
            self.encode_xor(good_output, faulty_output, diff_var)

            diff_vars.append(diff_var)

        # At least one output must be different.
        self.add_clause(diff_vars)

    def solve(self, fault):
        self.encode_good_circuit()
        self.encode_faulty_circuit(fault)
        self.encode_output_difference(fault)

        solver = Glucose3()

        for clause in self.clauses:
            solver.add_clause(clause)

        is_sat = solver.solve()

        if not is_sat:
            solver.delete()
            return {
                "detected": False,
                "test_vector": None,
                "model": None
            }

        model = solver.get_model()
        solver.delete()

        model_set = set(model)

        test_vector = {}

        for input_wire in self.circuit.inputs:
            var = self.good_var(input_wire)
            test_vector[input_wire] = 1 if var in model_set else 0

        return {
            "detected": True,
            "test_vector": test_vector,
            "model": model
        }


def sat_based_atpg(circuit, fault):
    encoder = SATEncoder(circuit)
    return encoder.solve(fault)