# Statistical and spatial inference / الاستدلال العلمي والمكاني

New local adapters: `python scripts/spatial_inference.py input.json`, `python scripts/climate_indices.py input.json`, `python scripts/statistical_inference.py input.json`. Input keys match documented function parameters; use reviewed design declarations, no automatic true flags. See tests/test_deep_science.py for known-answer inputs (synthetic only).

- Global Moran I unconditional fixed-weight permutations; local Moran and standardized Gi* weighted sum conditional randomization. Explicit alternative and seed; equal-tail two-sided definition, Holm/Bonferroni and optional BH only with reviewed dependence assumptions. Isolates and degenerate nulls are not significant. Local quadrant is descriptive; adjusted significance is a separate field. Gi* conditional reference distribution is not identical to the analytical normal null.
- Monthly SPI: complete rolling precipitation sums, separate gamma MLE per calendar month, baseline >=30 complete annual observations per month, zero-probability midpoint convention and explicit unavailable tails. No imputation, no SPEI claim, no annualized or hydrologic drought risk.
- Paired t, classic and Welch ANOVA, Mann–Whitney, Kruskal–Wallis, chi-square independence. Report effect estimates and paired difference CI. Expected-count refusal and scope/design assumptions. Other effect-size intervals and post-hoc procedures not implemented.

Reviewed operational/conceptual references:
- https://pysal.org/esda/stable/user-guide/local_spatial_autocorrelation.html — conditional permutations.
- https://pysal.org/esda/stable/user-guide/global_morans_i.html — global randomization and inference.
- https://pysal.org/esda/stable/generated/esda.G_Local.html — local G and alternatives.
- https://climatedataguide.ucar.edu/climate-data/standardized-precipitation-index-spi — distribution fit and normal transformation; implementation-specific zero convention documented separately.
- https://docs.scipy.org/doc/scipy/reference/stats.html — statistical test family and design.
- https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.chi2_contingency.html — contingency tables.
- https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.f_oneway.html — ANOVA including unequal variances.

Do not treat these documents as independent primary-literature validation of regional results. Fixtures validate defined numerical behavior; scientific suitability remains an explicit gate.
