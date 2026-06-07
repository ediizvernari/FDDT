import json
from pathlib import Path

import matplotlib.pyplot as plt
import networkx as nx


CIRCUIT_FILES = [
    "ripple_adder_2bit.json",
    "redundant_circuit.json",
    "and_or_not.json",
    "parity_checker.json",
    "4_bit_cla.json",
]


def load_circuit(path):
    with open(path, "r") as f:
        return json.load(f)


def build_graph(circuit):
    graph = nx.DiGraph()

    for input_name in circuit["inputs"]:
        graph.add_node(input_name, kind="input", label=input_name)

    for output_name in circuit["outputs"]:
        graph.add_node(output_name, kind="output", label=output_name)

    for gate_index, gate in enumerate(circuit["gates"]):
        gate_name = f"{gate['type']}_{gate_index}_{gate['output']}"
        graph.add_node(gate_name, kind="gate", label=gate["type"])

        for input_wire in gate["inputs"]:
            graph.add_edge(input_wire, gate_name)

        output_wire = gate["output"]

        if output_wire in circuit["outputs"]:
            graph.add_edge(gate_name, output_wire)
        else:
            graph.add_node(output_wire, kind="wire", label=output_wire)
            graph.add_edge(gate_name, output_wire)

    return graph


def compute_layered_positions(graph, circuit):
    layer = {}

    for input_name in circuit["inputs"]:
        layer[input_name] = 0

    changed = True

    while changed:
        changed = False

        for node in list(graph.nodes):
            predecessors = list(graph.predecessors(node))

            if predecessors and all(pred in layer for pred in predecessors):
                new_layer = max(layer[pred] for pred in predecessors) + 1

                if node not in layer or new_layer > layer[node]:
                    layer[node] = new_layer
                    changed = True

    for node in graph.nodes:
        if node not in layer:
            layer[node] = 0

    grouped = {}

    for node, node_layer in layer.items():
        grouped.setdefault(node_layer, []).append(node)

    positions = {}
    max_layer = max(grouped.keys()) if grouped else 0

    for node_layer, nodes in grouped.items():
        nodes = sorted(nodes)
        count = len(nodes)

        for index, node in enumerate(nodes):
            positions[node] = (node_layer, -index + count / 2)

    for index, output_name in enumerate(circuit["outputs"]):
        positions[output_name] = (max_layer + 1, -index + len(circuit["outputs"]) / 2)

    return positions


def draw_circuit(json_path, output_dir="circuit_plots"):
    circuit = load_circuit(json_path)
    graph = build_graph(circuit)
    positions = compute_layered_positions(graph, circuit)

    input_nodes = [n for n, d in graph.nodes(data=True) if d.get("kind") == "input"]
    output_nodes = [n for n, d in graph.nodes(data=True) if d.get("kind") == "output"]
    gate_nodes = [n for n, d in graph.nodes(data=True) if d.get("kind") == "gate"]
    wire_nodes = [n for n, d in graph.nodes(data=True) if d.get("kind") == "wire"]

    plt.figure(figsize=(15, 9))

    nx.draw_networkx_edges(
        graph,
        positions,
        arrows=True,
        arrowsize=15,
        width=1.4,
        connectionstyle="arc3,rad=0.04",
    )

    nx.draw_networkx_nodes(graph, positions, nodelist=input_nodes, node_shape="s", node_size=1300)
    nx.draw_networkx_nodes(graph, positions, nodelist=gate_nodes, node_shape="o", node_size=1300)
    nx.draw_networkx_nodes(graph, positions, nodelist=wire_nodes, node_shape="o", node_size=950)
    nx.draw_networkx_nodes(graph, positions, nodelist=output_nodes, node_shape="s", node_size=1300)

    labels = {node: data.get("label", node) for node, data in graph.nodes(data=True)}
    nx.draw_networkx_labels(graph, positions, labels=labels, font_size=8)

    plt.title(circuit["name"])
    plt.axis("off")
    plt.tight_layout()

    output_dir = Path(output_dir)
    output_dir.mkdir(exist_ok=True)

    output_path = output_dir / f"{Path(json_path).stem}.png"
    plt.savefig(output_path, dpi=220)
    plt.close()

    print(f"Saved {output_path}")


def main():
    for circuit_file in CIRCUIT_FILES:
        path = Path(circuit_file)

        if not path.exists():
            print(f"Skipping missing file: {circuit_file}")
            continue

        draw_circuit(path)


if __name__ == "__main__":
    main()
