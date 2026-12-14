# Transaction-order fairness and sandwich profit

**Junwen Mao** (GitHub: vardymao)

A simulation note for a PhD application. The question sits next to the
research program of Yu Shen at the Department of Computing, The Hong Kong
Polytechnic University: transaction order fairness, permissionless consensus,
and front-running mitigation. This repository does not implement his
protocols, and it is not a joint paper.

The technical note is `REPORT.md` (and `REPORT.pdf`). Every number in the
report is an output of this code.

## Question

In one simulated batch, with network delay and an ordering party who may
ignore timestamps, how do five ordering rules differ on three checkers —

- γ-receive-order fairness,
- γ-block-order fairness,
- the positional gap in a (γ, B) bounded-unfairness predicate —

and on the profit of a reactive sandwich against a constant-product automated
market maker?

## What the rules are

| Rule | What it orders by |
| --- | --- |
| Leader receive | One replica's receive time (first seen) |
| Median timestamp | The median receive time across replicas |
| Gamma-batch, reported | Strongly connected components of the γ-precedence graph on reported timestamps; each component is one block |
| Honest-oracle batch | The same batch rule, but only honest receive times. Not a protocol. |
| Adversarial reorder | The ordering party's preferred permutation: submission order, with the sandwich wrapped around the victim |

The delay model has three conditions: independent uniform delays, a rushing
adversary who pins delays to the ends of the same interval, and Byzantine
replicas who replace their timestamps. Definitions, the gap between those
definitions and the papers, and the algorithms are in `REPORT.md`.

Nothing here is a reproduction of Aequitas, of Taxis, or of the universally
composable constructions of Ciampi, Kiayias, and Shen. The checkers are
simplified predicates on one simulated serialization.

## How to run

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pip install -e .
python -m unittest discover -s tests -v
python -m orderfair.run
```

The default command uses seed `20261214` and 400 batches. It writes:

- `results/metrics.json` and `results/metrics.csv`
- `results/SUMMARY.md`
- `results/fairness_comparison.png` and `results/sandwich_profit.png`
- the results section of `REPORT.md`, and `REPORT.pdf`

`--seed` and `--batches` override the default. A second run with the same
seed and the pinned NumPy version reproduces the tables.

## What the metrics mean

All of them are computed inside one batch and then pooled. Reserves reset
every batch. Token X and token Y are units of the simulated pool.

- **Receive-order violation rate.** Among pairs that a γ fraction of honest
  replicas received in one order, the fraction that the output places
  backward. γ = 2/3 in the primary tables. A second pass at γ = 3/5 reuses
  the same orders.
- **Worst gap.** The largest `position(earlier) − position(later)` over those
  pairs. The order meets the simulator's (γ, B) predicate when this gap is
  at most B. B = 0 is the receive-order checker.
- **Fixed-block rate.** The same pairs, after the total order is cut into
  consecutive blocks of size 4. A violation puts the preferred-earlier
  transaction in a strictly later block. Block size 1 matches the
  receive-order checker. This cut is not the block partition used by Aequitas.
- **Cross-SCC rate.** Among honest precedence pairs whose transactions lie in
  different strongly connected components, the fraction the total order places
  backward. Pairs inside one component are not counted. When every component
  is a singleton this rate equals the receive-order violation rate. The
  honest-oracle rule's own blocks are that partition, so its native
  block-order violation count is a regression check and is zero when the
  implementation matches the definition.
- **Honest send inversion.** Among honest transactions, the fraction of pairs
  whose later submission is ordered first. This is not a receive-order
  violation: a later submission can honestly arrive first.
- **Sandwich completion.** The front-run executes before the victim and the
  back-run after it. The attack size is a grid search under a capital cap
  (see the report); it is not a closed-form optimum.
- **Profit per batch.** Token X gained on completed sandwiches, averaged over
  batches, so a batch with no completed sandwich contributes zero.
- **Victim loss.** Token Y the victim fails to receive, relative to the same
  honest order with the attack transactions removed.

## Measured snapshot of the default run

<!-- GENERATED_SNAPSHOT_START -->

All numbers in this section are outputs of the simulator in this repository under the recorded seed and parameters. They are not measurements of Ethereum, of any other deployed ledger, or of any DEX.

Default run, seed `20261214`, γ = `2/3`, 400 batches, 400 submitted sandwiches.

| Condition | Rule | Receive-order violation | Sandwich completion | Mean profit / batch (token X) |
| --- | --- | ---: | ---: | ---: |
| Random honest delays | Leader receive | 0.0259 | 0.1450 | 2.3316 |
| Random honest delays | Median timestamp | 0.0035 | 0.1175 | 1.7455 |
| Random honest delays | Gamma-batch, reported | 0.0000 | 0.1200 | 1.7100 |
| Random honest delays | Honest-oracle batch | 0.0000 | 0.1200 | 1.7100 |
| Random honest delays | Adversarial reorder | 0.0233 | 1.0000 | 15.4716 |
| Rushing delay adversary | Leader receive | 0.0000 | 1.0000 | 15.4716 |
| Rushing delay adversary | Median timestamp | 0.0000 | 1.0000 | 15.4716 |
| Rushing delay adversary | Gamma-batch, reported | 0.0000 | 1.0000 | 15.4716 |
| Rushing delay adversary | Honest-oracle batch | 0.0000 | 1.0000 | 15.4716 |
| Rushing delay adversary | Adversarial reorder | 0.0632 | 1.0000 | 15.4716 |
| Byzantine timestamp reports | Leader receive | 0.0705 | 1.0000 | 15.4716 |
| Byzantine timestamp reports | Median timestamp | 0.0556 | 0.6425 | 9.7069 |
| Byzantine timestamp reports | Gamma-batch, reported | 0.0423 | 0.7250 | 11.0261 |
| Byzantine timestamp reports | Honest-oracle batch | 0.0077 | 0.1225 | 1.7226 |
| Byzantine timestamp reports | Adversarial reorder | 0.0705 | 1.0000 | 15.4716 |

The full definitions, algorithms, and the rest of the tables are in `REPORT.md`. Regenerate everything with `python -m orderfair.run`.

<!-- GENERATED_SNAPSHOT_END -->

## Connection to blockchain security

Ordering is a security property. Consistency and liveness do not constrain
which permutation a block producer emits, and a public mempool plus a
deterministic automated market maker turns that freedom into profit. A short
note is in `NOTE.md`. The report's limitations section says what this model
leaves out, including input causality: a front-run that really does arrive
first can be receive-order-fair and still be a successful sandwich.

## License

MIT. Copyright 2026 Junwen Mao.
