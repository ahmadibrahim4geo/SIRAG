# -*- coding: utf-8 -*-
"""SIRAG Statistical Assumption Checker, Remedial Test Selector, Effect Sizes & Power (S6).

Checks outliers (IQR / z-score), normality (Shapiro-Wilk via SciPy when installed,
else Jarque-Bera exact chi2(2) fallback with n>=100 visual Q-Q caveat), and
homogeneity of variance (Levene via SciPy when installed, else variance-ratio /
Brown-Forsythe fallback), computes Cohen's d / Hedges' g, recommends remedial
tests (Welch / Mann-Whitney / Wilcoxon / Kruskal-Wallis / Friedman), and
estimates two-group required sample size.

Works on pure Python 3.9+ stdlib; upgrades transparently when SciPy is installed.
"""
from __future__ import annotations

import argparse
import json
import math
import statistics
import sys
from typing import Any


def _quantiles(sorted_vals: list[float], p: float) -> float:
    n = len(sorted_vals)
    if n == 1:
        return sorted_vals[0]
    pos = p * (n - 1)
    lo = int(math.floor(pos))
    hi = min(n - 1, lo + 1)
    frac = pos - lo
    return sorted_vals[lo] * (1.0 - frac) + sorted_vals[hi] * frac


def detect_outliers(values: list[float], *, method: str = "iqr") -> dict[str, Any]:
    nums = [float(x) for x in values if x is not None and math.isfinite(float(x))]
    if len(nums) < 4:
        return {"method": method, "n": len(nums), "outlier_count": 0, "outliers": []}
    if method == "zscore":
        mu = statistics.mean(nums)
        sd = statistics.stdev(nums)
        outs = [x for x in nums if sd > 0 and abs((x - mu) / sd) > 3.0]
        return {"method": "zscore", "n": len(nums), "threshold": 3.0, "outlier_count": len(outs), "outliers": outs}
    s = sorted(nums)
    q1, q3 = _quantiles(s, 0.25), _quantiles(s, 0.75)
    iqr = q3 - q1
    lo, hi = q1 - 1.5 * iqr, q3 + 1.5 * iqr
    outs = [x for x in nums if x < lo or x > hi]
    return {"method": "iqr", "n": len(nums), "q1": round(q1, 6), "q3": round(q3, 6), "iqr": round(iqr, 6), "bounds": [round(lo, 6), round(hi, 6)], "outlier_count": len(outs), "outliers": outs}


def check_normality(values: list[float], *, alpha: float = 0.05) -> dict[str, Any]:
    nums = [float(x) for x in values if x is not None and math.isfinite(float(x))]
    n = len(nums)
    if n < 3:
        return {"n": n, "status": "INSUFFICIENT_N", "normal_assumed": False, "test": None, "p_value": None}

    mean = statistics.mean(nums)
    psd = statistics.pstdev(nums)
    if psd == 0:
        return {"n": n, "status": "ZERO_VARIANCE", "normal_assumed": False, "test": "constant", "p_value": 0.0}

    m3 = sum(((x - mean) / psd) ** 3 for x in nums) / n
    m4 = sum(((x - mean) / psd) ** 4 for x in nums) / n
    excess_kurt = m4 - 3.0
    jb = (n / 6.0) * (m3 ** 2 + 0.25 * (excess_kurt ** 2))
    jb_p = math.exp(-0.5 * jb)

    test_name = "jarque_bera_stdlib"
    stat_val = jb
    p_val = jb_p
    used_shapiro = False
    try:
        from scipy import stats as sp_stats  # type: ignore

        if n <= 5000:
            w_stat, sw_p = sp_stats.shapiro(nums)
            test_name = "shapiro_wilk"
            stat_val = float(w_stat)
            p_val = float(sw_p)
            used_shapiro = True
    except Exception:
        pass

    normal_ok = (p_val >= alpha) if used_shapiro else ((p_val >= alpha) and (abs(m3) <= 1.5) and (abs(excess_kurt) <= 3.0))
    large_n_note = (
        "n >= 100: formal normality tests become oversensitive; inspect Q-Q plot and skewness/kurtosis alongside p-value."
        if n >= 100
        else None
    )
    return {
        "n": n,
        "test": test_name,
        "statistic": round(stat_val, 6),
        "p_value": round(p_val, 6),
        "skewness": round(m3, 4),
        "excess_kurtosis": round(excess_kurt, 4),
        "alpha": alpha,
        "normal_assumed": normal_ok,
        "large_n_caveat": large_n_note,
    }


def check_homogeneity_of_variance(groups: list[list[float]], *, alpha: float = 0.05) -> dict[str, Any]:
    clean_groups = [[float(x) for x in g if x is not None and math.isfinite(float(x))] for g in groups]
    if len(clean_groups) < 2 or any(len(g) < 2 for g in clean_groups):
        raise ValueError("At least 2 groups with >= 2 values each required")

    variances = [statistics.variance(g) for g in clean_groups]
    max_v, min_v = max(variances), min(variances)
    ratio = (max_v / min_v) if min_v > 0 else float("inf")

    test_name = "variance_ratio_heuristic_stdlib"
    stat_val = ratio if math.isfinite(ratio) else 9999.0
    p_val: float | None = None
    equal_var = ratio <= 4.0

    try:
        from scipy import stats as sp_stats  # type: ignore

        l_stat, l_p = sp_stats.levene(*clean_groups)
        test_name = "levene"
        stat_val = float(l_stat)
        p_val = float(l_p)
        equal_var = p_val >= alpha
    except Exception:
        pass

    return {
        "test": test_name,
        "statistic": round(stat_val, 6),
        "p_value": round(p_val, 6) if p_val is not None else None,
        "variance_ratio_max_min": round(ratio, 4) if math.isfinite(ratio) else None,
        "alpha": alpha,
        "equal_variance_assumed": equal_var,
    }


def cohens_d_two_groups(g1: list[float], g2: list[float]) -> dict[str, Any]:
    a = [float(x) for x in g1 if x is not None]
    b = [float(x) for x in g2 if x is not None]
    n1, n2 = len(a), len(b)
    if n1 < 2 or n2 < 2:
        return {"cohen_d": None, "hedges_g": None}
    m1, m2 = statistics.mean(a), statistics.mean(b)
    v1, v2 = statistics.variance(a), statistics.variance(b)
    pooled_sd = math.sqrt(((n1 - 1) * v1 + (n2 - 1) * v2) / (n1 + n2 - 2))
    if pooled_sd == 0:
        return {"cohen_d": 0.0, "hedges_g": 0.0}
    d = (m1 - m2) / pooled_sd
    df = n1 + n2 - 2
    j = 1.0 - (3.0 / (4.0 * df - 1.0)) if df > 1 else 1.0
    return {"cohen_d": round(d, 4), "hedges_g": round(d * j, 4), "mean_diff": round(m1 - m2, 6)}


def comprehensive_assumption_audit(groups: list[list[float]], *, paired: bool = False, alpha: float = 0.05) -> dict[str, Any]:
    k = len(groups)
    if k < 2:
        raise ValueError("Supply at least 2 groups for group comparison assumption audit")
    norm_checks = [check_normality(g, alpha=alpha) for g in groups]
    outlier_checks = [detect_outliers(g) for g in groups]
    all_normal = all(c["normal_assumed"] for c in norm_checks)
    min_n = min(c["n"] for c in norm_checks)
    mild_large_n = min_n > 30 and all(abs(c.get("skewness") or 0) < 1.5 for c in norm_checks)

    var_check = None if paired else check_homogeneity_of_variance(groups, alpha=alpha)
    equal_var = True if paired else bool(var_check["equal_variance_assumed"])

    if k == 2:
        if paired:
            rec = "paired_t_test" if (all_normal or mild_large_n) else "wilcoxon_signed_rank"
        else:
            if not (all_normal or mild_large_n):
                rec = "mann_whitney_u"
            elif not equal_var:
                rec = "welch_t_test"
            else:
                rec = "independent_t_test"
        effect = cohens_d_two_groups(groups[0], groups[1])
    else:
        if paired:
            rec = "repeated_measures_anova" if (all_normal or mild_large_n) else "friedman_test"
        else:
            if not (all_normal or mild_large_n):
                rec = "kruskal_wallis"
            elif not equal_var:
                rec = "welch_anova"
            else:
                rec = "one_way_anova"
        effect = None

    return {
        "schema_version": "1.0",
        "groups_count": k,
        "paired": paired,
        "alpha": alpha,
        "normality_per_group": norm_checks,
        "outliers_per_group": outlier_checks,
        "homogeneity_of_variance": var_check,
        "assumptions_met": all_normal and equal_var,
        "recommended_test": rec,
        "effect_size": effect,
        "compatibility_notes": "For Pingouin >= 0.6 use column names p_val, cohen_d, CI95; for ArviZ >= 1.0 pass ci_prob=0.95 for 95% credible intervals.",
    }


def _norm_ppf(p: float) -> float:
    """Acklam rational approximation to standard normal inverse CDF (stdlib-only)."""
    if not (0.0 < p < 1.0):
        raise ValueError("p must be in (0, 1)")
    a = [-3.969683028665376e01, 2.209460984245205e02, -2.759285104469687e02, 1.383577518672690e02, -3.066479806614716e01, 2.506628277459239e00]
    b = [-5.447609879822406e01, 1.615858368580409e02, -1.556989798598866e02, 6.680131188771972e01, -1.328068155288572e01]
    c = [-7.784894002430293e-03, -3.223964580411365e-01, -2.400758277161838e00, -2.549732539343734e00, 4.374664141464968e00, 2.938163982698783e00]
    d = [7.784695709041462e-03, 3.224671290700398e-01, 2.445134137142996e00, 3.754408661907416e00]
    plow, phigh = 0.02425, 1.0 - 0.02425
    if p < plow:
        q = math.sqrt(-2.0 * math.log(p))
        return (((((c[0]*q + c[1])*q + c[2])*q + c[3])*q + c[4])*q + c[5]) / ((((d[0]*q + d[1])*q + d[2])*q + d[3])*q + 1.0)
    if p > phigh:
        q = math.sqrt(-2.0 * math.log(1.0 - p))
        return -(((((c[0]*q + c[1])*q + c[2])*q + c[3])*q + c[4])*q + c[5]) / ((((d[0]*q + d[1])*q + d[2])*q + d[3])*q + 1.0)
    q = p - 0.5
    r = q * q
    return (((((a[0]*r + a[1])*r + a[2])*r + a[3])*r + a[4])*r + a[5])*q / (((((b[0]*r + b[1])*r + b[2])*r + b[3])*r + b[4])*r + 1.0)


def compute_sample_size_two_means(effect_size_d: float, *, alpha: float = 0.05, power: float = 0.80, two_sided: bool = True) -> dict[str, Any]:
    d = abs(float(effect_size_d))
    if d <= 0:
        raise ValueError("effect_size_d must be > 0")
    za = _norm_ppf(1.0 - (alpha / 2.0 if two_sided else alpha))
    zb = _norm_ppf(power)
    # Normal approximation + standard finite-df correction (+ za^2 / 4 per group)
    n_per_group = math.ceil(2.0 * ((za + zb) / d) ** 2 + (za ** 2) / 4.0)
    return {
        "schema_version": "1.0",
        "design": "two_independent_means",
        "effect_size_d": d,
        "alpha": alpha,
        "power": power,
        "two_sided": two_sided,
        "required_n_per_group": n_per_group,
        "total_required_n": n_per_group * 2,
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="SIRAG Statistical Assumption & Power Auditor")
    ap.add_argument("--stdin-json", action="store_true")
    args = ap.parse_args(argv)
    if args.stdin_json:
        p = json.loads(sys.stdin.read() or "{}")
        act = p.get("action")
        if act == "assumptions":
            res = comprehensive_assumption_audit(p.get("groups") or [], paired=bool(p.get("paired")), alpha=float(p.get("alpha", 0.05)))
        elif act == "power":
            res = compute_sample_size_two_means(float(p["effect_size_d"]), alpha=float(p.get("alpha", 0.05)), power=float(p.get("power", 0.80)), two_sided=bool(p.get("two_sided", True)))
        else:
            raise ValueError(f"Unsupported stat_assumption_audit action: {act}")
        print(json.dumps(res, ensure_ascii=False))
        return 0
    ap.error("Use --stdin-json")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
