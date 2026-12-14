"""Names used in tables and figures."""

from __future__ import annotations

RULE_LABELS: dict[str, str] = {
    "leader_receive": "Leader receive",
    "median_timestamp": "Median timestamp",
    "gamma_batch": "Gamma-batch, reported",
    "oracle_honest_batch": "Honest-oracle batch",
    "adversarial_reorder": "Adversarial reorder",
}

CONDITION_LABELS: dict[str, str] = {
    "random_honest": "Random honest delays",
    "rushing_delay": "Rushing delay adversary",
    "byzantine_reports": "Byzantine timestamp reports",
}

CONDITION_ORDER: tuple[str, ...] = (
    "random_honest",
    "rushing_delay",
    "byzantine_reports",
)

RULE_ORDER: tuple[str, ...] = (
    "leader_receive",
    "median_timestamp",
    "gamma_batch",
    "oracle_honest_batch",
    "adversarial_reorder",
)
