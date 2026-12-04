import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _validate_required_and_enums(schema: dict, payload: dict):
    for req in schema.get("required", []):
        if req not in payload:
            raise AssertionError(f"Missing required field: {req}")
    props = schema.get("properties", {})
    for key, spec in props.items():
        if key not in payload:
            continue
        val = payload[key]
        if "const" in spec and val != spec["const"]:
            raise AssertionError(f"Field {key}={val!r} != const {spec['const']!r}")
        if "enum" in spec and val not in spec["enum"]:
            raise AssertionError(f"Field {key}={val!r} not in enum {spec['enum']}")


class TrDiaContractsTests(unittest.TestCase):
    def test_all_seven_schemas_exist_and_validate_samples(self):
        samples = {
            "core/contracts/translation-brief.schema.json": {
                "brief_id": "TR-0001",
                "source_language": "en",
                "target_language": "ar",
                "direction": "en-ar",
                "pair_tier": "T1",
                "assurance_level": "L2",
                "translation_scope": "full_document",
                "target_diacritization_mode": "D1",
                "source_ambiguity_analysis": True,
                "memory_policy": "project_local_approved",
                "terminology_inflection_policy": "exact_identity_allow_inflection",
                "numeric_context_policy": "strict_contextual_entity_unit_period",
                "approval_policy": "batch_nonsemantic_separate_semantic",
                "mqm_profile": "SIRAG-MQM-derived-1-5-10"
            },
            "core/contracts/translation-issue.schema.json": {
                "issue_id": "TRI-001",
                "segment_id": "SEG-001",
                "locator": "P1",
                "mqm_category": "VALUE_ENTITY_SWAPPED",
                "mqm_profile": "SIRAG-MQM-derived-1-5-10",
                "severity": "CRITICAL",
                "status": "OPEN"
            },
            "core/contracts/diacritization-brief.schema.json": {
                "brief_id": "DIA-0001",
                "operation": "ADD",
                "mode": "D1",
                "language": "ar",
                "variety": "msa_academic",
                "scope": "whole_document",
                "preserve_existing_marks": True,
                "allow_mark_correction": False,
                "allow_spelling_edits": False,
                "protect_quotes": True,
                "names_policy": "verified_only",
                "ambiguity_policy": "abstain_or_query",
                "pause_policy": "written_connected_form",
                "external_services_allowed": False,
                "output": "new_copy",
                "report": "summary"
            },
            "core/contracts/diacritization-issue.schema.json": {
                "issue_id": "DIA-ISS-001",
                "segment_id": "SEG-001",
                "locator": "paragraph:0",
                "span_start": 0,
                "span_end": 3,
                "original_text": "يعد",
                "proposed_forms": ["يُعَدّ"],
                "accepted_form": "يُعَدّ",
                "issue_type": "AMBIGUOUS_READING",
                "linguistic_basis": "Passive present verb followed by predicate",
                "evidence_ref": "DIA-LEX-YAD",
                "severity": "MINOR",
                "confidence": "HIGH",
                "action": "APPLY",
                "user_decision": "accepted",
                "status": "APPLIED"
            },
            "core/contracts/benchmark-case.schema.json": {
                "case_id": "DIA-DEMO-0001",
                "task": "dia",
                "tier": "synthetic",
                "source_id": "original_demo",
                "family_id": "ambiguous-yad",
                "case_family_id": "ambiguous-yad",
                "split": "dev",
                "domain": "gis",
                "input": "يعد البعد المكاني مهمًا.",
                "expected": {"acceptable_outputs": ["يُعَدّ البُعْد المكاني مهمًا."]},
                "protected_spans": [],
                "expected_properties": {"base_text_unchanged": True},
                "generator_version": "1.0.0",
                "seed": 20261204,
                "license_id": "MIT",
                "reviewer_ids": [],
                "review_status": "UNREVIEWED",
                "adjudication": None,
                "created_at": "2026-12-04T00:00:00Z",
                "dataset_version": "v1.0",
                "content_hash": "a" * 64
            },
            "core/contracts/benchmark-manifest.schema.json": {
                "manifest_version": "1.0",
                "benchmark_stage": "B0",
                "dataset_version": "v1.0",
                "dataset_hash": "b" * 64,
                "split_policy_ref": "benchmarks/split_policy.md",
                "seed": 20261204,
                "sources": [],
                "unique_source_count": 1,
                "unique_case_count": 100,
                "generated_count": 100,
                "reviewed_count": 0,
                "executed_count": 100,
                "passed_count": 100,
                "failed_count": 0,
                "skipped_count": 0,
                "not_run_count": 0,
                "blocked_count": 0,
                "test_executions": 100,
                "source_families": 10,
                "coverage_by_type": {"preserve": 20}
            },
            "core/contracts/glossary-entry.schema.json": {
                "term_id": "TERM-001",
                "source_language": "en",
                "target_language": "ar",
                "lemma": "erosion",
                "sense_id": "geomorphology-erosion-01",
                "domain": "geomorphology",
                "approved_forms": ["التَّعْرِيَة", "التعرية"],
                "forbidden_forms": ["التآكل الكيميائي"],
                "definition": "Wearing away of land surface by water, wind, or ice.",
                "source_ref": "SIRAG-GEO-01",
                "status": "LOCKED",
                "version": "1.0",
                "unvocalized_lemma": "التعرية",
                "vocalized_forms": ["التَّعْرِيَة"]
            }
        }
        for rel, sample in samples.items():
            with self.subTest(schema=rel):
                schema = json.loads((ROOT / rel).read_text(encoding="utf-8"))
                self.assertEqual(schema["$schema"], "https://json-schema.org/draft/2020-12/schema")
                _validate_required_and_enums(schema, sample)
                bad = dict(sample)
                bad.pop(schema["required"][0])
                with self.assertRaises(AssertionError):
                    _validate_required_and_enums(schema, bad)


if __name__ == "__main__":
    unittest.main()
