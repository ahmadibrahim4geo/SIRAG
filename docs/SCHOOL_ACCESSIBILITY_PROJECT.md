# Local school accessibility / إتاحة المدارس

Master plan §11.3, §17 and scenario T28/T29: this optional workflow uses the existing native directed network solver. Supply a local GeoPackage with explicit topology (nodes/edges/villages/schools; see NATIVE_EXTENSIONS.md). No remote requests or automatic snapping. Distances are projected grid metres; no travel time or capacity inference.

```json
{"authorized":true,"network_policy":"DENY","data_policy":"LOCAL_ONLY","contains_personal_data":false,"source_id":"SYNTHETIC","source_description":"Known-answer example","synthetic":true}
```

```sh
python scripts/school_project.py config.json network.gpkg "new private output"
python -m unittest discover -s tests -p 'test_school_project.py' -v
```

Outputs: editable GeoPackage (village-access points, actual route geometries where nonzero), CSV (one row per tied facility or unreachable village), SVG draft using the supplied geometries, method and results JSON, SHA-256 delivery manifest. IDs must be safe alphanumeric identifiers. Source and existing output are protected. No raw source copies or external publishing. The optional integration fixture uses a bridge, nearer direct school, two tied network schools and an isolated village; reruns numeric results and SVG. Native font/layout, real regional study, network quality, target-host behavior and scientific certification remain separate gates. No claim of live school data.
