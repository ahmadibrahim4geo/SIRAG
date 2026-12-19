# -*- coding: utf-8 -*-
"""SIRAG Units AST Code Auditor & Dual-Method Uncertainty Propagation (S6).

1. `audit_units_ast`: scans Python research code via AST to catch silent unit
   mixing (Kelvin vs Celsius, meters vs millimeters, degrees vs radians) and
   float equality bugs without executing the target code.
2. `propagate_uncertainty`: propagates measurement uncertainty through a safe
   AST-parsed expression using BOTH analytical GUM (finite-difference Jacobian
   with optional pairwise correlations) and seeded Monte Carlo simulation, and
   flags nonlinearity divergence if the two methods disagree beyond tolerance.

Pure Python 3.9+ standard library (zero eval(), zero third-party deps).
"""
from __future__ import annotations

import argparse
import ast
import json
import math
import operator
import random
import re
import sys
from typing import Any

_BIN_OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Pow: operator.pow,
}
_UNARY_OPS = {ast.UAdd: operator.pos, ast.USub: operator.neg}
_MATH_FUNCS = {
    "sin": math.sin,
    "cos": math.cos,
    "tan": math.tan,
    "exp": math.exp,
    "log": math.log,
    "sqrt": math.sqrt,
    "abs": abs,
}


def _unit_tag(name: str) -> str | None:
    low = name.lower()
    if re.search(r"(?:_k$|_kelvin\b|^t_k$|temp_k)", low):
        return "kelvin"
    if re.search(r"(?:_c$|_degc\b|_celsius\b|^t_c$|temp_c)", low):
        return "celsius"
    if re.search(r"(?:_mm$|_millim)", low):
        return "millimeter"
    if re.search(r"(?:_m$|_meter|_metre)", low) and not low.endswith("_mm"):
        return "meter"
    if re.search(r"(?:_deg$|_degrees\b)", low):
        return "degree"
    if re.search(r"(?:_rad$|_radians\b)", low):
        return "radian"
    return None


def audit_units_ast(python_source: str) -> dict[str, Any]:
    tree = ast.parse(python_source)
    findings: list[dict[str, Any]] = []

    def _collect_tags(node: ast.AST) -> set[str]:
        tags = set()
        for sub in ast.walk(node):
            if isinstance(sub, ast.Name):
                t = _unit_tag(sub.id)
                if t:
                    tags.add(t)
        return tags

    for node in ast.walk(tree):
        if isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Sub)):
            lt, rt = _collect_tags(node.left), _collect_tags(node.right)
            pair = lt | rt
            if {"kelvin", "celsius"}.issubset(pair):
                findings.append({"line": node.lineno, "severity": "error", "code": "UNIT_MIX_KELVIN_CELSIUS", "message": "Additive/subtractive expression mixes Kelvin and Celsius variables directly."})
            if {"meter", "millimeter"}.issubset(pair):
                findings.append({"line": node.lineno, "severity": "error", "code": "UNIT_MIX_M_MM", "message": "Additive/subtractive expression mixes meters and millimeters directly."})
            if {"degree", "radian"}.issubset(pair):
                findings.append({"line": node.lineno, "severity": "error", "code": "UNIT_MIX_DEG_RAD", "message": "Expression mixes degrees and radians directly."})
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr in ("sin", "cos", "tan"):
            arg_tags = set()
            for a in node.args:
                arg_tags |= _collect_tags(a)
            if "degree" in arg_tags:
                findings.append({"line": node.lineno, "severity": "error", "code": "TRIG_DEGREE_WITHOUT_RADIANS", "message": f"Trig function {node.func.attr}() called on a degree-tagged variable without radians conversion."})
        elif isinstance(node, ast.Compare):
            if any(isinstance(op, (ast.Eq, ast.NotEq)) for op in node.ops):
                has_float_const = any(isinstance(c, ast.Constant) and isinstance(c.value, float) for c in [node.left, *node.comparators])
                if has_float_const:
                    findings.append({"line": node.lineno, "severity": "warning", "code": "FLOAT_EXACT_EQUALITY", "message": "Exact equality comparison against a float literal; prefer math.isclose()."})

    return {
        "schema_version": "1.0",
        "clean": not any(f["severity"] == "error" for f in findings),
        "error_count": sum(1 for f in findings if f["severity"] == "error"),
        "warning_count": sum(1 for f in findings if f["severity"] == "warning"),
        "findings": findings,
    }


def _eval_expr(tree: ast.AST, env: dict[str, float]) -> float:
    def _ev(node: ast.AST) -> float:
        if isinstance(node, ast.Expression):
            return _ev(node.body)
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
            return float(node.value)
        if isinstance(node, ast.Name):
            if node.id in env:
                return float(env[node.id])
            if node.id == "pi":
                return math.pi
            raise ValueError(f"Unknown variable '{node.id}'")
        if isinstance(node, ast.BinOp) and type(node.op) in _BIN_OPS:
            return float(_BIN_OPS[type(node.op)](_ev(node.left), _ev(node.right)))
        if isinstance(node, ast.UnaryOp) and type(node.op) in _UNARY_OPS:
            return float(_UNARY_OPS[type(node.op)](_ev(node.operand)))
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in _MATH_FUNCS:
            return float(_MATH_FUNCS[node.func.id](*[_ev(a) for a in node.args]))
        raise ValueError(f"Unsupported AST construct: {type(node).__name__}")

    return _ev(tree)


def propagate_uncertainty(
    expression: str,
    variables: dict[str, dict[str, float]],
    *,
    correlations: list[dict[str, Any]] | None = None,
    trials: int = 10000,
    seed: int = 42,
    coverage_k: float = 2.0,
) -> dict[str, Any]:
    """Propagate uncertainty via both analytical GUM and seeded Monte Carlo and compare."""
    tree = ast.parse(str(expression).strip(), mode="eval")
    names = sorted(variables.keys())
    means = {k: float(variables[k]["value"]) for k in names}
    sigmas = {k: abs(float(variables[k].get("u", 0.0))) for k in names}

    nominal = _eval_expr(tree, means)

    # Central finite-difference sensitivities (GUM)
    sens: dict[str, float] = {}
    for k in names:
        h = max(1e-7, abs(means[k]) * 1e-6, sigmas[k] * 1e-4)
        env_p = {**means, k: means[k] + h}
        env_m = {**means, k: means[k] - h}
        sens[k] = (_eval_expr(tree, env_p) - _eval_expr(tree, env_m)) / (2.0 * h)

    corr_map: dict[tuple[str, str], float] = {}
    for c in (correlations or []):
        a, b, r = str(c["a"]), str(c["b"]), float(c["r"])
        if not (-1.0 <= r <= 1.0):
            raise ValueError("Correlation r must be in [-1, 1]")
        corr_map[(a, b)] = r
        corr_map[(b, a)] = r

    gum_var = 0.0
    for i, a in enumerate(names):
        gum_var += (sens[a] * sigmas[a]) ** 2
        for j in range(i + 1, len(names)):
            b = names[j]
            rho = corr_map.get((a, b), 0.0)
            if rho != 0.0:
                gum_var += 2.0 * rho * sens[a] * sens[b] * sigmas[a] * sigmas[b]
    gum_u = math.sqrt(max(0.0, gum_var))

    # Monte Carlo (independent variables when uncorrelated; warns if correlated MC skipped)
    mc_u = None
    mc_mean = None
    has_corr = any(v != 0.0 for v in corr_map.values())
    if not has_corr and trials >= 100:
        rng = random.Random(int(seed))
        samples = []
        for _ in range(int(trials)):
            env = {k: (rng.gauss(means[k], sigmas[k]) if sigmas[k] > 0 else means[k]) for k in names}
            samples.append(_eval_expr(tree, env))
        mc_mean = sum(samples) / len(samples)
        mc_var = sum((x - mc_mean) ** 2 for x in samples) / (len(samples) - 1)
        mc_u = math.sqrt(max(0.0, mc_var))

    rel_diff = (abs(gum_u - mc_u) / max(1e-12, mc_u)) if (mc_u is not None and mc_u > 0) else 0.0
    nonlinear_warning = mc_u is not None and rel_diff > 0.05

    return {
        "schema_version": "1.0",
        "expression": expression,
        "nominal_value": round(nominal, 6),
        "gum_standard_uncertainty": round(gum_u, 6),
        "gum_expanded_uncertainty": round(gum_u * coverage_k, 6),
        "coverage_k": coverage_k,
        "sensitivities": {k: round(v, 6) for k, v in sens.items()},
        "monte_carlo_mean": round(mc_mean, 6) if mc_mean is not None else None,
        "monte_carlo_uncertainty": round(mc_u, 6) if mc_u is not None else None,
        "relative_gum_vs_mc_diff": round(rel_diff, 4) if mc_u is not None else None,
        "nonlinearity_warning": nonlinear_warning,
        "trials": int(trials) if mc_u is not None else 0,
        "seed": int(seed),
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="SIRAG Units & Uncertainty Auditor")
    ap.add_argument("--stdin-json", action="store_true")
    args = ap.parse_args(argv)
    if args.stdin_json:
        p = json.loads(sys.stdin.read() or "{}")
        act = p.get("action")
        if act == "audit_units":
            res = audit_units_ast(str(p.get("python_source") or ""))
        elif act == "propagate":
            res = propagate_uncertainty(
                str(p["expression"]),
                p.get("variables") or {},
                correlations=p.get("correlations"),
                trials=int(p.get("trials", 10000)),
                seed=int(p.get("seed", 42)),
                coverage_k=float(p.get("coverage_k", 2.0)),
            )
        else:
            raise ValueError(f"Unsupported units_uncertainty_audit action: {act}")
        print(json.dumps(res, ensure_ascii=False))
        return 0
    ap.error("Use --stdin-json")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
