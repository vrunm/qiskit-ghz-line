"""Three ways to write a GHZ circuit, compiled for a line of qubits.

Run: python ghz.py   (prints every number in the post and saves the figures)
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from qiskit import QuantumCircuit, transpile
from qiskit.transpiler import CouplingMap
from qiskit_aer import AerSimulator
from qiskit_aer.noise import NoiseModel, depolarizing_error

SIZES = [4, 6, 8, 10, 12, 14, 16]
SEEDS = range(10)          # transpiler seeds
SHOTS = 20_000


def star(n):
    """H on qubit 0, then CNOT from qubit 0 to every other qubit."""
    qc = QuantumCircuit(n)
    qc.h(0)
    for t in range(1, n):
        qc.cx(0, t)
    qc.measure_all()
    return qc


def chain(n):
    """Each CNOT starts from the qubit entangled just before it."""
    qc = QuantumCircuit(n)
    qc.h(0)
    for t in range(1, n):
        qc.cx(t - 1, t)
    qc.measure_all()
    return qc


def middle_out(n):
    """Start in the middle of the line and grow in both directions."""
    qc = QuantumCircuit(n)
    mid = (n - 1) // 2
    qc.h(mid)
    for step in range(1, n):
        if mid + step < n:
            qc.cx(mid + step - 1, mid + step)
        if mid - step >= 0:
            qc.cx(mid - step + 1, mid - step)
    qc.measure_all()
    return qc


def compile_for_line(qc, seed):
    return transpile(qc, basis_gates=["rz", "sx", "x", "cz"],
                     coupling_map=CouplingMap.from_line(qc.num_qubits),
                     optimization_level=3, seed_transpiler=seed)


def two_qubit_count(qc):
    return qc.count_ops().get("cz", 0)


def two_qubit_depth(qc):
    return qc.depth(lambda inst: inst.operation.name == "cz")


def mark_idle(qc):
    """Add an `id` gate for each CZ layer a qubit waits after its first CZ.

    Layers are counted from CZ gates only, so CZs that can run together share
    a layer. Before its first CZ a qubit is not charged, because a scheduler
    can delay its single-qubit gates until they are needed.
    """
    total = two_qubit_depth(qc)
    level = {q: 0 for q in qc.qubits}
    out = qc.copy_empty_like()
    for inst in qc.data:
        name = inst.operation.name
        if name == "cz":
            new = max(level[q] for q in inst.qubits) + 1
            for q in inst.qubits:
                if level[q]:
                    for _ in range(new - level[q] - 1):
                        out.id(q)
                level[q] = new
        elif name == "barrier":
            for q in qc.qubits:
                if level[q]:
                    for _ in range(total - level[q]):
                        out.id(q)
        out.append(inst)
    return out


def success(qc, idle_error):
    """Share of shots that are all zeros or all ones, with illustrative noise."""
    noise = NoiseModel()
    noise.add_all_qubit_quantum_error(depolarizing_error(0.001, 1), ["sx", "x"])
    noise.add_all_qubit_quantum_error(depolarizing_error(0.01, 2), ["cz"])
    if idle_error:
        noise.add_all_qubit_quantum_error(depolarizing_error(idle_error, 1), ["id"])
        qc = mark_idle(qc)
    sim = AerSimulator(noise_model=noise, method="stabilizer")
    counts = sim.run(qc, shots=SHOTS, seed_simulator=7).result().get_counts()
    n = qc.num_qubits
    return (counts.get("0" * n, 0) + counts.get("1" * n, 0)) / SHOTS


if __name__ == "__main__":
    builders = {"star": star, "chain": chain, "middle-out": middle_out}
    style = {"star": ("#d9731a", "o"), "chain": ("#2a6fdb", "s"), "middle-out": ("#2e8b57", "^")}
    data = {name: {"count": [], "depth": [], "gates_only": [], "with_idle": []} for name in builders}

    print("qubits circuit    CZ(min-max) CZdepth(min-max) success_gates success_gates+idle")
    for n in SIZES:
        for name, build in builders.items():
            runs = [compile_for_line(build(n), s) for s in SEEDS]
            counts = [two_qubit_count(c) for c in runs]
            depths = [two_qubit_depth(c) for c in runs]
            best = min(runs, key=lambda c: (two_qubit_count(c), two_qubit_depth(c)))
            a, b = success(best, 0), success(best, 0.002)
            d = data[name]
            d["count"].append(two_qubit_count(best))
            d["depth"].append(two_qubit_depth(best))
            d["gates_only"].append(a)
            d["with_idle"].append(b)
            print(f"{n:>6} {name:<10} {min(counts)}-{max(counts):<8} {min(depths)}-{max(depths):<12} {a:.3f}         {b:.3f}")

    for key, ylabel, fname in [
        ("count", "CZ gates after compiling", "1-cz-count.png"),
        ("depth", "CZ depth (layers)", "2-cz-depth.png"),
        ("with_idle", "share of all-0 or all-1 shots", "3-success.png"),
    ]:
        fig, ax = plt.subplots(figsize=(9, 5))
        for name, (color, marker) in style.items():
            ax.plot(SIZES, data[name][key], color=color, marker=marker, label=name, lw=2)
        ax.set_xlabel("number of qubits")
        ax.set_ylabel(ylabel)
        ax.set_xticks(SIZES)
        ax.spines[["top", "right"]].set_visible(False)
        ax.grid(axis="y", alpha=0.3)
        ax.legend(frameon=False)
        fig.tight_layout()
        fig.savefig(fname, dpi=170)
        plt.close(fig)

    print("\n16 qubits, success share at different idle error rates")
    for idle_error in (0.002, 0.005, 0.01):
        row = []
        for name, build in builders.items():
            runs = [compile_for_line(build(16), s) for s in SEEDS]
            best = min(runs, key=lambda c: (two_qubit_count(c), two_qubit_depth(c)))
            row.append(f"{name} {success(best, idle_error):.3f}")
        print(idle_error, ", ".join(row))

    for name, build, fname in [("star", star, "4-star-compiled.png"), ("middle", middle_out, "5-middle-compiled.png")]:
        print(f"4-qubit {name} figure (seed 7): {two_qubit_count(compile_for_line(build(4), 7))} CZ")
        compile_for_line(build(4), 7).draw("mpl", idle_wires=False).savefig(fname, dpi=170, bbox_inches="tight")
        plt.close("all")
