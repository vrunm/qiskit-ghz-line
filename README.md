# qiskit-ghz-line

GHZ circuits on a line of qubits: how the way you write a circuit changes what Qiskit's compiler produces.

A GHZ state can be prepared by several circuits. This repo compiles three of them for a chip where each qubit only touches its neighbours, then simulates the results with noise.

- **star**: the textbook circuit, with every CNOT starting from qubit 0.
- **chain**: each CNOT starts from the qubit entangled just before it.
- **middle-out**: starts in the middle of the line and grows in both directions.

## Results at 16 qubits

| Circuit | CZ gates | CZ depth | Share of all-0 or all-1 shots |
|---|---|---|---|
| star | 28 | 28 | 0.642 |
| chain | 15 | 15 | 0.791 |
| middle-out | 15 | 8 | 0.843 |

![Share of all-0 or all-1 shots against qubit count](3-success.png)

## Run it

```
pip install -r requirements.txt
python ghz.py
```

The script prints every number (a saved copy is in `results.txt`) and writes the five figures.

## Method

- Qiskit 2.6.3, `optimization_level=3`, basis gates `rz`, `sx`, `x`, `cz`.
- Each circuit is compiled with 10 transpiler seeds. The result with the fewest CZ gates, then the lowest CZ depth, is simulated.
- 20,000 shots in Qiskit Aer. Depolarizing error is 0.1% for `sx` and `x`, 1% for `cz`, and 0.2% for each CZ layer a qubit waits after its first CZ.

## Limits

- Everything is simulated. The noise rates are illustrative and do not describe a particular machine.
- The share of all-0 or all-1 shots is not the GHZ state fidelity, because it cannot detect lost phase coherence.
- Only a line of qubits is tested. Chips with more connections will give different counts.

## Figures

| File | Shows |
|---|---|
| `1-cz-count.png` | CZ gates against qubit count |
| `2-cz-depth.png` | CZ depth against qubit count |
| `3-success.png` | Share of all-0 or all-1 shots against qubit count |
| `4-star-compiled.png` | Four-qubit star after compiling (seed 7) |
| `5-middle-compiled.png` | Four-qubit middle-out after compiling (seed 7) |
