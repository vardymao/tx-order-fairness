# Simulation results

All numbers in this section are outputs of the simulator in this repository under the recorded seed and parameters. They are not measurements of Ethereum, of any other deployed ledger, or of any DEX.

Seed `20261214`. NumPy 2.5.5. Matplotlib 3.11.2.

### Recorded parameters

- `n_batches`: 400
- `n_nonswap`: 10
- `n_replicas`: 5
- `n_byzantine`: 2
- `leader`: 0
- `gamma`: 2/3
- `sensitivity_gamma`: 3/5
- `delta_min`: 0.02
- `delta_max`: 0.25
- `react_time`: 0.03
- `observe_delay`: 0.02
- `back_gap`: 0.0001
- `reserve_x`: 1000.0
- `reserve_y`: 1000.0
- `fee`: 0.003
- `victim_size_min`: 25.0
- `victim_size_max`: 80.0
- `block_size`: 4
- `attack_grid`: 161
- `rushing_front_strictly_before_victim`: True

Submitted sandwiches: 400 of 400 batches. Batches with no profitable attack: 0.

### Random honest delays

Honest γ-precedence pairs: 27721. Submitted attacks: 400.

Non-trivial honest SCCs appear in 0 of 400 batches. Largest SCC size: 1. Exact directed bandwidth was computed on 400 batches (mean 0.0000, maximum 0). Components skipped because they exceed the brute-force cap: 0. Every honest precedence graph in this condition was a DAG, so directed bandwidth is 0.

| Rule | RO violation | Worst gap | (γ, 0) | Fixed block 4 | Cross-SCC | Honest send inversion |
| --- | ---: | ---: | --- | ---: | ---: | ---: |
| Leader receive | 0.0259 | 5 | no | 0.0102 | 0.0259 | 0.0706 |
| Median timestamp | 0.0035 | 3 | no | 0.0010 | 0.0035 | 0.0463 |
| Gamma-batch, reported | 0.0000 | -1 | yes | 0.0000 | 0.0000 | 0.0442 |
| Honest-oracle batch | 0.0000 | -1 | yes | 0.0000 | 0.0000 | 0.0442 |
| Adversarial reorder | 0.0233 | 6 | no | 0.0084 | 0.0233 | 0.0000 |

| Rule | Front before victim | Completed | Completion | Profit / batch (X) | Victim loss / batch (Y) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Leader receive | 0.2975 | 58/400 | 0.1450 | 2.3316 | 3.5595 |
| Median timestamp | 0.2050 | 47/400 | 0.1175 | 1.7455 | 2.2252 |
| Gamma-batch, reported | 0.2000 | 48/400 | 0.1200 | 1.7100 | 2.2332 |
| Honest-oracle batch | 0.2000 | 48/400 | 0.1200 | 1.7100 | 2.2332 |
| Adversarial reorder | 1.0000 | 400/400 | 1.0000 | 15.4716 | 15.2513 |

Smallest receive-order violation rate: Gamma-batch, reported, Honest-oracle batch at 0.0000. Largest receive-order violation rate: Leader receive at 0.0259.
Smallest sandwich completion rate: Median timestamp at 0.1175. Largest sandwich completion rate: Adversarial reorder at 1.0000.
Smallest mean sandwich profit per batch: Gamma-batch, reported, Honest-oracle batch at 1.7100. Largest mean sandwich profit per batch: Adversarial reorder at 15.4716.
Smallest worst positional gap: Gamma-batch, reported, Honest-oracle batch at -1. Largest worst positional gap: Adversarial reorder at 6.
Smallest honest submission-order inversion rate: Adversarial reorder at 0.0000. Largest honest submission-order inversion rate: Leader receive at 0.0706.
The honest-oracle batch rule recorded 0 native block-order violations against the honest precedence graph.
Gamma-batch on reported timestamps produced the same order as the honest oracle on all 400 batches.
Gamma-batch's own blocks recorded 0 violations of the honest block-order checker.
On batches whose directed bandwidth was computed exactly (400 batches), the mean excess of each rule's longest back-edge over that bandwidth is Leader receive 1.6575, Median timestamp 0.2725, Gamma-batch, reported 0.0000, Honest-oracle batch 0.0000, Adversarial reorder 1.5175.

### Rushing delay adversary

Honest γ-precedence pairs: 31200. Submitted attacks: 400.

Non-trivial honest SCCs appear in 0 of 400 batches. Largest SCC size: 1. Exact directed bandwidth was computed on 400 batches (mean 0.0000, maximum 0). Components skipped because they exceed the brute-force cap: 0. Every honest precedence graph in this condition was a DAG, so directed bandwidth is 0.

| Rule | RO violation | Worst gap | (γ, 0) | Fixed block 4 | Cross-SCC | Honest send inversion |
| --- | ---: | ---: | --- | ---: | ---: | ---: |
| Leader receive | 0.0000 | -1 | yes | 0.0000 | 0.0000 | 0.0369 |
| Median timestamp | 0.0000 | -1 | yes | 0.0000 | 0.0000 | 0.0369 |
| Gamma-batch, reported | 0.0000 | -1 | yes | 0.0000 | 0.0000 | 0.0369 |
| Honest-oracle batch | 0.0000 | -1 | yes | 0.0000 | 0.0000 | 0.0369 |
| Adversarial reorder | 0.0632 | 7 | no | 0.0412 | 0.0632 | 0.0000 |

| Rule | Front before victim | Completed | Completion | Profit / batch (X) | Victim loss / batch (Y) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Leader receive | 1.0000 | 400/400 | 1.0000 | 15.4716 | 15.2513 |
| Median timestamp | 1.0000 | 400/400 | 1.0000 | 15.4716 | 15.2513 |
| Gamma-batch, reported | 1.0000 | 400/400 | 1.0000 | 15.4716 | 15.2513 |
| Honest-oracle batch | 1.0000 | 400/400 | 1.0000 | 15.4716 | 15.2513 |
| Adversarial reorder | 1.0000 | 400/400 | 1.0000 | 15.4716 | 15.2513 |

Smallest receive-order violation rate: Leader receive, Median timestamp, Gamma-batch, reported, Honest-oracle batch at 0.0000. Largest receive-order violation rate: Adversarial reorder at 0.0632.
Smallest sandwich completion rate: Leader receive, Median timestamp, Gamma-batch, reported, Honest-oracle batch, Adversarial reorder at 1.0000. Largest sandwich completion rate: Leader receive, Median timestamp, Gamma-batch, reported, Honest-oracle batch, Adversarial reorder at 1.0000.
Smallest mean sandwich profit per batch: Leader receive, Median timestamp, Gamma-batch, reported, Honest-oracle batch, Adversarial reorder at 15.4716. Largest mean sandwich profit per batch: Leader receive, Median timestamp, Gamma-batch, reported, Honest-oracle batch, Adversarial reorder at 15.4716.
Smallest worst positional gap: Leader receive, Median timestamp, Gamma-batch, reported, Honest-oracle batch at -1. Largest worst positional gap: Adversarial reorder at 7.
Smallest honest submission-order inversion rate: Adversarial reorder at 0.0000. Largest honest submission-order inversion rate: Leader receive, Median timestamp, Gamma-batch, reported, Honest-oracle batch at 0.0369.
Every ordering rule completed every submitted sandwich in this condition.
The honest-oracle batch rule recorded 0 native block-order violations against the honest precedence graph.
Gamma-batch on reported timestamps produced the same order as the honest oracle on all 400 batches.
Gamma-batch's own blocks recorded 0 violations of the honest block-order checker.
On batches whose directed bandwidth was computed exactly (400 batches), the mean excess of each rule's longest back-edge over that bandwidth is Leader receive 0.0000, Median timestamp 0.0000, Gamma-batch, reported 0.0000, Honest-oracle batch 0.0000, Adversarial reorder 3.0650.

### Byzantine timestamp reports

Honest γ-precedence pairs: 31200. Submitted attacks: 400.

Non-trivial honest SCCs appear in 132 of 400 batches. Largest SCC size: 6. Exact directed bandwidth was computed on 400 batches (mean 0.3550, maximum 2). Components skipped because they exceed the brute-force cap: 0.

| Rule | RO violation | Worst gap | (γ, 0) | Fixed block 4 | Cross-SCC | Honest send inversion |
| --- | ---: | ---: | --- | ---: | ---: | ---: |
| Leader receive | 0.0705 | 7 | no | 0.0282 | 0.0623 | 0.0000 |
| Median timestamp | 0.0556 | 7 | no | 0.0201 | 0.0475 | 0.0416 |
| Gamma-batch, reported | 0.0423 | 6 | no | 0.0160 | 0.0355 | 0.0245 |
| Honest-oracle batch | 0.0077 | 5 | no | 0.0034 | 0.0000 | 0.0496 |
| Adversarial reorder | 0.0705 | 7 | no | 0.0282 | 0.0623 | 0.0000 |

| Rule | Front before victim | Completed | Completion | Profit / batch (X) | Victim loss / batch (Y) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Leader receive | 1.0000 | 400/400 | 1.0000 | 15.4716 | 15.2513 |
| Median timestamp | 0.8450 | 257/400 | 0.6425 | 9.7069 | 9.8346 |
| Gamma-batch, reported | 0.8425 | 290/400 | 0.7250 | 11.0261 | 11.1314 |
| Honest-oracle batch | 0.2325 | 49/400 | 0.1225 | 1.7226 | 2.6134 |
| Adversarial reorder | 1.0000 | 400/400 | 1.0000 | 15.4716 | 15.2513 |

Smallest receive-order violation rate: Honest-oracle batch at 0.0077. Largest receive-order violation rate: Leader receive, Adversarial reorder at 0.0705.
Smallest sandwich completion rate: Honest-oracle batch at 0.1225. Largest sandwich completion rate: Leader receive, Adversarial reorder at 1.0000.
Smallest mean sandwich profit per batch: Honest-oracle batch at 1.7226. Largest mean sandwich profit per batch: Leader receive, Adversarial reorder at 15.4716.
Smallest worst positional gap: Honest-oracle batch at 5. Largest worst positional gap: Leader receive, Median timestamp, Adversarial reorder at 7.
Smallest honest submission-order inversion rate: Leader receive, Adversarial reorder at 0.0000. Largest honest submission-order inversion rate: Honest-oracle batch at 0.0496.
The honest-oracle batch rule recorded 0 native block-order violations against the honest precedence graph.
Gamma-batch on reported timestamps matched the honest oracle on 14 of 400 batches.
Gamma-batch's own blocks recorded 1321 violations of the honest block-order checker.
The leader's receive order matched the adversarial preferred order on every batch.
On batches whose directed bandwidth was computed exactly (400 batches), the mean excess of each rule's longest back-edge over that bandwidth is Leader receive 2.4175, Median timestamp 2.0175, Gamma-batch, reported 1.8875, Honest-oracle batch 0.3700, Adversarial reorder 2.4175.

### Same orders, checked at γ = 3/5

The orders are the ones produced for the primary threshold. Only the checker changes.

| Condition | Rule | RO violation | Worst gap | (γ, 0) |
| --- | --- | ---: | ---: | --- |
| Random honest delays | Leader receive | 0.0669 | 7 | no |
| Random honest delays | Median timestamp | 0.0304 | 7 | no |
| Random honest delays | Gamma-batch, reported | 0.0274 | 7 | no |
| Random honest delays | Honest-oracle batch | 0.0274 | 7 | no |
| Random honest delays | Adversarial reorder | 0.0608 | 7 | no |
| Rushing delay adversary | Leader receive | 0.0000 | -1 | yes |
| Rushing delay adversary | Median timestamp | 0.0000 | -1 | yes |
| Rushing delay adversary | Gamma-batch, reported | 0.0000 | -1 | yes |
| Rushing delay adversary | Honest-oracle batch | 0.0000 | -1 | yes |
| Rushing delay adversary | Adversarial reorder | 0.0632 | 7 | no |
| Byzantine timestamp reports | Leader receive | 0.0705 | 7 | no |
| Byzantine timestamp reports | Median timestamp | 0.0556 | 7 | no |
| Byzantine timestamp reports | Gamma-batch, reported | 0.0423 | 6 | no |
| Byzantine timestamp reports | Honest-oracle batch | 0.0077 | 5 | no |
| Byzantine timestamp reports | Adversarial reorder | 0.0705 | 7 | no |

### Figures

![Receive-order, fixed-block, and SCC-block checkers](fairness_comparison.png)

![Sandwich completion and profit](sandwich_profit.png)
