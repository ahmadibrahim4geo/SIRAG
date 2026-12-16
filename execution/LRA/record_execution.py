"""Record phase and task evidence against the supplied LRA plan after local checks."""
import datetime as dt
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
EXPECTED_PLAN = 'fe514e76cc18b46d100926760a1ca8f5bc8750230300915a0fe76d793517a5b6'
COMMIT = 'cc70d9042f3de5c98549ac55a53398c9b6407084'
PORTABLE = 'integrations/literature-review-assistant'
WINDOWS = 'test-results/lra-1.0.0-windows.txt'
PACKAGES = 'test-results/lra-1.0.0-package-clean-install.json'
DEPENDENCIES = {
    0: [], 1: [0], 2: [1], 3: [1], 4: [3], 5: [4], 6: [1,3], 7: [1,4,6],
    8: [3,5,6], 9: [5,8], 10: [9], 11: [9,10], 12: list(range(1,12)), 13: [12], 14: [13],
}
SHORT = {'P': 'PASS', 'A': 'PARTIAL', 'B': 'BLOCKED_EXTERNAL', 'N': 'NOT_RUN', 'D': 'DEFERRED_ROADMAP'}
PHASES = {
    0: ('PPPPP', 'BASELINE.md', 'test-results/sirag-lra-1.0.0-windows.txt'),
    1: ('PPPPP', 'policy-decisions.md', WINDOWS),
    2: ('PPPPP', 'contracts.mjs', WINDOWS),
    3: ('PPPPP', 'records.mjs', WINDOWS),
    4: ('PPPPP', 'library.py', WINDOWS),
    5: ('PPPPP', 'library.py', WINDOWS),
    6: ('PPPPPP', 'discovery.mjs', 'test-results/public-provider-live.json'),
    7: ('PPDPPP', 'discovery.mjs', WINDOWS),
    8: ('PPPPP', 'records.mjs', WINDOWS),
    9: ('PPPPP', 'evidence.mjs', WINDOWS),
    10: ('PPPPP', 'evidence.mjs', WINDOWS),
    11: ('PPPPP', 'evidence.mjs', 'test-results/closure-word-render.json'),
    12: ('PPPPPP', 'sirag-adapter.mjs', WINDOWS),
    13: ('PPPDP', 'WINDOWS_ACCEPTANCE_AR.md', WINDOWS),
    14: ('PPPPPP', 'WINDOWS_ACCEPTANCE_AR.md', PACKAGES),
}
SCOPED_LIMITS = {
    'P00.02': 'Clean-room route allowed in the plan; prior archives absent and no external skill artifacts incorporated.',
    'P00.04': 'All 476 SIRAG tests passed with the actual local interpreter on PATH.',
    'P02.02': 'Question card and bounded alternatives use the declared scope; researcher approval remains distinct.',
    'P03.03': 'All five legacy CSV shapes covered using plan-derived fixtures; historical archives were unavailable.',
    'P03.05': 'Local reference exchange passed; account sync is a distinct optional path.',
    'P05.02': 'Physical page, declared label, PDF table geometry and DOCX cells tested. Candidate table values require visual confirmation.',
    'P05.04': 'Incremental SQLite FTS with original Arabic, title/author fields, language, year and explicit query alternatives.',
    'P06.01': 'Official public documentation and live bounded requests reviewed. Provider access does not confer sharing rights.',
    'P06.02': 'Live SIRAG Crossref, OpenAlex and DOAJ returned four results each.',
    'P06.04': 'OpenAIRE Graph v4 returned access-link candidates for the approved published DOI.',
    'P06.05': 'Europe PMC returned 40 records in two pages; regional catalogs retain their documented export pathways.',
    'P07.03': 'Owner deferred live licensed-provider account testing to the P15 follow-up. Authorized reference export import was verified.',
    'P07.04': 'The SIRAG commercial policy is enforced and the lawful supplied-export fallback is tested. No commercial service was reached.',
    'P07.06': 'A live 100-record result plus four imported RIS copies preserves 104 discoveries and 100 reports.',
    'P08.02': 'Crossref returned RETRACTED_NOTICE on a previously published retraction benchmark DOI.',
    'P09.01': 'Exact localized locators, extracted numbers bound to actual passages, and visual verification of PDF table candidates tested.',
    'P09.02': 'Instrument selection and version/domain/source-bound appraisal tested; research users supply actual judgments.',
    'P10.02': 'Observed evidence-coverage gap computed for the frozen public sample and bounded by query, stop rule and audited evidence.',
    'P11.04': 'Native Word rendered a single Arabic title, numbered citation and bibliography. Printed page 7 verified after two refreshes.',
    'P11.05': 'Private ZIP validates each permitted asset hash. Share ZIP contains only rights-cleared public metadata.',
    'P13.02': '100 publication records compared across live indexes and 150 published SciFact pairs measured at abstract level.',
    'P13.04': 'Windows verified. The owner moved Linux and multi-environment acceptance to the P15 follow-up.',
    'P14.06': 'Version 1.0.0 closed as a local Windows delivery following the owner decision to defer out-of-scope work.',
}
ADDITIONAL_EVIDENCE = {
    'P00.02':['LICENSE_MATRIX.csv'],
    'P06.04':['test-results/public-provider-live.json'],
    'P06.05':['test-results/public-provider-followup.json'],
    'P07.03':['p15-handoff.json'],
    'P07.06':['test-results/reference-cross-index.json'],
    'P08.02':['test-results/public-provider-followup.json'],
    'P09.01':['test-results/scifact-held-out.json'],
    'P10.02':['test-results/observed-coverage-gap.json'],
    'P11.04':['test-results/closure-word-render.json'],
    'P13.02':['test-results/scifact-held-out.json','test-results/reference-cross-index.json'],
    'P13.04':['p15-handoff.json'],
    'P14.04':['test-results/lra-1.0.0-build-and-reproducibility.json'],
    'P14.06':['test-results/lra-1.0.0-build-and-reproducibility.json','test-results/sirag-lra-1.0.0-windows.txt','p15-handoff.json'],
}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def output(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8', newline='\n')


def fixture_count(log):
    if re.search(r'\b(?:fail|skipped) [1-9]\d*', log):
        raise ValueError('Final Windows suite has failed or skipped tests')
    return int(re.search(r'\bpass (\d+)', log).group(1))


def build(plan_file):
    data = plan_file.read_bytes()
    if sha(data) != EXPECTED_PLAN:
        raise ValueError('Plan SHA changed')
    head = subprocess.check_output(['git','rev-parse','HEAD'], cwd=ROOT, text=True).strip()
    if head != COMMIT:
        raise ValueError('Working parent changed')
    plan = data.decode('utf-8-sig')
    section = plan.split('## 11.',1)[1].split('### 11.1',1)[0]
    tests = (HERE / WINDOWS).read_text(encoding='utf-8-sig')
    count = fixture_count(tests)
    package_reports = json.loads((HERE / PACKAGES).read_text(encoding='utf-8-sig'))
    if len(package_reports) != 2 or any(info.get('protocol') != 'PASS' or info.get('local_custody_and_arabic_fts') != 'PASS'
                                         for info in package_reports.values()):
        raise ValueError('Both clean-install smoke tests must be available')
    bundle = json.loads((ROOT / 'dist/lra-windows-1.0.0/MANIFEST.json').read_text(encoding='utf8'))
    if bundle['lra_version'] != '1.0.0' or bundle['verification_scope'] != 'Windows' or set(bundle['packages']) != set(package_reports):
        raise ValueError('The approved local Windows release and both tested packages are required')
    if any(package_reports[name]['sha256'] != entry['sha256'] for name, entry in bundle['packages'].items()):
        raise ValueError('Tested package hashes must match the local release')
    regression = fixture_count((HERE / 'test-results/sirag-lra-1.0.0-windows.txt').read_text(encoding='utf-8-sig'))
    now = dt.datetime.now(dt.timezone.utc).isoformat()
    versions = {'node':subprocess.check_output(['node','--version'],text=True).strip(),'python':sys.version.split()[0]}
    tasks = []
    for phase, (statuses, artifact, testlog) in PHASES.items():
        phase_id = f'P{phase:02}'
        line = next(line for line in section.splitlines() if line.startswith(f'| **{phase_id} '))
        found = [(ident, title.strip()) for ident, title in re.findall(rf'({phase_id}\.\d{{2}}) ([^؛|]+)',line)]
        if len(found) != len(statuses):
            raise ValueError(f'{phase_id}: atomic task count mismatch ({len(found)} versus {len(statuses)})')
        source = ROOT / PORTABLE / 'scripts' / artifact if artifact.endswith(('.mjs','.py')) else HERE / artifact
        tests_artefact = HERE / testlog
        with evidence_files(source, tests_artefact) as evidence:
            for (ident, title), short in zip(found, statuses):
                status = SHORT[short]
                scope = SCOPED_LIMITS.get(ident)
                supplemental = [HERE/path for path in ADDITIONAL_EVIDENCE.get(ident,[])]
                task_evidence = evidence + [{'path':path.relative_to(ROOT).as_posix(),'sha256':sha(path.read_bytes())} for path in supplemental]
                task = {'id':ident, 'dependencies':[f'P{dependency:02}' for dependency in DEPENDENCIES[phase]],
                        'acceptance':title, 'status':status,
                        'evidence':task_evidence, 'actual_changes':[source.relative_to(ROOT).as_posix()],
                        'blockers':[scope] if scope and status!='PASS' else [], 'observed_scope':scope,
                        'commit':head, 'tests':[testlog,*ADDITIONAL_EVIDENCE.get(ident,[])]}
                tasks.append(task)
                output(HERE / 'receipts' / (ident + '.json'), {**task, 'observed_at_utc':now,
                    'sha_before':COMMIT, 'sha_after':head, 'working_tree_delivery':True,
                    'input_sha256':EXPECTED_PLAN, 'evidence_tier':'E-T0', 'reviewer_kind':'AUTOMATED_AND_AGENT',
                    'tool_versions': versions})
        rows = [task for task in tasks if task['id'].startswith(phase_id + '.')]
        phase_status = 'PASS' if all(row['status'] in ('PASS', 'DEFERRED_ROADMAP') for row in rows) else 'PARTIAL'
        deferred = [row['id'] for row in rows if row['status'] == 'DEFERRED_ROADMAP']
        output(HERE / 'checkpoints' / (phase_id + '.json'), {'phase':phase_id,'status':phase_status,'scope':'Windows',
            'deferred_task_ids':deferred,'checked_at_utc':now,
            'task_ids':[row['id'] for row in rows], 'dependencies':[f'P{item:02}' for item in DEPENDENCIES[phase]]})
    output(HERE / 'TASKS.json', {'schema_version':'1.0','plan_sha256':EXPECTED_PLAN,'commit':head,
        'delivery':'LOCAL_WORKING_TREE','acceptance_scope':'Windows','release_version':'1.0.0',
        'fixture_tests_passed':count,'sirag_regression_tests_passed':regression,'tasks':tasks})
    print(json.dumps({'atomic_tasks':len(tasks),'phase_checkpoints':len(PHASES),'passing_fixture_tests':count,
                     'passing_sirag_regression_tests':regression}))


from contextlib import contextmanager


@contextmanager
def evidence_files(*paths):
    yield [{'path':path.relative_to(ROOT).as_posix(),'sha256':sha(path.read_bytes())} for path in paths]


if __name__ == '__main__':
    build(Path(sys.argv[1]))
