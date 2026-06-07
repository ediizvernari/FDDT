import json


class Circuit:
    def __init__(self, name, inputs, outputs, gates):
        self.name = name
        self.inputs = inputs
        self.outputs = outputs
        self.gates = gates

    @staticmethod
    def from_json(path):
        with open(path, "r") as f:
            data = json.load(f)

        return Circuit(
            name=data["name"],
            inputs=data["inputs"],
            outputs=data["outputs"],
            gates=data["gates"]
        )

    def evaluate(self, input_values, fault=None):
        all_values = self.evaluate_all_wires(input_values, fault)
        return {output: all_values[output] for output in self.outputs}

    def evaluate_all_wires(self, input_values, fault=None):
        values = {}

        for input_name in self.inputs:
            if input_name not in input_values:
                raise ValueError(f"Missing input value for {input_name}")

            value = int(input_values[input_name])

            # Inject fault if the faulty wire is a primary input
            if fault is not None and input_name == fault["wire"]:
                value = int(fault["stuck_at"])

            values[input_name] = value

        for gate in self.gates:
            gate_type = gate["type"]
            gate_inputs = gate["inputs"]
            output = gate["output"]

            input_bits = [values[input_wire] for input_wire in gate_inputs]

            if gate_type == "AND":
                result = int(all(input_bits))

            elif gate_type == "OR":
                result = int(any(input_bits))

            elif gate_type == "NOT":
                if len(input_bits) != 1:
                    raise ValueError("NOT gate must have exactly one input")
                result = int(not input_bits[0])

            elif gate_type == "XOR":
                if len(input_bits) != 2:
                    raise ValueError("XOR gate must have exactly two inputs")
                result = input_bits[0] ^ input_bits[1]

            elif gate_type == "NAND":
                result = int(not all(input_bits))

            elif gate_type == "NOR":
                result = int(not any(input_bits))

            else:
                raise ValueError(f"Unsupported gate type: {gate_type}")

            # Inject fault if the faulty wire is a gate output/internal wire
            if fault is not None and output == fault["wire"]:
                result = int(fault["stuck_at"])

            values[output] = result

        return values

    def get_all_wires(self):
        wires = set(self.inputs)

        for gate in self.gates:
            wires.add(gate["output"])
            for input_wire in gate["inputs"]:
                wires.add(input_wire)

        return sorted(wires)

    def generate_stuck_at_faults(self):
        faults = []

        for wire in self.get_all_wires():
            faults.append({"wire": wire, "stuck_at": 0})
            faults.append({"wire": wire, "stuck_at": 1})

        return faults