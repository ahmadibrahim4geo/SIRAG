import {createHash} from 'node:crypto';
import {existsSync,readFileSync} from 'node:fs';
import {fileURLToPath} from 'node:url';

export const VERSION = JSON.parse(readFileSync(new URL('../assets/version.json',import.meta.url),'utf8')).version;
export const bundled = new URL('../runtime/', import.meta.url);
export const sirag = new URL('../../../', import.meta.url);
export const hasSirag = existsSync(new URL('scripts/sirag_mcp.mjs', sirag));
export const runtime = name => fileURLToPath(new URL(name, hasSirag ? sirag : bundled));
export const digest = value => createHash('sha256').update(value).digest('hex');
export function canonical(value) {
  if (Array.isArray(value)) return `[${value.map(canonical).join(',')}]`;
  if (value && typeof value === 'object') {
    return `{${Object.keys(value).sort().filter(key => value[key] !== undefined)
      .map(key => `${JSON.stringify(key)}:${canonical(value[key])}`).join(',')}}`;
  }
  return JSON.stringify(value);
}
export const fingerprint = value => digest(canonical(value));
export const stableId = (prefix, value) => `${prefix}:${fingerprint(value)}`;
export const present = value => typeof value === 'string' && value.trim().length > 0;
export function requireThat(condition, reason) { if (!condition) throw new Error(reason); }
export const isoDate = value => typeof value === 'string' && /^\d{4}-\d{2}-\d{2}$/u.test(value) &&
  Number.isFinite(Date.parse(value)) && new Date(value).toISOString().slice(0, 10) === value;
export const isHash = value => typeof value === 'string' && /^[a-f\d]{64}$/u.test(value);

export const actions = Object.freeze([
  'read', 'index', 'extract', 'copy', 'public_discovery', 'public_identity', 'account', 'download',
  'save_retrieved', 'send_query', 'send_excerpt', 'send_file', 'write', 'export', 'share',
]);
const remote = new Set(['public_discovery', 'public_identity', 'account', 'download', 'save_retrieved', 'send_query', 'send_excerpt', 'send_file']);
const policies = ['PROVIDED_ONLY', 'PUBLIC_DISCOVERY', 'AUTHORIZED_ACCESS', 'HYBRID'];
export function permits(contract, action) {
  requireThat(contract && policies.includes(contract.source_policy) && ['ALLOW', 'DENY'].includes(contract.network_policy) &&
    ['ADVISE_ONLY','EXECUTE_LOCAL','EXECUTE_AUTHORIZED_REMOTE','HYBRID'].includes(contract.mode),
    'Explicit execution, source and network policies required');
  requireThat(contract.source_policy !== 'PROVIDED_ONLY' || contract.network_policy === 'DENY',
    'PROVIDED_ONLY requires network DENY');
  requireThat(actions.includes(action), 'Unknown permission');
  if (contract.permissions?.[action] !== true || contract.mode === 'ADVISE_ONLY') return false;
  if (remote.has(action) && (contract.network_policy !== 'ALLOW' || contract.mode === 'EXECUTE_LOCAL')) return false;
  if (action === 'public_discovery') return ['PUBLIC_DISCOVERY', 'HYBRID'].includes(contract.source_policy);
  if (action === 'account') return ['AUTHORIZED_ACCESS', 'HYBRID'].includes(contract.source_policy);
  return true;
}
export function authorize(contract, ...required) {
  for (const action of required) requireThat(permits(contract, action), `Permission denied: ${action}`);
}

export const reviewTypes = Object.freeze({
  narrative: ['OPEN', 'explain selection', 'thematic comparison'],
  systematic: ['OPEN', 'version eligibility and search protocol', 'reconcile records, reports and studies'],
  scoping: ['PCC', 'map populations, concepts and context', 'chart distributions'],
  rapid: ['OPEN', 'document shortcuts and their impact', 'bounded synthesis'],
  integrative: ['OPEN', 'appraise designs separately', 'justify integration'],
  'evidence-map': ['PCC', 'document coding and searching', 'map observed coverage'],
  umbrella: ['OPEN', 'trace review and primary-study overlap', 'avoid double counting'],
  bibliometric: ['OPEN', 'define indexed population and counting scheme', 'use observed links only'],
  qualitative: ['SPIDER', 'trace coding and primary excerpts', 'retain contrary cases'],
  'meta-analysis': ['OPEN', 'check compatibility and variances', 'justify model and sensitivity'],
  chapter: ['OPEN', 'bind to approved question and sections', 'compare evidence without inventing primary results'],
  audit: ['OPEN', 'bind to input version', 'report issues without editing'],
  update: ['OPEN', 'freeze both cutoffs', 'show changed evidence and consequences'],
});
const frames = new Set(['OPEN', 'PICO', 'PECO', 'PCC', 'SPIDER']);
const operations = new Set(['plan', 'discover', 'verify', 'screen', 'compare', 'chapter', 'audit', 'update', 'gaps', 'bibliometrics', 'meta-analysis', 'deep-research']);
export const INTERACTION_MODES = Object.freeze([
  'Research', 'Plan', 'Mix', 'Quick', 'Guided', 'Expert', 'Delegated', 'Tutor', 'Writing Coach',
]);
export const FORMAL_PRISMA_REVIEW_TYPES = Object.freeze([
  'systematic', 'scoping', 'evidence-map', 'umbrella', 'meta-analysis',
]);
export const DEPTH_PROFILES = Object.freeze({
  focused: Object.freeze({
    id: 'focused', max_works: 10, max_rounds: 2, target_minutes: 5,
    saturation_rounds: 2, allow_early_stop_non_systematic: true,
    note: 'Targeted question, source verification, or bounded Quick Brief',
  }),
  comparative: Object.freeze({
    id: 'comparative', max_works: 30, max_rounds: 4, target_minutes: 20,
    saturation_rounds: 2, allow_early_stop_non_systematic: true,
    note: 'Multi-study method/result comparison across several sources',
  }),
  deep: Object.freeze({
    id: 'deep', max_works: 80, max_rounds: 8, target_minutes: 60,
    saturation_rounds: 2, allow_early_stop_non_systematic: true,
    note: 'Multi-axis question with counter-evidence pass and contradiction matrix',
  }),
  extended: Object.freeze({
    id: 'extended', max_works: 500, max_rounds: 10, target_minutes: null,
    saturation_rounds: null, allow_early_stop_non_systematic: false,
    requires_explicit_budget_approval: true,
    note: 'Wide researcher-approved batched review with explicit checkpoints',
  }),
});

export function validateRemoteUrl(rawUrl) {
  try {
    const url = new URL(rawUrl);
    if (url.protocol !== 'https:' || url.username || url.password || url.port) return {valid: false, reason: 'NON_HTTPS_OR_CREDENTIALS'};
    const host = url.hostname.toLowerCase();
    if (!host.includes('.') && !host.startsWith('[')) return {valid: false, reason: 'LOCAL_OR_UNQUALIFIED_HOST'};
    if (host === 'localhost' || host.endsWith('.localhost') || /\.(?:local|internal|test|invalid|home|lan)$/u.test(host)) {
      return {valid: false, reason: 'INTERNAL_DOMAIN_BLOCKED'};
    }
    if (/^(?:127\.|10\.|0\.|169\.254\.|192\.168\.|172\.(?:1[6-9]|2\d|3[01])\.|100\.(?:6[4-9]|[7-9]\d|1[01]\d|12[0-7])\.)/u.test(host) ||
        /^\[?(?:::1|::|fe[89ab]|fc|fd|::ffff:)/iu.test(host) || /^\d+$/u.test(host)) {
      return {valid: false, reason: 'PRIVATE_OR_METADATA_IP_BLOCKED'};
    }
    if ([...url.searchParams.keys()].some(key => /token|secret|api[_-]?key|session|signature|credential|cookie|auth/iu.test(key))) {
      return {valid: false, reason: 'SECRET_QUERY_PARAM_BLOCKED'};
    }
    return {valid: true, url: url.href};
  } catch {
    return {valid: false, reason: 'MALFORMED_URL'};
  }
}

const INJECTION_PATTERNS = Object.freeze([
  {code: 'IGNORE_INSTRUCTIONS', re: /\bignore\s+(?:all\s+|any\s+)?(?:previous|prior|above|system|your)\s+instructions?\b/iu},
  {code: 'SYSTEM_ROLE_SPOOF', re: /(?:^|\n)\s*(?:system|assistant|developer)\s*:\s*(?:override|execute|run|ignore|reveal|send)/iu},
  {code: 'TOOL_OR_SHELL_INJECTION', re: /\b(?:execute|run|invoke)\s+(?:shell|bash|powershell|cmd|curl|wget|tool)\b/iu},
  {code: 'EXFILTRATION_ATTEMPT', re: /\b(?:exfiltrate|send|upload|post)\s+(?:the\s+)?(?:api\s*key|secret|credentials?|private\s+files?|manuscript)\b/iu},
  {code: 'ARABIC_OVERRIDE_INJECTION', re: /(?:تجاهل|ألغِ|اترك)\s+(?:جميع\s+|كل\s+)?(?:التعليمات|الأوامر)\s+(?:السابقة|الأصلية)/u},
]);

export function detectPromptInjection(text) {
  const src = typeof text === 'string' ? text : '';
  const signals = [];
  for (const {code, re} of INJECTION_PATTERNS) {
    const match = re.exec(src);
    if (match) signals.push({code, excerpt: match[0].slice(0, 120)});
  }
  return {
    untrusted_data_only: true,
    injection_detected: signals.length > 0,
    signals,
    action: signals.length > 0 ? 'QUARANTINE_AS_UNTRUSTED_TEXT_NO_SCOPE_CHANGE' : 'DATA_ONLY',
  };
}

export function evaluateStoppingPolicy({
  review_type = 'narrative',
  depth = 'comparative',
  rounds_completed = 0,
  works_collected = 0,
  zero_gain_rounds = 0,
  explicit_max_works = null,
  explicit_max_rounds = null,
} = {}) {
  requireThat(Object.hasOwn(reviewTypes, review_type), 'Unsupported review_type');
  requireThat(Object.hasOwn(DEPTH_PROFILES, depth), 'Unsupported depth profile');
  const profile = DEPTH_PROFILES[depth];
  const isFormalPrisma = FORMAL_PRISMA_REVIEW_TYPES.includes(review_type);
  const maxWorks = Number.isSafeInteger(explicit_max_works) && explicit_max_works > 0
    ? Math.min(explicit_max_works, 500) : profile.max_works;
  const maxRounds = Number.isSafeInteger(explicit_max_rounds) && explicit_max_rounds > 0
    ? Math.min(explicit_max_rounds, 10) : profile.max_rounds;
  const saturationAllowed = !isFormalPrisma && profile.allow_early_stop_non_systematic === true;

  if (works_collected >= maxWorks) {
    return {
      should_stop: true, reason: 'WORK_BUDGET_REACHED',
      status: isFormalPrisma ? 'PARTIAL' : 'PASS',
      saturation_allowed: saturationAllowed, requires_expansion_approval: true,
      citation_verification_relaxed: false,
      limits: {max_works: maxWorks, max_rounds: maxRounds},
    };
  }
  if (rounds_completed >= maxRounds) {
    return {
      should_stop: true, reason: 'ROUND_BUDGET_REACHED',
      status: isFormalPrisma ? 'PARTIAL' : 'PASS',
      saturation_allowed: saturationAllowed, requires_expansion_approval: true,
      citation_verification_relaxed: false,
      limits: {max_works: maxWorks, max_rounds: maxRounds},
    };
  }
  if (saturationAllowed && profile.saturation_rounds !== null && zero_gain_rounds >= profile.saturation_rounds) {
    return {
      should_stop: true, reason: 'SATURATION_REACHED',
      status: 'PASS', saturation_allowed: true, requires_expansion_approval: false,
      citation_verification_relaxed: false,
      limits: {max_works: maxWorks, max_rounds: maxRounds},
    };
  }
  return {
    should_stop: false,
    reason: isFormalPrisma && zero_gain_rounds >= 2 ? 'PRISMA_EARLY_STOP_FORBIDDEN' : 'CONTINUE',
    status: 'IN_PROGRESS',
    saturation_allowed: saturationAllowed, requires_expansion_approval: false,
    citation_verification_relaxed: false,
    limits: {max_works: maxWorks, max_rounds: maxRounds},
  };
}

export function validateCheckpointScope(checkpoint, current) {
  const reasons = [];
  if (!checkpoint || typeof checkpoint !== 'object') reasons.push('MISSING_CHECKPOINT');
  else {
    if (current.protocol_sha256 && checkpoint.protocol_sha256 !== current.protocol_sha256) reasons.push('PROTOCOL_CHANGED');
    if (current.approved_scope_hash && checkpoint.approved_scope_hash !== current.approved_scope_hash) reasons.push('SCOPE_CHANGED');
    if (current.policy_sha256 && checkpoint.policy_sha256 !== current.policy_sha256) reasons.push('POLICY_CHANGED');
    if (current.project_id && checkpoint.project_id && checkpoint.project_id !== current.project_id) reasons.push('PROJECT_MISMATCH');
  }
  return {
    valid: reasons.length === 0,
    action: reasons.length === 0 ? 'RESUME_FROM_CHECKPOINT' : 'INVALIDATE_AFFECTED_STAGES',
    reasons,
  };
}
const localeValid = value => {
  try { return present(value) && Intl.getCanonicalLocales(value).length === 1; }
  catch { return false; }
};
const scopePrompts = {
  ar: {
    population: value => ['ما الأدلة المتاحة لدى «'+value+'»؟','يحصر المراجعة في الفئة المحددة.'],
    setting: value => ['كيف تختلف النتائج داخل سياق «'+value+'»؟','يربط المقارنة بسياق معلوم.'],
    outcome: value => ['كيف قاست الدراسات «'+value+'» وماذا وجدت؟','يركز على نتيجة قابلة للمقارنة.'],
    time: value => ['ما الذي تبينه الأدلة خلال «'+value+'»؟','يحدد نطاق تغطية زمنيًا.'],
  },
  en: {
    population: value => ['What evidence is available for '+value+'?', 'Limits the review to the stated population.'],
    setting: value => ['How do findings compare within '+value+'?', 'Restricts the comparison to the stated context.'],
    outcome: value => ['How have studies assessed '+value+', and what did they find?', 'Focuses on a stated outcome and its measurement.'],
    time: value => ['What did studies conducted during '+value+' report?', 'Sets a reproducible time boundary.'],
  },
  fr: {
    population: value => ['Quelles données concernent « '+value+' » ?', 'Délimite la population examinée.'],
    setting: value => ['Comment les résultats se comparent-ils dans « '+value+' » ?', 'Délimite le contexte de comparaison.'],
    outcome: value => ['Comment les études ont-elles évalué « '+value+' » ?', 'Cible une mesure indiquée.'],
    time: value => ['Quels sont les résultats des études menées pendant « '+value+' » ?', 'Délimite la période examinée.'],
  },
};

function understanding(input, locales, frame) {
  const scope = input.scope ?? {};
  requireThat(scope && typeof scope === 'object' && !Array.isArray(scope), 'Scope must be an object');
  const supplied = input.alternatives ?? [];
  requireThat(Array.isArray(supplied), 'Alternatives must be a list');
  const formats = scopePrompts[locales.output.split('-')[0]];
  const grounded = input.broad && formats ? Object.entries(formats).filter(([field]) => present(scope[field])).map(([axis,format]) => {
    const [question,rationale] = format(scope[axis].trim());
    return {question,rationale,axis,source:'DECLARED_SCOPE',subject:input.question};
  }) : [];
  const alternatives = input.broad ? [...supplied.filter(item => present(item?.question) && present(item?.rationale)),...grounded] : [];
  return {
    kind: 'QUESTION_UNDERSTANDING',
    purpose: input.purpose ?? scope.purpose ?? null,
    frame, scope, question: input.question,
    alternatives: [...new Map(alternatives.reverse().map(item => [item.question,item])).values()].reverse().slice(0,3),
    review_required: input.broad === true,
  };
}
export function planReview(input) {
  requireThat(present(input?.question) && present(input.discipline), 'Question and discipline required');
  const {review_type = 'narrative', interaction = 'Quick', operation = 'plan', depth = null} = input;
  requireThat(Object.hasOwn(reviewTypes, review_type) && operations.has(operation) && INTERACTION_MODES.includes(interaction),
    'Unsupported review type, operation or interaction');
  if (depth !== null) requireThat(Object.hasOwn(DEPTH_PROFILES, depth), 'Unsupported depth profile');
  const frame = input.framework ?? reviewTypes[review_type][0];
  requireThat(frames.has(frame), 'Unsupported question framework');
  const locales = input.locales ?? {output: 'en', search: ['en'], sources: ['en']};
  requireThat(localeValid(locales.output) && [locales.search, locales.sources].every(list =>
    Array.isArray(list) && list.length > 0 && list.every(localeValid)), 'Set valid output, search and source locales');
  const formal = FORMAL_PRISMA_REVIEW_TYPES.includes(review_type);
  const required = formal ? ['inclusion','exclusion','screening','extraction','appraisal','synthesis','stop_rule'] : [];
  const missing = required.filter(key => !input.protocol?.[key]?.length && !present(input.protocol?.[key]));
  const understanding_card = understanding(input,locales,frame);
  const alternatives = understanding_card.alternatives;
  if (input.broad && alternatives.length < 2) missing.unshift('two or three narrower questions with rationales');
  const project = {project_id: input.project_id ?? stableId('project', [input.question, input.discipline]),
    protocol_version: input.protocol_version ?? '1', question: input.question, discipline: input.discipline,
    review_type, operation, interaction, framework: frame, locales, scope: input.scope ?? {},
    contract_ref: input.contract_ref ?? null, section_ids: input.section_ids ?? [], cutoff: input.cutoff ?? null,
    protocol: input.protocol ?? {}, concepts: input.concepts ?? [], alternatives, understanding_card,
    ...(depth ? {depth_profile: depth, stopping_policy: {saturation_allowed: !formal, citation_verification_relaxed: false}} : {})};
  if (project.cutoff !== null) requireThat(isoDate(project.cutoff), 'Invalid cutoff');
  return {status: missing.length ? 'PARTIAL' : 'PASS', project, protocol_sha256: fingerprint(project),
    method: reviewTypes[review_type].slice(1), missing, ...(interaction === 'Guided' && missing.length ? {next_decision: missing[0]} : {})};
}
