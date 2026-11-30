# Advanced spatial components

`python scripts/advanced_spatial.py OP authorized.json`. The input object keys are the explicit function parameters. Implemented components: ordinary kriging (zero nugget exponential covariance, specified e-folding range/sill); Gaussian fixed-bandwidth local regression; seeded rectangular conditional CSR nearest-neighbor simulation; boundary compactness; radial sampled horizon. The latter two are not complete sprawl or panorama/viewshed workflows. Each returns explicit limitations. No method is accepted scientifically from synthetic fixtures.

Operational references consulted:
- https://pygeostatistics.readthedocs.io/en/latest/basics/kriging.html (ordinary kriging constraint)
- https://mgwr.readthedocs.io/en/master/generated/mgwr.sel_bw.Sel_BW.html (bandwidth distinction, not an implementation equivalence)
- https://cran.auckland.ac.nz/web/packages/redistmetrics/vignettes/compactness.html (shape compactness formula)

The scientific source audit and independent data validation remain open. No automatic tuning or model fitting of a variogram, no full MGWR or full GIS viewshed. 
