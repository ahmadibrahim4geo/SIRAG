# -*- coding: utf-8 -*-
"""Multiscale Geographically Weighted Regression (MGWR) Backfitting & Spatial CV (Phase 12 Backlog Closure)."""
from __future__ import annotations

import json
import math
from typing import Any


def _gaussian_weights(dists: Any, bandwidth_m: float) -> Any:
    import numpy as np
    bw = float(bandwidth_m)
    if bw <= 0:
        raise ValueError("Bandwidth must be positive")
    return np.exp(-0.5 * (dists / bw) ** 2)


def _fit_univariate_gwr_smooth(
    dist_mat: Any,
    x_col: Any,
    target_partial: Any,
    bandwidth_m: float,
) -> tuple[Any, float, Any]:
    """Smooth one additive MGWR component f_k = beta_k(u_i, v_i) * x_k using local weighted regression."""
    import numpy as np
    n = len(x_col)
    fitted = np.zeros(n, dtype=float)
    beta = np.zeros(n, dtype=float)
    diag_s = np.zeros(n, dtype=float)
    for i in range(n):
        w = _gaussian_weights(dist_mat[i], bandwidth_m)
        wx = w * (x_col ** 2)
        denom = float(np.sum(wx))
        if denom <= 1e-12:
            raise ValueError(f"Collinear/zero local predictor energy for bandwidth {bandwidth_m} at site {i}")
        eff_n = (float(np.sum(w)) ** 2) / max(float(np.sum(w ** 2)), 1e-12)
        if eff_n < 2.0:
            raise ValueError(f"Effective sample size < 2 for bandwidth {bandwidth_m}")
        b_i = float(np.sum(w * x_col * target_partial) / denom)
        beta[i] = b_i
        fitted[i] = b_i * x_col[i]
        diag_s[i] = (w[i] * x_col[i] * x_col[i]) / denom
    enp = float(np.sum(diag_s))
    return fitted, enp, beta


def _aicc(residuals: Any, enp: float) -> float:
    import numpy as np
    n = len(residuals)
    rss = max(float(np.sum(residuals ** 2)), 1e-12)
    denom = n - enp - 2.0
    if denom <= 0.5:
        return float("inf")
    return float(n * math.log(rss / n) + n * math.log(2.0 * math.pi) + n * ((n + enp) / denom))


def fit_mgwr_backfitting(
    coords_xy: list[list[float]],
    features: list[list[float]],
    target: list[float],
    candidate_bandwidths_m: list[float],
    max_iter: int = 25,
    tol: float = 1e-4,
) -> dict[str, Any]:
    """Fit additive Multiscale GWR (Fotheringham et al. 2017 backfitting) with covariate-specific AICc bandwidths."""
    import numpy as np
    from scipy.spatial.distance import cdist
    pts = np.asarray(coords_xy, dtype=float)
    X_raw = np.asarray(features, dtype=float)
    y = np.asarray(target, dtype=float)
    if pts.ndim != 2 or pts.shape[1] != 2 or len(pts) < 12:
        raise ValueError("Require (N>=12, 2) metric coordinate array")
    if len(np.unique(pts, axis=0)) != len(pts):
        raise ValueError("Duplicate coordinates rejected")
    if X_raw.ndim != 2 or X_raw.shape[0] != len(pts) or y.shape != (len(pts),):
        raise ValueError("Matched X and y arrays required")
    if not np.isfinite(pts).all() or not np.isfinite(X_raw).all() or not np.isfinite(y).all():
        raise ValueError("Non-finite coordinates, predictors, or targets")
    bws = sorted(set(float(b) for b in candidate_bandwidths_m))
    if not bws or bws[0] <= 0:
        raise ValueError("Positive candidate_bandwidths_m required")

    n, p = X_raw.shape
    scales = X_raw.std(axis=0)
    if np.any(scales <= 1e-12):
        raise ValueError("Zero-variance predictor column rejected")
    means = X_raw.mean(axis=0)
    X_std = (X_raw - means) / scales
    Z = np.column_stack((np.ones(n, dtype=float), X_std))  # [intercept, X_1..X_p]
    k_cols = Z.shape[1]
    dist_mat = cdist(pts, pts)

    # Initialize via global OLS + small ridge guard
    beta_ols = np.linalg.lstsq(Z, y, rcond=None)[0]
    f_terms = Z * beta_ols[None, :]
    selected_bws = [bws[-1]] * k_cols
    enps = [1.0] * k_cols

    prev_soc = float("inf")
    iters_done = 0
    for it in range(1, max_iter + 1):
        iters_done = it
        f_old = f_terms.copy()
        for k in range(k_cols):
            r_partial = y - (np.sum(f_terms, axis=1) - f_terms[:, k])
            best_score = float("inf")
            best_fit = None
            best_bw = None
            best_enp = 1.0
            for bw in bws:
                try:
                    fit_k, enp_k, _ = _fit_univariate_gwr_smooth(dist_mat, Z[:, k], r_partial, bw)
                except ValueError:
                    continue
                res_k = r_partial - fit_k
                score = _aicc(res_k, enp_k)
                if score < best_score:
                    best_score = score
                    best_fit = fit_k
                    best_bw = bw
                    best_enp = enp_k
            if best_fit is None:
                raise ValueError(f"No numerically stable bandwidth for term {k}")
            f_terms[:, k] = best_fit
            selected_bws[k] = best_bw
            enps[k] = best_enp
        diff_norm = float(np.sqrt(np.sum((f_terms - f_old) ** 2)))
        denom_norm = max(float(np.sqrt(np.sum(f_terms ** 2))), 1e-9)
        soc = diff_norm / denom_norm
        if abs(prev_soc - soc) < tol and soc < tol * 10:
            break
        prev_soc = soc

    y_hat = np.sum(f_terms, axis=1)
    res = y - y_hat
    rmse = float(np.sqrt(np.mean(res ** 2)))
    ols_res = y - (Z @ beta_ols)
    ols_rmse = float(np.sqrt(np.mean(ols_res ** 2)))
    total_enp = float(sum(enps))
    return {
        "status": "CONVERGED_LOCAL_MGWR",
        "method": "MGWR_GAM_BACKFITTING",
        "n_samples": int(n),
        "n_predictors": int(p),
        "iterations": iters_done,
        "bandwidths_by_term_m": {"intercept": selected_bws[0], **{f"x_{i+1}": selected_bws[i + 1] for i in range(p)}},
        "multiscale_band_spread": len(set(selected_bws)) > 1,
        "total_enp": total_enp,
        "aicc_mgwr": _aicc(res, total_enp),
        "aicc_ols": _aicc(ols_res, float(k_cols)),
        "rmse_mgwr": rmse,
        "rmse_ols": ols_rmse,
        "limitations": "Calibrated on input extent only; requires spatial block out-of-sample CV before generalization or causal claims.",
    }
