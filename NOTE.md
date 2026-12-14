# Order fairness and blockchain security

A ledger protocol that only guarantees consistency and liveness can still
let whoever builds the block choose any permutation of the transactions it
contains. On a chain with a public mempool and a stateful automated market
maker, that choice is not cosmetic. A transaction that buys an asset moves
the price. An adversary who can place their own transaction immediately
before and after it — a sandwich — buys cheap, lets the victim push the
price, and sells. The profit is a security failure of the ordering layer,
not a bug in the arithmetic of the market maker.

Order-fairness research treats the relative order of transactions as a
property the protocol should enforce, in the same family as consistency and
liveness. Receive-order fairness asks the output to follow a large enough
fraction of honest receive times. That property is impossible in general,
because those receive orders can cycle. Block-order fairness weakens the
requirement to block indices, so a cycle can sit inside one block. Bounded
unfairness asks a different quantitative question: when some pair is ordered
against the timestamps, how many positions apart are the two transactions?

Those definitions do not, by themselves, stop a reactive sandwich. If the
adversary sees the victim's transaction and delivers a front-run that honest
replicas really do receive first, a receive-order rule will place the
front-run first. The rule has followed the timestamps. The victim is still
sandwiched. Stopping that attack needs something closer to input causality:
a transaction that was caused by another one should not be settled before it.
Timestamp aggregation and causality are different security goals.

This repository measures that distinction in a toy network and a
constant-product pool. It does not claim that any of the simulated rules is
secure, and it does not measure Ethereum or any other deployed chain.
