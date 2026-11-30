# Environmental and GeoAI components

Use local authorized JSON: `python scripts/spatial_models_native.py spatial-error input.json`, `python scripts/spatial_models_native.py fit-model input.json`, `python scripts/environment_native.py flood-exposure input.json`, `... degradation-screen input.json`, or `... viewshed input.json`. Keys match explicit function arguments in the scripts.

- Spatial error GLS filters y and X by I-lambda W; lambda is fixed by researcher, not estimated. Descriptive residual Moran only.
- Random forest and XGBoost run actual classifiers/regressors with explicit feature names, seed, hyperparameters, separate sample IDs, block IDs and minimum projected metre train/test distance. Report observed holdout metrics and simple baseline. No autonomous tuning or model persistence.
- Flood/coastal scenario processing requires supplied depth, assets, externally justified damage fractions, aligned equal-area cell area, threshold and source IDs. Outputs exposure and scenario damage, not calibrated hydraulic or coastal models, return-period/annualized risk or emergency guidance.
- Dryland screening combines reviewed land-cover, productivity and soil-carbon categories; no indicator generation, significance testing or causal attribution.
- Short flat-earth viewshed over piecewise-constant cell terrain: known ridge/flat/NoData fixtures; no refraction, buildings or field validation. Native GDAL/GRASS remain candidates for larger and curved Earth cases.

Operational and conceptual sources consulted (not full scientific acceptance):
- PySAL spatial error model: https://pysal.org/spreg/notebooks/15_ML_estimation_spatial_error.html
- Random forest: https://scikit-learn.org/stable/modules/generated/sklearn.ensemble.RandomForestClassifier.html ; https://scikit-learn.org/stable/modules/generated/sklearn.ensemble.RandomForestRegressor.html
- XGBoost estimator interface: https://xgboost.readthedocs.io/en/stable/python/sklearn_estimator.html
- USGS modeled flood scenarios and depths: https://www.usgs.gov/mission-areas/water-resources/science/flood-inundation-mapping-science
- IPCC coastal exposure/vulnerability: https://www.ipcc.ch/report/ar6/wg2/chapter/ccp2/
- UNCCD LDN indicator principles: https://www.unccd.int/land-and-life/land-degradation-neutrality/ldn-principles
- GDAL viewshed projection and curvature: https://gdal.org/en/stable/programs/gdal_viewshed.html

Synthetic fixtures do not validate local scientific applicability. Scientific cards need reviewed equations, assumptions, primary sources and independent regional checks.
