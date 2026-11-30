# Development tracker

| Stage | Status | Evidence / remaining work |
|---|---|---|
| P0-A | PARTIAL | Baseline, identity, bilingual README, section traceability; item-level mapping and owner license pending |
| P0-B | PARTIAL | Scope rules, router, portable guidance, pure action guard; behavioral host tests pending |
| P0-C | PARTIAL | Evidence guidance and access guard; live DOI and document mutation tests pending |
| P0-D | PARTIAL | Join, weighted overlay, graph fixture, and offline CSV catalog parser tested on a 3-row pinned upstream sample; full file, CRS and GIS engine inspection pending |
| P0-E | PARTIAL | Cartographic procedures only; no rendered map validation |
| P1-A | PARTIAL | Pure numeric/fact checks; full reviewer workflow untested |
| P1-B | NOT_RUN | Research guidance only, full workflow validation pending |
| P1-C | PARTIAL | Graph/overlay fixtures; native GIS and scientific workflows pending |
| P1-D | PARTIAL | 113 candidate references; priority metadata and selected excerpts reviewed for six repositories, commits pinned; full license/security and per-skill audit pending |
| P2-A | NOT_RUN | Reproducibility and production guidance; native tool and output validation pending |
| P2-B | PARTIAL | Portable source and allowlisted standalone/full archive builder; native host packaging and archive execution not tested, no release |

No stage is fully accepted. Evidence: 9 core component checks plus 3 catalog checks executed in V8. Of 60 acceptance scenarios, 16 have partial component evidence and 44 are NOT_RUN; no full scenario accepted. Next: run Node and Python packaging suites, complete upstream license/security audits, add native GIS and document adapters, execute scientific and host acceptance gates.
