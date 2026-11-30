# Local research project delivery

`python scripts/research_project.py config.json observations.csv /authorized/private/project`

This optional full-project mode requires a newly named directory outside a Git checkout. It follows the 17-folder structure of plan §23. The source CSV stays unchanged and is not copied; the tool computes unweighted descriptive statistics for a declared numeric field, counts missing observations, creates a summary table, SVG chart, a results draft, source and claim records, method notes and a checksummed delivery manifest. It does not perform a literature review, generate a geographic map or invent missing results.

Use explicitly authorized, non-personal local data. Do not put secrets in config. The config fields are user declarations, not independent source or rights verification.

Example configuration:
```json
{
  "mode": "full-project",
  "authorized": true,
  "network_policy": "DENY",
  "data_policy": "LOCAL_ONLY",
  "contains_personal_data": false,
  "question": "Describe the supplied synthetic rainfall observations",
  "source_id": "synthetic-fixture",
  "producer": "Synthetic test",
  "period": "Synthetic year",
  "geography": "Synthetic region",
  "units": "mm",
  "value_field": "value",
  "source_description": "Artificial test observations only"
}
```

Repeat the local fixture test: `python -m unittest discover -s tests -p 'test_research_project.py' -v`. Evidence: [research-project-evidence](../reports/research-project-evidence.json). The manifest contains 11 derived artifacts in this bounded test and excludes its own hash. This is not a completed scientific thesis.
