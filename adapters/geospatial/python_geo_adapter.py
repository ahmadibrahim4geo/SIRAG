# -*- coding: utf-8 -*-
"""
Open-Source Python Geo & Scientific Cartography Adapter (GeoPandas + PyProj + Matplotlib + BiDi/Reshaper).
Generates high-DPI PNG + Vector PDF choropleth/spatial maps cleanly even when Pillow RAQM is absent.
Never alters inputs; verifies metric CRS projection before spatial density/area mapping.
"""
import hashlib
import math
import time
from pathlib import Path
import geopandas as gpd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import ft2font
from matplotlib.colors import ListedColormap, BoundaryNorm
import numpy as np
import pandas as pd

NATIVE_TEXT_LAYOUT = bool(getattr(ft2font, "__libraqm_version__", None))
LEGACY_ARABIC_SHAPING = False
if not NATIVE_TEXT_LAYOUT:
    try:
        import arabic_reshaper
        from bidi.algorithm import get_display
        LEGACY_ARABIC_SHAPING = True
    except ImportError:
        pass
HAS_ARABIC_SHAPING = NATIVE_TEXT_LAYOUT or LEGACY_ARABIC_SHAPING

def shape_text(text: str, lang: str = "ar") -> str:
    s = str(text or "")
    if NATIVE_TEXT_LAYOUT:
        return s
    if lang == "ar" and any("\u0600" <= ch <= "\u06ff" for ch in s):
        if not LEGACY_ARABIC_SHAPING:
            raise ValueError("Arabic text layout requires Matplotlib with libraqm or the legacy shaping dependencies")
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
    pdf_p = Path(pdf_out) if pdf_out else None
    for output in (png_p, pdf_p):
        if output is not None and (output.exists() or output.is_symlink()):
            raise ValueError(f"Refusing to overwrite existing map output: {output}")
    if pdf_p is not None and pdf_p.resolve() == png_p.resolve():
        raise ValueError("Separate PNG and PDF paths required")

    if spec.get("value_kind") not in ("rate", "density", "percentage") or not spec.get("normalization"):
        raise ValueError("Choropleth requires normalized rate, density, or percentage + explicit normalization denominator")

    g = gpd.read_file(src, layer=spec.get("layer"))
    if g.empty:
        raise ValueError("Input layer is empty")
    if g.crs is None or not g.crs.is_projected or len(g.crs.axis_info) < 2 or any(
        not math.isclose(axis.unit_conversion_factor, 1.0, abs_tol=1e-10) for axis in g.crs.axis_info[:2]
    ):
        raise ValueError(f"Projected metre axes required for this renderer; found CRS={g.crs}")
    if not g.geom_type.isin(["Polygon", "MultiPolygon"]).all() or g.geometry.is_empty.any() or not g.geometry.is_valid.all():
        raise ValueError("Valid polygon geometry required")

    field = spec["field"]
    breaks = [float(b) for b in spec["breaks"]]
    palette = spec["colors"]
    lang = spec.get("language", "ar")
    if any(not str(spec.get(key, "")).strip() for key in ("title", "source", "units")):
        raise ValueError("Explicit map title, source and units required")
    title = shape_text(spec["title"], lang)
    units = shape_text(spec["units"], lang)
    source_label = shape_text(f"CRS: {g.crs.to_string()} | {spec['source']}", lang)
    if field not in g or len(breaks) < 2 or not all(math.isfinite(b) for b in breaks) or any(
        left >= right for left, right in zip(breaks, breaks[1:])
    ) or len(palette) != len(breaks) - 1:
        raise ValueError("Existing map field, strictly increasing finite class breaks and matching colors required")
    values = pd.to_numeric(g[field], errors="raise")
    nodata_mask = values.isna()
    observed = values[~nodata_mask].to_numpy(dtype=float)
    if not np.isfinite(observed).all() or (observed < breaks[0]).any() or (observed > breaks[-1]).any():
        raise ValueError("Values outside the explicit classification bounds")
    bins = np.searchsorted(breaks[1:-1], observed, side="right")
    counts = np.bincount(bins, minlength=len(palette)).tolist()

    fig, ax = plt.subplots(1, 1, figsize=(10.5, 7.2), dpi=300)
    cmap = ListedColormap(palette)
    norm = BoundaryNorm(breaks, cmap.N, clip=True)

    if nodata_mask.any():
        g[nodata_mask].plot(ax=ax, color="#BDBDBD", edgecolor="#475569", linewidth=0.6, hatch="///")
    valid = g[~nodata_mask].copy()
    if not valid.empty:
        valid[field] = observed
        valid.plot(column=field, ax=ax, cmap=cmap, norm=norm, edgecolor="#1E293B", linewidth=0.6, legend=False)

    # Discrete legend patches
    from matplotlib.patches import Patch
    handles = [Patch(facecolor=palette[i], edgecolor="#1E293B",
                     label=f"[{breaks[i]:g}, {breaks[i+1]:g}" + ("]" if i == len(palette) - 1 else ")"))
               for i in range(len(palette))]
    if nodata_mask.any():
        handles.append(Patch(facecolor="#BDBDBD", edgecolor="#475569", hatch="///", label=shape_text("لا بيانات", lang) if lang == "ar" else "NoData"))
    ax.legend(handles=handles, title=units, loc="lower left" if lang == "ar" else "lower right", frameon=True, fontsize=8.5, title_fontsize=9)

    ax.set_title(title, fontsize=13, fontweight="bold", pad=12)
    ax.set_xlabel(source_label, fontsize=8.5)
    ax.tick_params(labelsize=7.5)
    ax.grid(True, linestyle=":", linewidth=0.4, alpha=0.5)

    # Grid-north arrow indicator (justified strictly for metric local/regional projected frame)
    ax.annotate("Grid N ↑", xy=(0.94, 0.94), xycoords="axes fraction", fontsize=10, fontweight="bold", ha="center")

    outs = []
    try:
        fig.tight_layout()
        for output, file_format in ((png_p, "png"), (pdf_p, "pdf")):
            if output is None:
                continue
            output.parent.mkdir(parents=True, exist_ok=True)
            with output.open("xb") as file:
                fig.savefig(file, format=file_format, dpi=300, bbox_inches="tight")
            outs.append({"path": str(output), "sha256": _sha256(output)})
    finally:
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
        "class_counts": counts,
        "nodata_count": int(nodata_mask.sum()),
        "arabic_shaping_active": HAS_ARABIC_SHAPING and lang == "ar",
        "notes": f"Rendered {len(g)} projected features ({g.crs.to_string()}) cleanly without Pillow RAQM dependency."
    }
