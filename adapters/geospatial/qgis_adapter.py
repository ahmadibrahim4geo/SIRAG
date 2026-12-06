# -*- coding: utf-8 -*-
"""
Headless QGIS Desktop & PyQGIS Project/Layout Adapter (SIRAG V4.1 Phase 22.1-22.2).
Produces real editable .qgz projects, .qml styles, and 300-DPI PrintLayout PNG/PDF exports
via installed python-qgis.bat without fabricating outputs when QGIS is missing.
"""
import hashlib
import json
import os
import subprocess
import tempfile
import time
from pathlib import Path
from geospatial_capabilities import find_qgis_python

_QGIS_WORKER_SCRIPT = r"""
import os, sys, json
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from qgis.core import (
    Qgis, QgsApplication, QgsProject, QgsVectorLayer,
    QgsPrintLayout, QgsLayoutItemMap, QgsLayoutItemLabel,
    QgsLayoutPoint, QgsLayoutSize, QgsUnitTypes, QgsLayoutExporter,
    QgsGraduatedSymbolRenderer, QgsRendererRange, QgsFillSymbol,
    QgsClassificationQuantile, QgsClassificationEqualInterval,
    QgsReadWriteContext
)
from qgis.PyQt.QtGui import QColor, QFont

spec = json.load(open(sys.argv[1], "r", encoding="utf-8"))
QgsApplication.setPrefixPath(os.environ.get("QGIS_PREFIX_PATH", ""), True)
app = QgsApplication([], False)
app.initQgis()

try:
    proj = QgsProject.instance()
    proj.clear()
    src = spec["input_path"]
    layer = QgsVectorLayer(src, spec.get("layer_name", "layer"), "ogr")
    if not layer.isValid():
        raise RuntimeError(f"Invalid QGIS vector layer: {src}")

    # Optional graduated choropleth styling
    palette = spec.get("colors", ["#ffffd9", "#41b6c4", "#225ea8", "#081d58"])
    field = spec.get("field")
    if field and layer.fields().indexOf(field) >= 0:
        breaks = spec.get("breaks")
        if breaks and len(breaks) == len(palette) + 1:
            ranges = []
            for i in range(len(palette)):
                sym = QgsFillSymbol.createSimple({"color": palette[i], "outline_color": "#334155", "outline_width": "0.25"})
                ranges.append(QgsRendererRange(float(breaks[i]), float(breaks[i+1]), sym, f"{breaks[i]:g} - {breaks[i+1]:g}"))
            renderer = QgsGraduatedSymbolRenderer(field, ranges)
            layer.setRenderer(renderer)

    proj.addMapLayer(layer)
    if spec.get("qml_out"):
        layer.saveNamedStyle(spec["qml_out"])

    qgz_path = spec.get("qgz_out")
    if qgz_path:
        proj.write(qgz_path)

    exported = {}
    if spec.get("png_out") or spec.get("pdf_out") or spec.get("qpt_out"):
        layout = QgsPrintLayout(proj)
        layout.initializeDefaults()
        layout.setName("SIRAG_Layout")

        map_item = QgsLayoutItemMap(layout)
        map_item.setRect(20, 20, 200, 140)
        map_item.attemptMove(QgsLayoutPoint(15, 28, QgsUnitTypes.LayoutMillimeters))
        map_item.attemptResize(QgsLayoutSize(267, 145, QgsUnitTypes.LayoutMillimeters))
        map_item.setExtent(layer.extent())
        map_item.setFrameEnabled(True)
        layout.addLayoutItem(map_item)

        title = QgsLayoutItemLabel(layout)
        title.setText(spec.get("title", "SIRAG QGIS Map"))
        tf = QFont("Arial", 16); tf.setBold(True)
        title.setFont(tf)
        title.attemptMove(QgsLayoutPoint(15, 8, QgsUnitTypes.LayoutMillimeters))
        title.attemptResize(QgsLayoutSize(267, 14, QgsUnitTypes.LayoutMillimeters))
        layout.addLayoutItem(title)

        foot = QgsLayoutItemLabel(layout)
        foot.setText(f"{spec.get('source', '')} | CRS: {layer.crs().authid()} | {spec.get('units', '')}")
        foot.setFont(QFont("Arial", 9))
        foot.attemptMove(QgsLayoutPoint(15, 180, QgsUnitTypes.LayoutMillimeters))
        foot.attemptResize(QgsLayoutSize(267, 12, QgsUnitTypes.LayoutMillimeters))
        layout.addLayoutItem(foot)

        proj.layoutManager().addLayout(layout)
        exporter = QgsLayoutExporter(layout)

        if spec.get("png_out"):
            img_settings = QgsLayoutExporter.ImageExportSettings()
            img_settings.dpi = int(spec.get("dpi", 300))
            res = exporter.exportToImage(spec["png_out"], img_settings)
            exported["png_status"] = int(res)
        if spec.get("pdf_out"):
            pdf_settings = QgsLayoutExporter.PdfExportSettings()
            res = exporter.exportToPdf(spec["pdf_out"], pdf_settings)
            exported["pdf_status"] = int(res)
        if spec.get("qpt_out"):
            exported["qpt_saved"] = bool(layout.saveAsTemplate(spec["qpt_out"], QgsReadWriteContext()))
        if qgz_path:
            proj.write(qgz_path)

    print(json.dumps({
        "status": "PASS",
        "qgis_version": Qgis.QGIS_VERSION,
        "crs": layer.crs().authid(),
        "feature_count": layer.featureCount(),
        "qgz_out": qgz_path,
        "exported": exported
    }, ensure_ascii=True))
finally:
    app.exitQgis()
"""

def _sha256(p: Path):
    if not p or not p.is_file():
        return None
    h = hashlib.sha256()
    with p.open("rb") as f:
        for c in iter(lambda: f.read(65536), b""):
            h.update(c)
    return h.hexdigest()

def execute_qgis_project_and_export(step_id: str, spec: dict, timeout: int = 60) -> dict:
    qpy = find_qgis_python()
    if not qpy or not Path(qpy).name.lower().startswith("python-qgis"):
        return {
            "step_id": step_id, "engine": "qgis", "engine_version": "unknown",
            "command_or_api": "PyQGIS QgsPrintLayout", "inputs": [], "outputs": [],
            "status": "NOT_RUN", "notes": "Headless python-qgis launcher not found on host."
        }

    t0 = time.time()
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as jsf:
        json.dump(spec, jsf, ensure_ascii=False)
        spec_path = Path(jsf.name)
    with tempfile.NamedTemporaryFile("w", suffix=".py", delete=False, encoding="utf-8") as pyf:
        pyf.write(_QGIS_WORKER_SCRIPT)
        script_path = Path(pyf.name)

    try:
        env = dict(os.environ, QT_QPA_PLATFORM="offscreen")
        run = subprocess.run([str(qpy), str(script_path), str(spec_path)], capture_output=True, text=True, env=env, timeout=timeout, check=False)
        elapsed_ms = round((time.time() - t0) * 1000.0, 2)
        if run.returncode != 0 or not run.stdout.strip():
            return {
                "step_id": step_id, "engine": "qgis", "engine_version": "qgis",
                "command_or_api": f"{Path(qpy).name} QgsPrintLayout",
                "inputs": [{"path": spec.get("input_path", ""), "sha256": _sha256(Path(spec["input_path"]))}],
                "outputs": [], "elapsed_ms": elapsed_ms, "status": "FAIL",
                "notes": (run.stderr or run.stdout or f"exit {run.returncode}")[:500]
            }
        data = json.loads(run.stdout.splitlines()[-1])
        outs = []
        for k in ("qgz_out", "qml_out", "qpt_out", "png_out", "pdf_out"):
            if spec.get(k) and Path(spec[k]).is_file():
                outs.append({"path": str(spec[k]), "sha256": _sha256(Path(spec[k]))})
        return {
            "step_id": step_id, "engine": "qgis", "engine_version": data.get("qgis_version", "qgis"),
            "command_or_api": "QgsProject + QgsPrintLayout + QgsLayoutExporter",
            "parameters": {"dpi": spec.get("dpi", 300), "field": spec.get("field")},
            "inputs": [{"path": spec["input_path"], "sha256": _sha256(Path(spec["input_path"]))}],
            "outputs": outs, "elapsed_ms": elapsed_ms, "status": "PASS",
            "result_detail": data,
            "notes": f"QGIS {data.get('qgis_version')} offline layout + project export."
        }
    finally:
        spec_path.unlink(missing_ok=True)
        script_path.unlink(missing_ok=True)
