import {isHash, present, requireThat} from './contracts.mjs';

const countryNames = new Intl.DisplayNames(['en'], {type:'region', fallback:'none'});
const countryCode = code => typeof code === 'string' && /^[A-Z]{2}$/u.test(code) && code !== 'ZZ' && countryNames.of(code);
const position = point => Array.isArray(point) && point.length === 2 && point.every(Number.isFinite) &&
  Math.abs(point[0]) <= 180 && Math.abs(point[1]) <= 90;

function geometry(value, budget) {
  if (value?.type === 'Point' && position(value.coordinates)) return {type:'Point', coordinates:value.coordinates};
  if (!['Polygon','MultiPolygon'].includes(value?.type) || !Array.isArray(value.coordinates)) return null;
  const polygons = value.type === 'Polygon' ? [value.coordinates] : value.coordinates;
  if (!polygons.length) return null;
  for (const polygon of polygons) {
    if (!Array.isArray(polygon) || !polygon.length) return null;
    for (const ring of polygon) {
      if (!Array.isArray(ring) || ring.length < 4) return null;
      budget.remaining -= ring.length;
      if (budget.remaining < 0 || !ring.every(position) || ring[0].some((n,i) => n !== ring.at(-1)[i]) ||
          ring.some((p,i) => i > 0 && Math.abs(p[0] - ring[i - 1][0]) > 180)) return null;
    }
  }
  return {type:value.type,coordinates:value.coordinates};
}

function riverGeometry(value, budget) {
  const lines = value?.type === 'LineString' ? [value.coordinates] : value?.type === 'MultiLineString' ? value.coordinates : null;
  if (!Array.isArray(lines) || !lines.length) return null;
  for (const line of lines) {
    if (!Array.isArray(line) || line.length < 2) return null;
    budget.remaining -= line.length;
    if (budget.remaining < 0 || !line.every(position) ||
        line.some((point,i) => i > 0 && Math.abs(point[0] - line[i - 1][0]) > 180)) return null;
  }
  return {type:'MultiLineString',coordinates:lines};
}

export function studyGeography(rows, ledger, basemap) {
  requireThat(Array.isArray(rows) && rows.length <= 2500, 'Bounded study geography required');
  const reports = new Map(ledger.reports.map(row => [row.report_id,row]));
  const studies = new Map(ledger.studies.map(row => [row.study_id,row]));
  const assets = new Map(ledger.assets.map(row => [row.file_id,row]));
  const rowsByStudy = new Map();
  const issues = [];
  const budget = {remaining:200000};
  for (const row of rows) {
    const report = reports.get(row.report_id), asset = assets.get(row.file_id), study = studies.get(row.study_id);
    const countries = row.countries ?? [];
    const scope = row.scope;
    if (row.reviewed !== true || row.basis !== 'study-area' || !['site','area','country','international','global','non-spatial'].includes(scope) ||
        !study?.linked_report_ids?.includes(row.report_id) || !report?.file_ids?.includes(row.file_id) || report.identity_status !== 'verified' ||
        !isHash(row.file_sha256) || asset?.sha256 !== row.file_sha256 || !['full','partial'].includes(asset?.inspected_scope) ||
        !present(row.evidence_text) || !asset.blocks?.some(block => block.locator === row.locator && !block.unreviewed_ocr &&
          !block.candidate_table && block.text?.includes(row.evidence_text)) ||
        !Array.isArray(countries) || !countries.every(countryCode) || (scope === 'country' && !countries.length) ||
        (['global','non-spatial'].includes(scope) && countries.length)) {
      issues.push({study_id:row.study_id,code:'UNVERIFIED_STUDY_AREA'});
      continue;
    }
    const shape = ['site','area'].includes(scope) && row.crs === 'EPSG:4326' && row.geometry_reviewed === true && present(row.geometry_source)
      ? geometry(row.geometry,budget) : null;
    const validShape = (scope === 'site' && shape?.type === 'Point') || (scope === 'area' && shape && shape.type !== 'Point');
    if (row.geometry && !validShape) issues.push({study_id:row.study_id,code:'GEOMETRY_NOT_MAPPED'});
    const entries = rowsByStudy.get(row.study_id) ?? [];
    entries.push({scope,countries:[...new Set(countries)],place:row.place ?? '',locator:row.locator,
      source_id:report.canonical_source_id, geometry:validShape ? shape : null, geometry_source:validShape ? row.geometry_source : null});
    rowsByStudy.set(row.study_id,entries);
  }
  const countryStudies = new Map();
  const studyAreas = [...studies.keys()].map(study_id => {
    const coverage = rowsByStudy.get(study_id) ?? [];
    for (const code of new Set(coverage.flatMap(row => row.countries))) {
      if (!countryStudies.has(code)) countryStudies.set(code,[]);
      countryStudies.get(code).push(study_id);
    }
    return {study_id,coverage,status:coverage.length ? 'VERIFIED_FROM_STUDY' : 'UNVERIFIED'};
  });
  const features = [];
  const rivers = [], lakes = [];
  if (basemap) {
    requireThat(basemap.approved_for_local_package === true && present(basemap.source) && present(basemap.license) &&
      present(basemap.scale) && basemap.crs === 'EPSG:4326' && Array.isArray(basemap.features) && basemap.features.length <= 350,
    'Approved local basemap provenance, rights, scale and EPSG:4326 are required');
    for (const feature of basemap.features) {
      const shape = geometry(feature.geometry,budget);
      if ((feature.country !== null && !countryCode(feature.country)) || !shape || shape.type === 'Point') {
        issues.push({code:'BASEMAP_FEATURE_NOT_MAPPED',country:feature.country});
        continue;
      }
      features.push({country:feature.country,geometry:shape});
    }
    for (const [layer, mapped, readGeometry] of [['rivers',rivers,riverGeometry],['lakes',lakes,geometry]]) {
      const input = basemap[layer] ?? [];
      requireThat(Array.isArray(input) && input.length <= 2500, 'Bounded local basemap hydrography required');
      for (const feature of input) {
        const shape = readGeometry(feature?.geometry,budget);
        if (shape && shape.type !== 'Point') mapped.push({geometry:shape});
        else issues.push({code:'BASEMAP_FEATURE_NOT_MAPPED',layer});
      }
    }
  }
  const countries = [...countryStudies].sort(([a],[b])=>a.localeCompare(b)).map(([code,study_ids])=>({code,study_ids}));
  return {study_areas:studyAreas,countries,issues,basemap:features.length ?
    {source:basemap.source,license:basemap.license,scale:basemap.scale,features,rivers,lakes,
      initial_view:basemap.initial_view === 'world' ? 'world' : 'coverage'} : null};
}
