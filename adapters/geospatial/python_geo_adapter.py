# -*- coding: utf-8 -*-
"""
Open-Source Python Geo & Scientific Cartography Adapter (GeoPandas + PyProj + Matplotlib + BiDi/Reshaper).
Generates high-DPI PNG + Vector PDF choropleth/spatial maps cleanly even when Pillow RAQM is absent.
Never alters inputs; verifies metric CRS projection before spatial density/area mapping.
"""
import hashlib
import json
import time
from pathlib import Path
import geopandas as gpd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap, BoundaryNorm
import pandas as pd

try:
    import arabic_reshaper
    from bidi.algorithm import get_display
    HAS_ARABIC_SHAPING = True
except Exception:
    HAS_ARABIC_SHAPING = False

def shape_text(text: str, lang: str = "ar") -> str:
    s = str(text or "")
    if lang == "ar" and HAS_ARABIC_SHAPING and any("\u0600" <= ch <= "\u06ff" for ch in s):
        return get_display(arabic_reshaper.reshape(s))
    return s

def _sha256(p: Path):
    if not p or not p.is_file():
        return None
    h = hashlib.sha256()
    with p.open("rb") as f:
        for c in iter(lambda: f.read(65536), b""):
            h.update(c)
    return h.hexdigest()

def render_choropleth_matplotlib(step_id: str, source_path: str, spec: dict, png_out: str, pdf_out: str = None) -> dict:
    t0 = time.time()
    src = Path(source_path).resolve(strict=True)
    png_p = Path(png_out)
    png_p.parent.mkdir(parents=True, exist_ok=True)
    if png_p.exists():
        raise ValueError(f"Refusing to overwrite existing map output: {png_p}")

    if spec.get("value_kind") not in ("rate", "density", "percentage") or not spec.get("normalization"):
        raise ValueError("Choropleth requires normalized rate, density, or percentage + explicit normalization denominator")

    g = gpd.read_file(src, layer=spec.get("layer"))
    if g.empty:
        raise ValueError("Input layer is empty")
    if g.crs is None or not g.crs.is_projected:
        raise ValueError(f"Metric projected equal-area/UTM CRS required for choropleth map; found CRS={g.crs}")

    field = spec["field"]
    breaks = [float(b) for b in spec["breaks"]]
    palette = spec["colors"]
    lang = spec.get("language", "ar")
    if len(palette) != len(breaks) - 1:
        raise ValueError("palette length must equal len(breaks) - 1")

    fig, ax = plt.subplots(1, 1, figsize=(10.5, 7.2), dpi=300)
    cmap = ListedColormap(palette)
    norm = BoundaryNorm(breaks, cmap.N)

    nodata_mask = g[field].isna()
    if nodata_mask.any():
        g[nodata_mask].plot(ax=ax, color="#BDBDBD", edgecolor="#475569", linewidth=0.6, hatch="///")
    valid = g[~nodata_mask]
    if not valid.empty:
        valid.plot(column=field, ax=ax, cmap=cmap, norm=norm, edgecolor="#1E293B", linewidth=0.6, legend=False)

    # Discrete legend patches
    from matplotlib.patches import Patch
    handles = [Patch(facecolor=palette[i], edgecolor="#1E293B", label=f"[{breaks[i]:g} – {breaks[i+1]:g}]") for i in range(len(palette))]
    if nodata_mask.any():
        handles.append(Patch(facecolor="#BDBDBD", edgecolor="#475569", hatch="///", label=shape_text("لا بيانات", lang) if lang == "ar" else "NoData"))
    ax.legend(handles=handles, title=shape_text(spec.get("units", ""), lang), loc="lower left" if lang == "ar" else "lower right", frameon=True, fontsize=8.5, title_fontsize=9)

    ax.set_title(shape_text(spec["title"], lang), fontsize=13, fontweight="bold", pad=12)
    ax.set_xlabel(f"CRS: {g.crs.to_string()} | {shape_text(spec.get('source', ''), lang)}", fontsize=8.5)
    ax.tick_params(labelsize=7.5)
    ax.grid(True, linestyle=":", linewidth=0.4, alpha=0.5)

    # Grid-north arrow indicator (justified strictly for metric local/regional projected frame)
    ax.annotate("N ↑", xy=(0.96, 0.94), xycoords="axes fraction", fontsize=11, fontweight="bold", ha="center")

    fig.tight_layout()
    fig.savefig(png_p, dpi=300, bbox_inches="tight")
    outs = [{"path": str(png_p), "sha256": _sha256(png_p)}]

    if pdf_out:
        pdf_p = Path(pdf_out)
        if pdf_p.exists():
            raise ValueError(f"Refusing to overwrite existing PDF output: {pdf_p}")
        fig.savefig(pdf_p, bbox_inches="tight")
        outs.append({"path": str(pdf_p), "sha256": _sha256(pdf_p)})
    plt.close(fig)

    return {
        "step_id": step_id,
        "engine": "python_geo",
        "engine_version": f"geopandas {gpd.__version__} + matplotlib {matplotlib.__version__}",
        "command_or_api": "python_geo_adapter.render_choropleth_matplotlib",
        "parameters": {"field": field, "breaks": breaks, "value_kind": spec["value_kind"], "dpi": 300},
        "inputs": [{"path": str(src), "sha256": _sha256(src)}],
        "outputs": outs,
        "elapsed_ms": round((time.time() - t0) * 1000.0, 2),
        "status": "PASS",
        "arabic_shaping_active": HAS_ARABIC_SHAPING and lang == "ar",
        "notes": f"Rendered {len(g)} projected features ({g.crs.to_string()}) cleanly without Pillow RAQM dependency."
    }
