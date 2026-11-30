const routing={
  "research-creation": [
    "scientific-document-architecture",
    "scientific-report-production",
    "thesis-dissertation-structure",
    "academic-document-quality-assurance",
    "research-planning",
    "research-feasibility",
    "scientific-writing",
    "scientific-review",
    "research-reproducibility"
  ],
  "research-assistant": [
    "research-planning"
  ],
  "research-planning": [
    "research-planning",
    "research-feasibility"
  ],
  "academic-writing": [
    "scientific-writing"
  ],
  "literature-review": [
    "literature-review",
    "research-gap-detection"
  ],
  "source-discovery": [
    "source-verification"
  ],
  "reference-verification": [
    "source-verification",
    "claim-evidence-verification"
  ],
  "data-discovery": [
    "data-source-discovery"
  ],
  "local-data-inspection": [
    "local-geospatial-data-discovery",
    "geospatial-data-inspection",
    "scientific-data-quality"
  ],
  "proofreading": [
    "arabic-proofreading",
    "english-proofreading"
  ],
  "academic-editing": [
    "scientific-writing",
    "academic-writing-authenticity"
  ],
  "scientific-review": [
    "scientific-review"
  ],
  "peer-review-simulation": [
    "peer-review"
  ],
  "contradiction-detection": [
    "contradiction-detection",
    "thesis-consistency"
  ],
  "statistical-review": [
    "statistical-analysis",
    "equation-validation"
  ],
  "geographic-analysis": [
    "geographic-analysis"
  ],
  "spatial-analysis-execution": [
    "spatial-methodology-discovery",
    "geospatial-engine-selection",
    "spatial-analysis",
    "geospatial-analysis-review",
    "research-tool-generation"
  ],
  "map-analysis": [
    "map-analysis"
  ],
  "map-production": [
    "scientific-cartography",
    "cartographic-color-science",
    "cartographic-symbolization",
    "scientific-map-production",
    "cartographic-quality-assurance"
  ],
  "table-analysis": [
    "table-analysis"
  ],
  "chart-analysis": [
    "chart-analysis"
  ],
  "comparative-analysis": [
    "geographic-analysis",
    "table-analysis"
  ],
  "style-learning": [
    "writing-style-learning"
  ],
  "academic-translation": [
    "academic-translation"
  ],
  "document-formatting": [
    "document-production",
    "scientific-document-architecture",
    "academic-document-indexing",
    "academic-document-quality-assurance"
  ],
  "publication-preparation": [
    "academic-document-quality-assurance",
    "academic-document-indexing",
    "publication-ethics",
    "document-production",
    "reviewer-response"
  ],
  "field-research": [
    "field-research"
  ],
  "research-defense": [
    "research-defense"
  ],
  "reproducibility": [
    "research-reproducibility",
    "research-tool-generation"
  ]
};
export function resolveRoute(mode,locale){if(!Object.hasOwn(routing,mode))throw Error("Unknown mode; do not silently expand scope");const chosen=routing[mode];if(mode==="proofreading"){if(!locale)return chosen;let lang;try{lang=Intl.getCanonicalLocales(locale)[0].split("-")[0]}catch{throw Error("Invalid locale")};return lang==="ar"?["arabic-proofreading"]:lang==="en"?["english-proofreading"]:["academic-translation"];}if(["research-creation","document-formatting","publication-preparation"].includes(mode)&&locale){let lang;try{lang=Intl.getCanonicalLocales(locale)[0].split("-")[0]}catch{throw Error("Invalid locale")};if(lang==="ar")return [...chosen,"arabic-academic-formatting"];}return [...chosen]}
export {routing};
