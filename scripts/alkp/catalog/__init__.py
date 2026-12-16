"""Shared 10-section Markdown lesson renderer & atomic rule builder for ALKP."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from scripts.alkp import ALKP_DIR
from scripts.alkp.schema_validator import (
    canonical_content_sha256,
    load_schema,
    validate_against_schema,
    validate_rule_record,
)


def render_lesson_markdown(spec: dict[str, Any]) -> str:
    """Render a full 10-section educational Markdown lesson per Phase 15B §4.1."""
    terms_lines = "\n".join(f"- **{t['term']}**: {t['definition']}" for t in spec["terminology_defs"])
    cond_lines = "\n".join(f"- {c}" for c in spec["conditions"])
    step_lines = "\n".join(f"{i}. {s}" for i, s in enumerate(spec["decision_steps"], 1))
    ex_correct = "\n".join(f"- **صحيح مضبوط:** {e}" for e in spec["examples_correct"])
    ex_counter = "\n".join(f"- **مثال مضاد / خطأ:** {e}" for e in spec["examples_counter"])
    ex_shift = "\n".join(f"- **تغيّر المعنى بالضبط:** {e}" for e in spec["examples_diacritic_shift"])
    ex_ambig = "\n".join(f"- **حالة ملتبسة (تحسم بالسياق):** {e}" for e in spec["examples_ambiguous"])
    var_lines = "\n".join(f"- {v}" for v in spec["variants_and_exceptions"])
    geo_lines = "\n".join(
        f"- **[{g['branch_id']} — {g['discipline']}]** «{g['text']}» — *موضع الخطأ المحتمل في البحث/الخريطة:* {g['risk_note']}"
        for g in spec["geographic_examples"]
    )
    qa_lines = "\n".join(
        f"- **س{i}:** {q['q']}\n  - **ج{i}:** {q['a']}"
        for i, q in enumerate(spec["qa_exercises"], 1)
    )
    bound_lines = "\n".join(f"- {b}" for b in spec["boundary_tests"])
    refs_lines = "\n".join(f"- {r}" for r in spec["references"])
    rule_links = ", ".join(f"`{rid}`" for rid in spec["rule_ids"])

    return "\n".join([
        f"# {spec['lesson_id']} — {spec['title_ar']}",
        "",
        "## 1. التعريف والمستوى والمصطلحات",
        f"- **المعرف:** `{spec['lesson_id']}` | **البنك المالك:** `{spec['category']}` | **المستوى:** {spec['level']}",
        f"- **المتطلبات السابقة:** {', '.join(spec['prerequisites'])}",
        terms_lines,
        "",
        "## 2. القاعدة العامة والصياغة العلمية الدقيقة",
        f"- **الميسّر:** {spec['plain_rule']}",
        f"- **الصياغة العلمية:** {spec['scientific_rule']}",
        "**القيود والشروط الحاكمة:**",
        cond_lines,
        "",
        "## 3. التعليل اللغوي (لماذا وقع الحكم؟)",
        spec["rationale"],
        "",
        "## 4. آلية التطبيق وشجرة القرار",
        f"**ما يحتاج إليه الوكيل من السياق:** {', '.join(spec['agent_needs'])}",
        step_lines,
        "",
        "## 5. الأمثلة المتدرجة والمضادة والملتبسة",
        ex_correct,
        ex_counter,
        ex_shift,
        ex_ambig,
        "",
        "## 6. الأوجه الجائزة والشيوع والخلاف والاستثناءات",
        var_lines,
        "",
        "## 7. الشاهد القرآني الموثق",
        spec["quranic_note"],
        "",
        "## 8. الشواهد التراثية والمعجمية والقرارات الحديثة",
        spec["classical_modern_note"],
        "",
        "## 9. التطبيق الجغرافي والعلمي المقارن",
        geo_lines,
        "",
        "## 10. ملخص قابل للحقن، تمارين، واختبارات حدودية",
        f"> **ملخص للحقن (`Injection Summary`):** {spec['injectable_summary']}",
        "",
        "**أسئلة وإجابات معللة:**",
        qa_lines,
        "",
        "**اختبارات حدودية:**",
        bound_lines,
        "",
        f"**البطاقات الذرية المرتبطة:** {rule_links}",
        "",
        "**المصادر والمواضع:**",
        refs_lines,
        "",
    ])


def make_rule_card(
    *,
    rule_id: str,
    lesson_id: str,
    category: str,
    subtopics: list[str],
    title_ar: str,
    terminology: list[str],
    summary_ar: str,
    explanation_ar: str,
    rationale: str,
    conditions: list[str],
    decision_steps: list[str],
    exceptions: list[str],
    counterexamples: list[str],
    allowed_variants: list[str],
    disputed_variants: list[dict[str, str]],
    preferred_register: str,
    semantic_impact: str,
    quranic_evidence_refs: list[str],
    classical_refs: list[str],
    modern_refs: list[str],
    examples: list[dict[str, str]],
    academic_examples: list[dict[str, str]],
    applicability: list[str],
    protected_spans: list[str],
    related_rule_ids: list[str],
    source_locators: list[dict[str, str]],
    license_status: str = "MIT_ORIGINAL",
    verification_tier: str = "E-T0",
    verification_status: str = "REFERENCE_CHECKED",
    status_v14: str = "PASS",
    test_ids: list[str],
    context_requirements: list[str],
    abstain_when: list[str],
    operation_scope: list[str],
    evidence_kind: str = "NORMATIVE_RULE",
    derived_from: list[str] | None = None,
) -> dict[str, Any]:
    rec: dict[str, Any] = {
        "rule_id": rule_id,
        "lesson_id": lesson_id,
        "category": category,
        "subtopics": subtopics,
        "title_ar": title_ar,
        "terminology": terminology,
        "summary_ar": summary_ar,
        "explanation_ar": explanation_ar,
        "rationale": rationale,
        "conditions": conditions,
        "decision_steps": decision_steps,
        "exceptions": exceptions,
        "counterexamples": counterexamples,
        "allowed_variants": allowed_variants,
        "disputed_variants": disputed_variants,
        "preferred_register": preferred_register,
        "semantic_impact": semantic_impact,
        "quranic_evidence_refs": quranic_evidence_refs,
        "classical_refs": classical_refs,
        "modern_refs": modern_refs,
        "examples": examples,
        "academic_examples": academic_examples,
        "applicability": applicability,
        "protected_spans": protected_spans,
        "related_rule_ids": related_rule_ids,
        "source_locators": source_locators,
        "license_status": license_status,
        "verification_tier": verification_tier,
        "verification_status": verification_status,
        "status_v14": status_v14,
        "test_ids": test_ids,
        "context_requirements": context_requirements,
        "abstain_when": abstain_when,
        "operation_scope": operation_scope,
        "evidence_kind": evidence_kind,
        "derived_from": derived_from or [],
        "change_log": ["2026-12-14: Initial P15B creation and schema verification"],
        "schema_version": "1.0",
        "revision": 1,
    }
    rec["content_sha256"] = canonical_content_sha256(rec)
    return rec


def write_lessons_and_rules(
    lessons: list[dict[str, Any]],
    rules: list[dict[str, Any]],
) -> dict[str, Any]:
    lesson_schema = load_schema("lesson")
    rule_schema = load_schema("rule")

    lessons_dir = ALKP_DIR / "lessons"
    rules_dir = ALKP_DIR / "rules"
    lessons_dir.mkdir(parents=True, exist_ok=True)
    rules_dir.mkdir(parents=True, exist_ok=True)

    seen_lesson_ids: set[str] = set()
    lesson_meta_rows: list[dict[str, Any]] = []
    for spec in lessons:
        lid = spec["lesson_id"]
        if lid in seen_lesson_ids:
            raise ValueError(f"Duplicate lesson_id: {lid}")
        seen_lesson_ids.add(lid)
        cat = spec["category"]
        cat_dir = lessons_dir / cat
        cat_dir.mkdir(parents=True, exist_ok=True)
        rel_path = f"lessons/{cat}/{lid}.md"
        md = render_lesson_markdown(spec)
        (ALKP_DIR / rel_path).write_text(md, encoding="utf-8", newline="\n")

        meta = {
            "lesson_id": lid,
            "category": cat,
            "title_ar": spec["title_ar"],
            "level": spec["level"],
            "prerequisites": spec["prerequisites"],
            "terminology": [t["term"] for t in spec["terminology_defs"]],
            "file_path": rel_path,
            "rule_ids": spec["rule_ids"],
            "source_ids": spec["source_ids"],
            "quranic_evidence_refs": spec["quranic_evidence_refs"],
            "sections_present": 10,
            "verification_status": spec.get("verification_status", "REFERENCE_CHECKED"),
            "schema_version": "1.0",
        }
        errs = validate_against_schema(meta, lesson_schema)
        if errs:
            raise ValueError(f"Invalid lesson metadata {lid}: {errs}")
        lesson_meta_rows.append(meta)

    (lessons_dir / "lessons_index.jsonl").write_text(
        "\n".join(json.dumps(r, ensure_ascii=False) for r in lesson_meta_rows) + "\n",
        encoding="utf-8",
        newline="\n",
    )

    seen_rule_ids: set[str] = set()
    rules_by_cat: dict[str, list[dict[str, Any]]] = {}
    for rule in rules:
        rid = rule["rule_id"]
        if rid in seen_rule_ids:
            raise ValueError(f"Duplicate rule_id: {rid}")
        seen_rule_ids.add(rid)
        if rule["lesson_id"] not in seen_lesson_ids:
            raise ValueError(f"Dangling lesson_id {rule['lesson_id']} in rule {rid}")
        errs = validate_rule_record(rule, rule_schema)
        if errs:
            raise ValueError(f"Invalid rule {rid}: {errs}")
        rules_by_cat.setdefault(rule["category"], []).append(rule)

    for i in range(1, 51):
        cat = f"AL{i:02d}"
        cat_rules = rules_by_cat.get(cat, [])
        if not cat_rules:
            raise ValueError(f"Missing rules for bank {cat}")
        (rules_dir / f"{cat}.jsonl").write_text(
            "\n".join(json.dumps(r, ensure_ascii=False) for r in cat_rules) + "\n",
            encoding="utf-8",
            newline="\n",
        )

    return {
        "lessons_count": len(lesson_meta_rows),
        "rules_count": len(seen_rule_ids),
        "banks_covered": len(rules_by_cat),
    }
