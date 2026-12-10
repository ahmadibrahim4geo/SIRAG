"""SIRAG P13 reference implementation — inter-rater agreement.

Cohen's kappa (two raters) and Krippendorff's alpha (nominal, any number of raters,
missing values allowed). Used for AI_JURY_REVIEWED records and, later, for any
volunteer human reviewers. Pure standard library.
"""
from __future__ import annotations

from collections import Counter
from itertools import permutations


def cohen_kappa(a: list, b: list) -> float:
    if len(a) != len(b) or not a:
        raise ValueError("Ratings must be non-empty and equal length")
    n = len(a)
    po = sum(x == y for x, y in zip(a, b)) / n
    ca, cb = Counter(a), Counter(b)
    pe = sum(ca[k] * cb.get(k, 0) for k in ca) / (n * n)
    if pe == 1.0:
        return 1.0 if po == 1.0 else 0.0
    return (po - pe) / (1 - pe)


def krippendorff_alpha_nominal(units: list[list]) -> float:
    """units: one list per item with each rater's label (None = missing)."""
    coincidence: Counter = Counter()
    for unit in units:
        vals = [v for v in unit if v is not None]
        m = len(vals)
        if m < 2:
            continue
        for c, k in permutations(vals, 2):
            coincidence[(c, k)] += 1 / (m - 1)
    n_c: Counter = Counter()
    for (c, _k), w in coincidence.items():
        n_c[c] += w
    n = sum(n_c.values())
    if n <= 1:
        raise ValueError("Not enough pairable values")
    d_o = sum(w for (c, k), w in coincidence.items() if c != k) / n
    d_e = sum(n_c[c] * n_c[k] for c in n_c for k in n_c if c != k) / (n * (n - 1))
    if d_e == 0:
        return 1.0
    return 1 - d_o / d_e


if __name__ == "__main__":
    # Textbook check (Krippendorff 2011 nominal example, 4 coders x 12 units): alpha ~= 0.743
    data = [
        [1, 1, None, 1], [2, 2, 3, 2], [3, 3, 3, 3], [3, 3, 3, 3], [2, 2, 2, 2], [1, 2, 3, 4],
        [4, 4, 4, 4], [1, 1, 2, 1], [2, 2, 2, 2], [None, 5, 5, 5], [None, None, 1, 1], [None, None, 3, None],
    ]
    alpha = krippendorff_alpha_nominal(data)
    assert abs(alpha - 0.743) < 0.001, alpha
    assert cohen_kappa(["a", "b", "a", "a"], ["a", "b", "a", "a"]) == 1.0
    k = cohen_kappa(["y", "y", "n", "n", "y"], ["y", "n", "n", "n", "y"])
    assert abs(k - 0.6153846) < 1e-6, k
    print(f"OK alpha={alpha:.4f} kappa={k:.4f}")
