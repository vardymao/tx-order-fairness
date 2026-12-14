# Transaction order fairness under adversarial delay, and sandwich profit on a constant-product AMM

**Junwen Mao**

Simulation note, December 2026. Portfolio project prepared while applying to
doctoral study with Yu Shen, Department of Computing, The Hong Kong
Polytechnic University.

The numbers in Section 9 are written by `python -m orderfair.run`. They are
outputs of this simulator. They are not measurements of a deployed ledger.

## Abstract

Consistency and liveness do not determine the permutation of transactions
inside a block. This note simulates one batch at a time and compares five
ordering rules under three delay conditions. The rules are leader receive-order,
median timestamp, a gamma-batch rule whose blocks are the strongly connected
components of a reported precedence graph, an oracle that builds the same
batch rule from honest timestamps only, and an adversarial ordering party
that ignores timestamps. The conditions are uniform random delay, a rushing
adversary who pins delay inside a known interval, and Byzantine replicas who
lie about receive times.

Three checkers are applied to the honest receive times. They are simplified
forms of receive-order fairness and block-order fairness, following Kelkar,
Zhang, Goldfeder, and Juels (CRYPTO 2020), and of the positional gap in
(φ, B)-fair-order, following Kiayias, Leonardos, and Shen (ePrint 2023/1253).
For small strongly connected components the note also computes directed
bandwidth exactly, which that paper identifies as the tight gap, and compares
it with the gap of each rule. Separately, each order is executed on a
constant-product pool and the profit of a reactive sandwich is recorded.

The gamma-batch rule is not Aequitas. The gap checker is not Taxis. The
oracle is not a protocol. The sandwich size is a grid search under a capital
cap, not a closed form from the decentralized-exchange literature.

## 1. Question

Fix a batch of transactions, honest receive times, and possibly a set of
lying reports. An ordering rule outputs a total order and, for two of the
rules, a block index. The questions are:

1. How often does the order place `m'` before `m` when a γ fraction of honest
   replicas received `m` first?
2. Does that violation survive when fairness is required only across blocks,
   and how far apart, in positions, is the worst violating pair?
3. How much token-X profit does a reactive sandwich earn when the order is
   executed on a constant-product pool?

The batch is closed before it is ordered. There is no claim about liveness,
agreement, or a multi-round protocol.

## 2. Related work, and what is not claimed

Kelkar, Zhang, Goldfeder, and Juels, *Order-Fairness for Byzantine Consensus*,
CRYPTO 2020, define receive-order fairness and prove it impossible once
receive orders can cycle (the Condorcet paradox). They define block-order
fairness, which gives every transaction in a strongly connected component of
the precedence graph the same delivery index, and they give the Aequitas
protocols from FIFO broadcast and set Byzantine agreement. This note copies
neither the broadcast layer nor those protocols. Section 4 states the
predicate that is actually checked, and where it is weaker than Definition
4.1 and Definition 4.7 of that paper.

Kiayias, Leonardos, and Shen, *Ordering Transactions with Bounded Unfairness:
Definitions, Complexity and Constructions*, ePrint 2023/1253, study protocols
in which a φ-preference may be violated only by a bounded number of positions.
They show that the tight bound is the directed bandwidth of the strongly
connected component containing the pair, that computing it is NP-hard, and
that their protocol Taxis realizes directed-bandwidth order fairness. This
note measures the positional gap of concrete orders and, for components of
size at most 8, computes directed bandwidth by enumerating permutations. It
does not implement Taxis, and a gap that happens to meet the bandwidth on
these batches is not a proof of their definition.

Ciampi, Kiayias, and Shen, *Universal Composable Transaction Serialization
with Order Fairness*, ePrint 2024/1296, and *Universally Composable
Transaction Order Fairness: Refined Definitions and Adaptive Security*,
ePrint 2025/1527, give universally composable definitions that separate
receiver-order fairness from input causality, and constructions from trusted
enclaves and from a YOSO-style delay on decryption. This note does not
implement those protocols. The rushing-delay condition is only a measurement
of the distinction they emphasize: a front-run that honest replicas really
receive first is receive-order-fair and can still be a profitable sandwich.

Daian et al., *Flash Boys 2.0*, IEEE S&P 2020, document miner-extractable
value from adversarial ordering. Zhou, Qin, Ferreira Torres, Le, and Gervais,
*High-Frequency Trading on Decentralized On-Chain Exchanges*, IEEE S&P 2021,
formalize sandwich attacks on constant-product automated market makers. The
pool in Section 7 uses the same reserve update as Uniswap v2. The attack size
is not their optimum.

## 3. Model

There are `n = 5` replicas. The primary fairness threshold is γ = 2/3, which
is strictly above one half, as in the hypothesis of block-order fairness.
The leader is replica 0.

Each batch contains 10 honest transactions that do not touch the pool and one
honest swap of token X for token Y. Submission offsets are drawn independently
from the uniform distribution on `(0, 1)` and then shifted by `10 × batch_id`,
so batches do not overlap in time. If a contiguous sandwich of the victim is
profitable under the capital cap in Section 7, the adversary also submits a
front-run and a back-run. The front-run is sent at

```text
victim_send + δ_min + t_react
```

with `δ_min = 0.02` and `t_react = 0.03`. The back-run is sent `10⁻⁴` later.
Both attack transactions are caused by the victim: their send times are
strictly later. The simulator does not give the adversary a send time before
the victim.

Honest delivery delay lies in `[δ_min, δ_max] = [0.02, 0.25]`. A transaction
is included in the batch even if its receive time falls outside the nominal
send window. The ordering rule sees the whole batch. This is a closed-batch
assumption, not a streaming finalizer.

The pool starts every batch at reserves `(1000, 1000)` with fee `0.003`.
Resetting the reserves makes batches independent. It also removes any
cross-batch price path.

The submission skeleton and the honest uniform delays are drawn once from
NumPy's `SeedSequence`, split into two streams. The three delay conditions
below reuse that skeleton. Comparisons across conditions are paired.

### 3.1 Random honest delays

Every replica is honest. Replica `r` receives a transaction sent at time `s`
at `s + U_r`, where the `U_r` are independent and uniform on `[δ_min, δ_max]`.

### 3.2 Rushing delay

No replica is Byzantine. The adversary chooses every delay inside the same
interval, and every replica is given the same choice: the victim is delayed
by `δ_max`, the front-run by `δ_min`, the back-run by `δ_max`, and every
other transaction by `δ_min`. These stamps are the true receive times. The
checkers see them.

Under these parameters the front-run is strictly earlier than the victim at
every replica, and the back-run is strictly later:

```text
earliest front receive = victim_send + δ_min + t_react + δ_min
latest victim receive  = victim_send + δ_max
```

The difference is `δ_max − t_react − 2 δ_min = 0.18 > 0`. The back-run, sent
after the front-run and delayed by `δ_max`, trails the victim by
`δ_min + t_react + 10⁻⁴ > 0`. Both identities are properties of the
parameters. Section 9 records whether the simulated timestamps satisfy them
and whether every ordering rule then completes the sandwich.

### 3.3 Byzantine reports

Replicas 0 and 1, including the leader, may report any timestamp. Replicas
2, 3, and 4 keep the uniform delays from Section 3.1. The two Byzantine
replicas report one common fake timeline, strictly increasing in the
adversarial preferred order of Section 5.5. When a sandwich exists, the
front-run is stamped strictly below every honest sample of the front-run and
the victim strictly above every honest sample of the victim. For five
timestamps of which two are below all of the other three, the median equals
the minimum of the honest three. Two timestamps above the honest three move
the median to the maximum. The lie is therefore strong enough to move a naive
median, and it is not strong enough to place the median outside the honest
range.

The fairness checkers never read Byzantine coordinates. A rule that wants to
be evaluated as a real protocol is given the reports, lies included. The
honest-oracle batch rule is given only the honest coordinates. It is labeled
as an oracle because a protocol that does not know who is honest cannot run it.

## 4. Definitions checked

Throughout, `H` is the set of honest replicas in the condition, and

```text
τ = ceil(γ |H|).
```

For γ = 2/3 and `|H| = 5`, τ = 4. For γ = 2/3 and `|H| = 3`, τ = 2. A pair
with equal receive times contributes to neither side. Because γ > 1/2, τ >
`|H| / 2`, so at most one direction of a pair can qualify.

Write `m ≺_γ m'` when at least τ replicas in `H` have a strictly smaller
receive time for `m` than for `m'`. The relation is computed only from honest
receive times, including in the Byzantine condition.

### 4.1 Receive-order fairness

Kelkar et al., Definition 4.1, require that if a γ fraction of the nodes that
received both transactions received `m` before `m'`, then no honest node
delivers `m'` unless it has already delivered `m`. The definition is stated
for a view of a protocol execution, with a warmup time and a negligible
failure probability.

**Checker.** On the single total order of one batch, the pair is a violation
when `m ≺_γ m'` and `pos(m) > pos(m')`. The violation rate is the number of
such pairs divided by the number of pairs that satisfy the premise. There is
one order, not one order per honest node. There is no warmup and no
cryptographic failure probability.

### 4.2 Block-order fairness

Kelkar et al., Definition 4.7, assume γ > 1/2. If at least a γ fraction of
the relevant nodes received `m` before `m'`, an honest node must not deliver
`m` at a later block index than `m'`. Their protocols assign one index to
each strongly connected component of the precedence graph, which is how a
cycle avoids a contradiction: inside the component the order can be unfair,
and the block index is not.

**Checker, native blocks.** Given a block index `β` produced by a rule, the
pair is a violation when `m ≺_γ m'` and `β(m) > β(m')`. The honest-oracle
rule builds its blocks from `H`. Every honest precedence edge then lies inside
a component or points forward in the condensation, so the native block-order
violation count is zero whenever the implementation matches this paragraph.
The experiment treats a non-zero count as a bug. The reported gamma-batch
rule builds blocks from every report. Against honest edges those blocks can
fail, and that failure is a measurement, not a bug.

**Checker, cross-component order.** Separately, the total order is compared
with the honest condensation. A precedence pair that sits inside one component
is not counted. A pair whose transactions lie in different components is
counted when the output places the preferred-earlier transaction later. This
is the sense in which a total order respects, or fails, block-order fairness
for the honest partition: internal unfairness is allowed, and reversing two
components is not. When every component is a singleton the count equals the
receive-order violation count.

**Checker, fixed-capacity blocks.** Separately, the total order is cut into
consecutive blocks of size 1 and of size 4. Size 1 reproduces the
receive-order checker, because the block index is the position. Size 4 is not
an Aequitas block. A rule can satisfy SCC block-order fairness and still fail
the size-4 cut, if a back edge inside a large component crosses a capacity
boundary. Both numbers are reported so that the relaxation is not confused
with an arbitrary packing.

### 4.3 The (γ, B) gap and directed bandwidth

Kiayias, Leonardos, and Shen, Definition 1, say that a profile `σ` is a
(φ, B)-fair-order when, for every φ-preference of `tx` over `tx'`,

```text
σ(tx) − σ(tx') ≤ B,
```

with positions increasing in delivery order and with `B` allowed to depend on
the profile and the pair. The case of a constant `B = 0` forbids every
preference from being placed strictly backward. Definition 3 of that paper
asks for an order minimizing the longest back edge of the precedence graph.
The directed bandwidth of a graph is the maximum, over its strongly connected
components, of that value. On a DAG it is zero: a topological order has no
back edge. They show that no smaller function of the component is realizable
for every profile, and that computing the bandwidth is NP-hard.

**Checker.** For every honest precedence edge `m → m'` this note records
`pos(m) − pos(m')`. The order meets the simulator's (γ, B) predicate when
every difference is at most `B`. The predicate holds vacuously if the batch
has no precedence edge. `B = 0` is exactly the receive-order checker. The
worst gap is the maximum difference in the whole run. That is the universal
quantifier in the definition: one distant pair is enough to reject a bound.

**Bandwidth computation.** For each honest component of size at most 8, the
code enumerates permutations and returns the minimum, over orders, of the
maximum back-edge length. Larger components are skipped and reported as
skipped. They are not given a bandwidth of zero. The excess of a rule on a
batch is `max(0, worst gap of that rule) − DBW` when `DBW` was computed for
every component. A rule that only breaks edges inside a component cannot beat
this number. A rule that also places a later component before an earlier one
can be strictly worse. The excess is a comparison with the lower bound on
these instances. It is not an implementation of directed-bandwidth fairness.

### 4.4 Submission order, which is a different predicate

Receive-order fairness is about receive times. Two further counts are
reported because they answer different questions.

**Honest submission inversion.** Among honest transactions, a pair is inverted
when the later submission is ordered first. A transaction that was sent later
can arrive first. That pair can be a submission inversion and still be
receive-order-fair.

**Reactive front-run.** The front-run's send time is after the victim's. The
rate at which it is nevertheless ordered first is the simulator's record of a
causality failure for this one pair. It is not the universally composable
input-causality definition of Ciampi, Kiayias, and Shen. In the rushing
condition the front-run is first at every honest replica, so a receive-order
rule that places it first is not failing Section 4.1. It is still a completed
sandwich. That is the point of keeping the two predicates apart.

## 5. Ordering rules

Transactions break ties by transaction id. Medians use the middle sample.
`n` is odd in every call site, so the median is not an average of two times.

### 5.1 Leader receive

Sort by the reported receive time of replica 0. In the Byzantine condition
that replica is lying, and Section 3.3 makes its report a monotone encoding of
the adversarial preferred order. The leader rule then emits that order.

### 5.2 Median timestamp

Sort by the median of all five reported timestamps, lies included. With two
extreme Byzantine reports the median of a transaction moves to the minimum or
the maximum of the three honest samples, as described in Section 3.3, and no
further.

### 5.3 Gamma-batch on reported timestamps

This rule is original to the simulator. It is the obvious batch relaxation
once one has drawn the precedence graph, and it is not a claim that Aequitas
reduces to the procedure below.

```text
Input: reported receive times, replica set R, threshold γ
τ ← ceil(γ |R|)
E ← { m → m' : at least τ replicas in R received m strictly before m' }
Contract the strongly connected components of (transactions, E)
Emit components in topological order.
  Tie break: earlier median, across R, of the per-transaction medians;
  then smaller minimum transaction id.
Inside a component, sort by median receive time across R, then transaction id.
The block index of every transaction is the rank of its component.
```

On a DAG the output is a linear extension of `E`, so the receive-order checker
on `E` accepts it. On a cyclic component every total order has a back edge.
The rule still assigns one block index to the component. Block-order fairness
on those blocks holds for the relation `E`. Receive-order fairness need not.

When every replica is honest, `R` is the checker's set `H`, so the rule's
native blocks are legal for Section 4.2. When some replicas are Byzantine,
`E` is built from lies. The checker continues to use `H`. Native block-order
violations against `H` are then possible, and they are a measured consequence
of trusting reports rather than a bug.

### 5.4 Honest-oracle batch

The same algorithm, with `R = H`. In the two conditions where every replica
is honest, the oracle and the reported gamma-batch see the same matrix and
must return the same order. The run treats a disagreement as a bug. In the
Byzantine condition the oracle sees three honest replicas and the reported
rule sees five reports. They are not required to agree.

### 5.5 Adversarial reorder

Honest transactions stay in submission order. If a sandwich was submitted,
the front-run is placed immediately before the victim and the back-run
immediately after. Timestamps are ignored. With a single swap in the batch,
any order that puts the front-run before the victim and the back-run after it
has the same pool execution; contiguity is for the definition of the rule,
not because a non-swap could move the price.

## 6. What the delay conditions are for

Random delay is the case in which replicas disagree because of noise. A
single leader then follows one noisy order. A median and a precedence graph
can cancel some of that noise, and they cannot cancel a cycle.

Rushing delay is the case in which every honest replica agrees on an order
the adversary chose inside the delay bounds. Aggregation has nothing left to
correct. If the parameter inequality of Section 3.2 holds, every
timestamp-based rule, including the oracle, sees a front-run that really did
arrive first. Completing the sandwich is then what receive-order fairness
requires, not a failure of it.

Byzantine reports are the case in which the aggregation function is fed
inputs the checker will not defend. The leader is corrupt, so first-seen at
the leader is the adversary's order. The median moves, but only to the edge
of the honest sample. The reported precedence graph can add the two Byzantine
votes toward a threshold of four out of five. It cannot manufacture a 4-vote
edge that no honest replica supports.

## 7. Sandwich execution

The pool obeys the Uniswap v2 reserve update. A swap of `a` units of the
input token, fee `f`, pays

```text
amount_out = R_out × a (1 − f) / (R_in + a (1 − f))
```

and then adds the whole of `a`, fee included, to the input reserve. The fee
stays in the pool.

The front-run swaps token X for token Y. The victim does the same. The
back-run sells exactly the Y the front-run bought. If the back-run is ordered
before the front-run, it reverts. Profit is credited only when the front-run
stands before the victim and the back-run after it. A round trip that does
not surround the victim is reported separately as round-trip profit and is
not called a sandwich. Open inventory is not marked to a price.

Because the only pool-moving transactions are the front-run, the victim, and
the back-run, a completed sandwich earns exactly the profit of those three
swaps on the initial reserves, with nothing between them. The implementation
checks this identity and aborts the run if the absolute error exceeds `10⁻⁶`.

The attack size maximizes that contiguous profit on a deterministic grid,
subject to

```text
attack_in ≤ min(5 × victim_in, 0.5 × R_x).
```

At fee 0.003 the profit is still increasing at that cap for the victim sizes
used here (25 to 80). The selected size is the cap. It is the same function
of the victim for every ordering rule, so the comparison across rules is a
comparison of order, not of a rule-dependent size. It is not the optimal
sandwich size of Zhou et al.

Victim loss is the token Y the victim receives in the honest subsequence of
the same order, minus the token Y received in the full order. Non-swaps do
not change it. A completed sandwich makes the loss positive. A front-run that
is fully unwound before the victim leaves only the fees.

## 8. Experiment

The default command is `python -m orderfair.run`. The seed is `20261214`.
The batch count, replica count, fees, and delay bounds are the fields of
`SimConfig` and are copied into Section 9 by the run that produced the
tables. Directed bandwidth is exact only up to component size 8.

The primary threshold is γ = 2/3. After the orders are fixed, the receive-order
checker is run again at γ = 3/5. That second pass does not reorder anything.

Property tests in `tests/` cover the pool arithmetic, the threshold
`ceil(γ n)`, a three-cycle whose directed bandwidth is 1 while median order inside that component leaves a back edge of length 2, a DAG on which
gamma-batch has no receive-order violation, the Byzantine median identity,
the rushing schedule, and the invariants in `orderfair.invariants`: block
size 1 matches receive-order violations, the oracle's native block-order
count is zero, reported gamma-batch matches the oracle when no replica is
Byzantine, the adversarial order completes every sandwich it submits, and the
rushing schedule completes every sandwich for every rule.

## 9. Results

<!-- GENERATED_RESULTS_START -->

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

![Receive-order, fixed-block, and SCC-block checkers](results/fairness_comparison.png)

![Sandwich completion and profit](results/sandwich_profit.png)

<!-- GENERATED_RESULTS_END -->

## 10. Limitations

The checkers inspect one serialization of one closed batch. Kelkar et al.
quantify over honest nodes' deliveries in a protocol execution, with warmup
and a negligible error. Kiayias, Leonardos, and Shen quantify over outputs of
a serialization function that may be handed adversarial profiles, and their
bound depends on the component. Passing the simulator's (γ, B) predicate is
not a proof of either definition. A non-zero violation rate is still a real
property of these orders under the stated premise.

Gamma-batch is a deterministic social-choice rule on one snapshot of
timestamps. It does not implement FIFO broadcast, set agreement, or the
finalization steps of Aequitas. It has no liveness argument. A large
component becomes one block and is ordered inside by median time, which need
not minimize directed bandwidth. The excess column is exactly that gap on the
instances where bandwidth was computed.

Directed bandwidth is skipped above size 8. A skipped component is omitted
from the excess, not treated as bandwidth zero.

The Byzantine adversary is specialized. Two replicas publish one fake order
aimed at the sandwich and at the leader. A different lie could target the
precedence graph more carefully. Honest delays are uniform and independent,
not a worst-case schedule inside the interval, except in the rushing
condition where the schedule is explicit. Replicas do not equivocate across
different recipients; each Byzantine replica has one report.

The pool has one swap per batch, a fixed fee, and reserves that reset. There
is no priority gas auction, no competing searcher, and no multi-block price
path. The attack size sits on a capital cap. Profit is in token X of this
pool.

The rushing condition is the sharp negative result for timestamp aggregation:
once every honest replica has received the front-run first, every rule in
this note that follows those replicas will complete the sandwich. A definition
that blocked it would be an input-causality property, which this checker does
not implement. The note measures the difference. It does not propose a
protocol that enforces causality.

The absence of a cycle in one run is not a theorem. At γ = 2/3 with five
honest replicas, four replicas must agree before an edge exists. In the
random-delay and rushing conditions, Section 9 records whether that relation
was a DAG. Cycles are present in the three-transaction example in the tests,
in the γ = 3/5 re-check, and in the Byzantine condition, where only three
honest replicas are counted and the threshold falls to 2. There the oracle
still has zero native block-order violations, and the positional gap is the
quantity to compare with directed bandwidth.

No figure in Section 9 is an estimate for Ethereum, for any other chain, or
for any deployed automated market maker.

## References

P. Daian, S. Goldfeder, T. Kell, Y. Li, X. Zhao, I. Bentov, L. Breidenbach,
and A. Juels. Flash Boys 2.0: Frontrunning in decentralized exchanges, miner
extractable value, and consensus instability. IEEE Symposium on Security and
Privacy, 2020.

M. Kelkar, F. Zhang, S. Goldfeder, and A. Juels. Order-fairness for Byzantine
consensus. CRYPTO 2020. Full version: ePrint 2020/269.

A. Kiayias, N. Leonardos, and Y. Shen. Ordering transactions with bounded
unfairness: definitions, complexity and constructions. ePrint 2023/1253.

M. Ciampi, A. Kiayias, and Y. Shen. Universal composable transaction
serialization with order fairness. ePrint 2024/1296.

M. Ciampi, A. Kiayias, and Y. Shen. Universally composable transaction order
fairness: refined definitions and adaptive security. ePrint 2025/1527.

L. Zhou, K. Qin, C. Ferreira Torres, D. V. Le, and A. Gervais. High-frequency
trading on decentralized on-chain exchanges. IEEE Symposium on Security and
Privacy, 2021.
