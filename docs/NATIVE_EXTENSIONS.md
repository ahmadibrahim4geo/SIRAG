# Native extensions — tested on synthetic local files

No automatic installation; use a separate environment with only the packages needed. Explicit paths are required. The output is a draft, not scientific validation. See [fixture evidence](../reports/native-extension-evidence.json).

| Tool | Invocation | Supported operation / important limits |
|---|---|---|
| Document extraction | `python scripts/research_io.py manuscript.pdf --max-pages 20` | Local PDF text, DOCX body and tables, XLSX cells and literal formulas, UTF-8 text; page/row/character caps. No OCR or live citation extraction. |
| Native revision markup | `python scripts/word_revisions.py manuscript.docx` | List eligible run indices; report only. |
| Tracked edits | `python scripts/word_revisions.py manuscript.docx --target revised.docx --edits edits.json --category spelling` | Edits array contains index, original, replacement, category. Real w:ins/w:del; Word UI acceptance still untested; complex runs/fields/comments not supported. |
| Terrain slope | `python scripts/terrain_native.py slope slope.tif dem.tif --vertical-metres` | Horn degrees; edges/NoData remain missing. North-up projected metre grid and explicit vertical metres. |
| Flow | `python scripts/terrain_native.py flow flow.tif dem.tif --vertical-metres` | Strict descending D8 contributing cells including self. Sinks/flats not filled; not discharge or flood prediction. |
| Weighted overlay | `python scripts/terrain_native.py overlay result.tif a.tif b.tif --weights 0.4 0.6` | Already aligned normalized criteria; weights nonnegative and sum 1; NoData propagates. |
| Directed road network | `python scripts/network_native.py roads.gpkg result.json` | Four layers: nodes(node_id), edges(from_id,to_id,direction), villages(id,node_id), schools(id,node_id); edges direction both/forward/reverse. Explicit topology in projected metres; ties retained, unreachable flagged; no inferred speed or snapping. |
| Arabic choropleth | `python scripts/map_native.py areas.gpkg map.png spec.json /path/to/licensed-font.ttf --layer areas` | Projected metre polygons with normalized values, explicit class breaks, glyph coverage, grid scale and CRS. Arabic requires Pillow RAQM and a font with required Arabic and Latin glyphs. PNG draft at 300 dpi; no font included. |

## Map specification example (synthetic)

```json
{
  "title": "خريطة اختبار الكثافة السكانية",
  "source": "بيانات اصطناعية للاختبار فقط",
  "units": "نسمة لكل كيلومتر مربع",
  "normalization": "السكان / المساحة",
  "field": "density",
  "value_kind": "density",
  "language": "ar",
  "breaks": [
    0,
    20,
    50
  ],
  "colors": [
    "#C6DBEF",
    "#2171B5"
  ]
}
```

## Re-run

```sh
python -m unittest discover -s tests -p 'test_native_extensions.py' -v
python -m unittest discover -s tests -p 'test_network_native.py' -v
python -m unittest discover -s tests -p 'test_map_native.py' -v
```

Set SIRAG_TEST_ARABIC_FONT to a local licensed font with Arabic and Latin coverage if the default DejaVu Sans path is not available. Missing optional dependencies cause tests to skip, not pass. No actual user research data was used.
