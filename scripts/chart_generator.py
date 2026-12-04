# -*- coding: utf-8 -*-
"""
Publication Scientific Chart Generator (SIRAG V4.1 Phase 22.2 / GRI-07.1).
Supports line trends, horizontal Cleveland ranked bars (zero-baseline enforced),
scatter+regression plots, and validation confusion matrix heatmaps.
Outputs 300-DPI PNG + PDF + source CSV with Okabe-Ito colorblind-safe colors & Arabic RTL shaping.
"""
import csv
import hashlib
import json
import time
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from adapters.geospatial.python_geo_adapter import shape_text, _sha256

OKABE_ITO = ["#0072B2", "#D55E00", "#009E73", "#CC79A7", "#E69F00", "#56B4E9", "#000000"]

def generate_scientific_chart(step_id: str, chart_spec: dict, png_out: str, pdf_out: str = None, csv_out: str = None) -> dict:
    t0 = time.time()
    ctype = chart_spec["chart_type"]
    lang = chart_spec.get("language", "ar")
    png_p = Path(png_out)
    png_p.parent.mkdir(parents=True, exist_ok=True)
    if png_p.exists():
        raise ValueError(f"Refusing overwrite of {png_p}")

    fig, ax = plt.subplots(figsize=(8.2, 5.2), dpi=300)
    data = chart_spec["data"]

    if ctype == "line":
        x = data["x"]
        for i, series in enumerate(data["series"]):
            y = np.array([np.nan if v is None else float(v) for v in series["values"]], dtype=float)
            ls = "--" if series.get("is_projection") else "-"
            ax.plot(x, y, marker="o", markersize=4, linewidth=1.8, linestyle=ls, color=OKABE_ITO[i % len(OKABE_ITO)], label=shape_text(series["label"], lang))
        ax.legend(frameon=True, fontsize=9)

    elif ctype == "bar_horizontal":
        labels = [shape_text(lbl, lang) for lbl in data["labels"]]
        vals = [float(v) for v in data["values"]]
        y_pos = np.arange(len(labels))
        ax.barh(y_pos, vals, color=OKABE_ITO[0], edgecolor="#1E293B", height=0.62)
        ax.set_yticks(y_pos)
        ax.set_yticklabels(labels, fontsize=9)
        ax.set_xlim(left=0)  # Mandatory zero baseline per GRI-07.1!

    elif ctype == "scatter":
        xv = np.array(data["x"], dtype=float)
        yv = np.array(data["y"], dtype=float)
        ax.scatter(xv, yv, color=OKABE_ITO[0], alpha=0.85, edgecolors="#1E293B")
        if len(xv) >= 3:
            m, b = np.polyfit(xv, yv, 1)
            xr = np.linspace(xv.min(), xv.max(), 50)
            ax.plot(xr, m * xr + b, color=OKABE_ITO[1], linewidth=1.8, linestyle="--", label=f"y = {m:.3f}x + {b:.3f} (n={len(xv)})")
            ax.legend(frameon=True, fontsize=9)

    elif ctype == "confusion_matrix":
        mat = np.array(data["matrix"], dtype=float)
        classes = [shape_text(c, lang) for c in data["classes"]]
        im = ax.imshow(mat, cmap="Blues")
        fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
        ax.set_xticks(np.arange(len(classes))); ax.set_yticks(np.arange(len(classes)))
        ax.set_xticklabels(classes, fontsize=8.5); ax.set_yticklabels(classes, fontsize=8.5)
        for r in range(mat.shape[0]):
            for c in range(mat.shape[1]):
                ax.text(c, r, f"{mat[r, c]:g}", ha="center", va="center", color="white" if mat[r, c] > mat.max() * 0.55 else "#0F172A", fontsize=9)
    else:
        raise ValueError(f"Unsupported scientific chart_type: {ctype}")

    ax.set_title(shape_text(chart_spec["title"], lang), fontsize=12.5, fontweight="bold", pad=10)
    ax.set_xlabel(shape_text(chart_spec.get("x_label", ""), lang), fontsize=9.5)
    ax.set_ylabel(shape_text(chart_spec.get("y_label", ""), lang), fontsize=9.5)
    ax.grid(True, linestyle=":", alpha=0.45)
    fig.text(0.5, 0.01, shape_text(chart_spec.get("source", ""), lang), ha="center", fontsize=8, color="#475569")
    fig.tight_layout(rect=[0, 0.03, 1, 1])

    fig.savefig(png_p, dpi=300, bbox_inches="tight")
    outs = [{"path": str(png_p), "sha256": _sha256(png_p)}]
    if pdf_out:
        pdf_p = Path(pdf_out)
        fig.savefig(pdf_p, bbox_inches="tight")
        outs.append({"path": str(pdf_p), "sha256": _sha256(pdf_p)})
    plt.close(fig)

    if csv_out:
        csv_p = Path(csv_out)
        csv_p.parent.mkdir(parents=True, exist_ok=True)
        with csv_p.open("w", encoding="utf-8", newline="") as f:
            w = csv.writer(f)
            w.writerow(["chart_id", chart_spec.get("chart_id", step_id), "data_json"])
            w.writerow([ctype, chart_spec["title"], json.dumps(data, ensure_ascii=False)])
        outs.append({"path": str(csv_p), "sha256": _sha256(csv_p)})

    return {
        "step_id": step_id,
        "engine": "python_geo",
        "engine_version": f"matplotlib {matplotlib.__version__}",
        "command_or_api": "chart_generator.generate_scientific_chart",
        "parameters": {"chart_type": ctype, "dpi": 300},
        "inputs": [],
        "outputs": outs,
        "elapsed_ms": round((time.time() - t0) * 1000.0, 2),
        "status": "PASS",
        "notes": "Generated 300-DPI colorblind-safe chart with paired source table."
    }
