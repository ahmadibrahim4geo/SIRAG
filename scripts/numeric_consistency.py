# -*- coding: utf-8 -*-
"""
Deterministic Statistical & Numeric Consistency Engine (SIRAG V4.1 Phase 16 / T5.2.3 N5).
Uses scipy.stats for exact recomputation of reported t, F, chi2, Pearson r, z tests,
GRIM mean granularity checks, table sum verification, and abstract/body numeric matching.
NEVER uses an LLM to calculate p-values or sums.
"""
import argparse
import json
import math
import re
import sys

try:
    from scipy import stats as scipy_stats
    HAS_SCIPY = True
except Exception:
    scipy_stats = None
    HAS_SCIPY = False

LIMITATIONS_DISCLOSURE = (
    "Deterministic recomputation verifies exact unadjusted two-tailed tests (t, F, chi2, Pearson r, z), "
    "GRIM integer means, and explicit table sums; incomplete syntax or Greenhouse-Geisser/Huynh-Feldt/Bonferroni-corrected "
    "values without full parameters are classified honestly as NOT_CHECKABLE."
)

STAT_RE = re.compile(
    r"(?P<type>t|F|chi2|χ2|r|z)\s*"
    r"(?:\(\s*(?P<df1>\d+(?:\.\d+)?)\s*(?:,\s*(?P<df2>\d+(?:\.\d+)?)\s*)?\))?\s*"
    r"=\s*(?P<val>[-−]?\d+(?:\.\d+)?)\s*[,;،]\s*"
    r"p\s*(?P<op>[<>=≤≥])\s*(?P<p>0?\.\d+|1\.0+)",
    re.UNICODE | re.IGNORECASE,
)

def _decimal_places(num_str: str) -> int:
    s = num_str.replace("−", "-").strip()
    if "." not in s:
        return 0
    return len(s.split(".", 1)[1])

def compute_p_interval(test_type: str, val_str: str, df1: float, df2: float = None):
    """Compute [p_min, p_max] accounting for +/- 0.5 ULP rounding of reported statistic."""
    if not HAS_SCIPY:
        return None, None, "SCIPY_UNAVAILABLE"
    dec = _decimal_places(val_str)
    delta = 0.5 * (10 ** (-dec))
    v = float(val_str.replace("−", "-"))
    low = v - delta
    high = v + delta
    t_low = test_type.lower()

    if t_low == "t":
        if df1 is None or df1 <= 0:
            return None, None, "MISSING_DF"
        p1 = 2.0 * float(scipy_stats.t.sf(abs(low), df1))
        p2 = 2.0 * float(scipy_stats.t.sf(abs(high), df1))
        # Crossing zero yields max p = 1.0
        p_max = 1.0 if low <= 0 <= high else max(p1, p2)
        p_min = min(p1, p2)
        return p_min, p_max, "OK"

    if t_low == "f":
        if df1 is None or df2 is None or df1 <= 0 or df2 <= 0:
            return None, None, "MISSING_DF"
        p_min = float(scipy_stats.f.sf(max(0.0, high), df1, df2))
        p_max = float(scipy_stats.f.sf(max(0.0, low), df1, df2))
        return p_min, p_max, "OK"

    if t_low in ("chi2", "χ2"):
        if df1 is None or df1 <= 0:
            return None, None, "MISSING_DF"
        p_min = float(scipy_stats.chi2.sf(max(0.0, high), df1))
        p_max = float(scipy_stats.chi2.sf(max(0.0, low), df1))
        return p_min, p_max, "OK"

    if t_low == "z":
        p1 = 2.0 * float(scipy_stats.norm.sf(abs(low)))
        p2 = 2.0 * float(scipy_stats.norm.sf(abs(high)))
        p_max = 1.0 if low <= 0 <= high else max(p1, p2)
        return min(p1, p2), p_max, "OK"

    if t_low == "r":
        if df1 is None or df1 <= 0:
            return None, None, "MISSING_DF"
        # NOTE: In APA reports r(df) gives df = n - 2 directly!
        def r_to_p(rv):
            if abs(rv) >= 1.0:
                return 0.0
            t_eq = abs(rv) * math.sqrt(df1 / max(1e-12, 1.0 - rv * rv))
            return 2.0 * float(scipy_stats.t.sf(t_eq, df1))
        c_low = max(-0.999999, min(0.999999, low))
        c_high = max(-0.999999, min(0.999999, high))
        p_max = 1.0 if low <= 0 <= high else max(r_to_p(c_low), r_to_p(c_high))
        p_min = min(r_to_p(c_low), r_to_p(c_high))
        return p_min, p_max, "OK"

    return None, None, "UNKNOWN_TEST"

def check_statistical_text(text: str, locator: str = "body"):
    """Scan text for statistical expressions and verify determinism via scipy.stats."""
    if not isinstance(text, str):
        raise ValueError("text string required")
    results = []
    # Mask context markers indicating corrected tests (Greenhouse-Geisser / Huynh-Feldt / Bonferroni) -> NOT_CHECKABLE
    corrected_hint = bool(re.search(r"Greenhouse-Geisser|Huynh-Feldt|Bonferroni|one-tailed|ذيلي|مصح[ّ]?ح", text, re.I))

    for idx, m in enumerate(STAT_RE.finditer(text)):
        ttype = m.group("type")
        df1_s, df2_s = m.group("df1"), m.group("df2")
        val_s, op, p_s = m.group("val"), m.group("op"), m.group("p")

        if corrected_hint or df1_s is None and ttype.lower() != "z":
            results.append({
                "check_id": f"STAT-{idx+1}", "raw": m.group(0), "locator": locator,
                "status": "NOT_CHECKABLE",
                "reason": "Corrected test or missing degrees of freedom (cannot verify unadjusted exact two-tailed p)."
            })
            continue

        # Fractional df signals Greenhouse-Geisser or Welch correction: check Welch df for t if >1, else NOT_CHECKABLE for F
        df1 = float(df1_s) if df1_s else None
        df2 = float(df2_s) if df2_s else None
        if ttype.lower() == "f" and ((df1 and not df1.is_integer()) or (df2 and not df2.is_integer())):
            results.append({
                "check_id": f"STAT-{idx+1}", "raw": m.group(0), "locator": locator,
                "status": "NOT_CHECKABLE", "reason": "Non-integer F df indicates adjusted degrees of freedom."
            })
            continue

        p_min, p_max, err = compute_p_interval(ttype, val_s, df1, df2)
        if err != "OK":
            results.append({"check_id": f"STAT-{idx+1}", "raw": m.group(0), "locator": locator, "status": "NOT_CHECKABLE", "reason": err})
            continue

        p_rep = float(p_s)
        p_dec = _decimal_places(p_s)
        p_rep_low = max(0.0, p_rep - 0.5 * (10 ** (-p_dec)))
        p_rep_high = min(1.0, p_rep + 0.5 * (10 ** (-p_dec)))
        p_mid = (p_min + p_max) / 2.0

        consistent = False
        possible_rounding = False
        if op == "=":
            if p_min <= p_rep_high and p_max >= p_rep_low:
                consistent = True
            elif abs(p_mid - p_rep) <= max(0.005, 10 ** (-p_dec)):
                possible_rounding = True
        elif op in ("<", "≤"):
            # Reported p < thresh: check if true interval includes values strictly <= thresh (or <= thresh + ULP)
            if p_min <= p_rep + 1e-6:
                consistent = True
            elif abs(p_min - p_rep) <= 0.005:
                possible_rounding = True
        elif op in (">", "≥"):
            if p_max >= p_rep - 1e-6:
                consistent = True
            elif abs(p_max - p_rep) <= 0.005:
                possible_rounding = True

        status = "CONSISTENT" if consistent else ("POSSIBLE_ROUNDING" if possible_rounding else "CONFIRMED_INCONSISTENCY")
        results.append({
            "check_id": f"STAT-{idx+1}",
            "raw": m.group(0),
            "locator": locator,
            "test_type": ttype,
            "computed_p_range": [round(p_min, 6), round(p_max, 6)],
            "reported_p_expr": f"p {op} {p_s}",
            "status": status,
            "reason": "Matches deterministic scipy computation." if status != "CONFIRMED_INCONSISTENCY"
                      else f"Reported {op} {p_s} diverges outside computed exact interval [{p_min:.5f}, {p_max:.5f}]."
        })
    return results

def check_grim(mean: float, n: int, decimals: int = 2, scale_items: int = 1):
    """
    Granularity-Related Inconsistency of Means (Brown & Heathers 2017):
    Validates whether reported `mean` on N integer items/scale_items is arithmetically possible.
    Only applicable when N * scale_items < 10 ** decimals (else all decimal combinations can match).
    """
    if n <= 0 or scale_items <= 0 or decimals < 0:
        raise ValueError("Positive sample size and scale_items required")
    denom = n * scale_items
    if denom >= (10 ** decimals):
        return {
            "status": "NOT_CHECKABLE",
            "reason": f"GRIM test has no discriminatory power when n*items ({denom}) >= 10^{decimals}."
        }
    tol = 0.5 * (10 ** (-decimals))
    total_low = math.ceil((mean - tol - 1e-12) * denom)
    total_high = math.floor((mean + tol + 1e-12) * denom)
    feasible = [k for k in range(total_low, total_high + 1) if abs(round(k / denom, decimals) - round(mean, decimals)) < 1e-9]
    if feasible:
        return {"status": "CONSISTENT", "feasible_sum": feasible[0], "possible_mean": round(feasible[0] / denom, decimals)}
    return {
        "status": "CONFIRMED_INCONSISTENCY",
        "reason": f"Mean {mean} with {decimals} decimals is arithmetically impossible for n={n}, items={scale_items}."
    }

def check_table_sums(table: dict):
    """Verify table numeric rows and percentages match reported totals cleanly."""
    rows = table.get("rows", [])
    reported_total = table.get("reported_total")
    col = table.get("column", "value")
    tolerance = float(table.get("tolerance", 0.5))
    vals = [float(r[col]) for r in rows if r.get(col) is not None]
    computed = sum(vals)
    issues = []
    if reported_total is not None and abs(computed - float(reported_total)) > tolerance:
        issues.append({
            "check_id": "TABLE-SUM",
            "status": "CONFIRMED_INCONSISTENCY",
            "computed_sum": round(computed, 4),
            "reported_total": float(reported_total),
            "reason": f"Column '{col}' sums to {computed:.4f}, differing from reported total {reported_total}."
        })
    pct_col = table.get("percent_column")
    if pct_col:
        pvals = [float(r[pct_col]) for r in rows if r.get(pct_col) is not None]
        psum = sum(pvals)
        if abs(psum - 100.0) > max(tolerance, 1.5):
            issues.append({
                "check_id": "TABLE-PCT-SUM",
                "status": "CONFIRMED_INCONSISTENCY",
                "computed_pct_sum": round(psum, 4),
                "reason": f"Percentage column '{pct_col}' sums to {psum:.4f}%, deviating from 100% beyond rounding."
            })
    return {
        "status": "CONFIRMED_INCONSISTENCY" if issues else "CONSISTENT",
        "computed_sum": round(computed, 4),
        "issues": issues
    }

def check_abstract_body_match(abstract_numbers: list, body_numbers: list):
    """Ensure numbers/metrics stated in abstract appear accurately in main body results."""
    a_set = {round(float(x), 4) for x in abstract_numbers}
    b_set = {round(float(x), 4) for x in body_numbers}
    unmatched = sorted(a_set - b_set)
    return {
        "status": "CONFIRMED_INCONSISTENCY" if unmatched else "CONSISTENT",
        "unmatched_abstract_numbers": unmatched,
        "reason": f"Abstract values {unmatched} absent from verified body numbers." if unmatched else "All abstract figures match body results."
    }

def run_numeric_audit(payload: dict):
    out = {
        "engine": "scipy_deterministic" if HAS_SCIPY else "python_partial",
        "limitations": LIMITATIONS_DISCLOSURE,
        "stat_checks": [],
        "grim_checks": [],
        "table_checks": [],
        "abstract_check": None
    }
    if "text" in payload:
        out["stat_checks"] = check_statistical_text(payload["text"], payload.get("locator", "text"))
    for g in payload.get("grim", []):
        out["grim_checks"].append(check_grim(g["mean"], g["n"], g.get("decimals", 2), g.get("scale_items", 1)))
    for tbl in payload.get("tables", []):
        out["table_checks"].append(check_table_sums(tbl))
    if "abstract_numbers" in payload and "body_numbers" in payload:
        out["abstract_check"] = check_abstract_body_match(payload["abstract_numbers"], payload["body_numbers"])

    all_statuses = (
        [c["status"] for c in out["stat_checks"]]
        + [c["status"] for c in out["grim_checks"]]
        + [c["status"] for c in out["table_checks"]]
        + ([out["abstract_check"]["status"]] if out["abstract_check"] else [])
    )
    out["overall_status"] = "CONFIRMED_INCONSISTENCY" if "CONFIRMED_INCONSISTENCY" in all_statuses else (
        "POSSIBLE_ROUNDING" if "POSSIBLE_ROUNDING" in all_statuses else "CONSISTENT"
    )
    return out

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--json", help="Inline JSON payload, or read stdin if omitted")
    args = p.parse_args()
    raw = args.json if args.json else sys.stdin.read()
    print(json.dumps(run_numeric_audit(json.loads(raw)), ensure_ascii=False, indent=2))
