# Point distance, spatial weights and fuzzy overlay / المسافات والأوزان والتراكب الضبابي

These five optional CLI operations are bounded numerical components, not a full GIS workflow. Invoke with `node scripts/sirag.mjs <operation> input.json`. Input must be authorized; no network access or data modification occurs.

| Operation | JSON parameters | Output and boundary |
|---|---|---|
| planarDistance | a, b: [x,y]; options: {metricCrsConfirmed:true} | Euclidean distance in metres; no ellipsoidal/network distance |
| nearestNeighbors | points, options as above | Observed nearest distances, ties, coincident points, mean; no CSR test |
| distanceBand | points, options: {metricCrsConfirmed:true,threshold_m:positive,standardization:"binary" or "row",includeSelf:boolean} | dense weights and island indices; at most 1000 points |
| giStar | values, weights | analytical standardized Gi* score with explicit positive diagonal; undefined variance yields null; no p-values/FDR or significance labels |
| fuzzyOverlay | values, operator: and/or/product/sum/gamma, gamma when required | calibrated memberships only; null propagates; no raster alignment or membership fitting |

Planar metric precondition is caller confirmation, not actual CRS validation. Record source CRS and distortion; reject unknown CRS. For Gi*, choose justified weights and sensitivity checks; no inference without appropriate statistical validation. For fuzzy overlay, document membership transformations and justification independently. Fuzzy sum = 1−product(1−membership); gamma = sum^gamma × product^(1−gamma). Endpoint cases use product or sum explicitly.

مثال: عند تحليل المدارس، لا يجوز استخدام المسافة الإقليدية بدل مسافة الطريق دون التصريح بذلك. وعند تحديد البؤر الساخنة، الدرجة المعيارية وحدها ليست دليلًا على الدلالة الإحصائية. وفي التراكب الضبابي لا يختار سراج قيم الانتماء أو جاما اعتباطيًا.

## Operational references (not full-text scientific review)
- https://pysal.org/libpysal/stable/generated/libpysal.weights.DistanceBand.html
- https://doc.esri.com/en/arcgis-pro/latest/tool-reference/spatial-statistics/h-how-hot-spot-analysis-getis-ord-gi-spatial-stati.html
- https://desktop.arcgis.com/en/arcmap/10.5/tools/spatial-analyst-toolbox/how-fuzzy-overlay-works.htm (archived explanation)
- https://doc.esri.com/en/arcgis-pro/latest/tool-reference/spatial-analyst/fuzzy-overlay.html

Known-answer tests: `node --test tests/spatial_weights_extensions.test.mjs`. This batch executed the exact function/test bodies in V8; native Node and end-to-end GIS not run in this session.
