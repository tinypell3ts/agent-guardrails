"""Statistics for comparing labellers, graders and configs."""

from __future__ import annotations

from collections import Counter
from collections.abc import Hashable, Sequence


def cohen_kappa(first: Sequence[Hashable], second: Sequence[Hashable]) -> float | None:
    """How far two raters agree beyond chance: 1 is perfect, 0 is chance, below 0 is worse.

    None when chance alone would make them agree on everything (both gave one
    and the same label throughout), where kappa is undefined.
    """
    if len(first) != len(second) or not first:
        raise ValueError("kappa needs two equally long, non-empty lists of ratings")
    n = len(first)
    observed = sum(a == b for a, b in zip(first, second, strict=True)) / n
    first_counts, second_counts = Counter(first), Counter(second)
    chance = sum(first_counts[label] * second_counts[label] for label in first_counts) / n**2
    if chance == 1:
        return None
    return (observed - chance) / (1 - chance)
