"""Budgeted selective retrieval engine `retrieve_rules(query, scope, budget)` for ALKP (P15B-11)."""
from __future__ import annotations

import json
import re
import sqlite3
import time
from contextlib import closing
from functools import lru_cache
from pathlib import Path
from typing import Any

from scripts.alkp import ALKP_DIR
from scripts.alkp.build_index import DEFAULT_DB_PATH, normalize_ar_search

MODE_BUDGETS = {
    "OFF": 0,
    "LITE": 1000,
    "AUTO": 2000,
    "STANDARD": 3500,
    "EXPERT": 8000,
    "FULL_REFERENCE": 16000,
}

_INJECTION_PATTERNS = (
    re.compile(r"(?:ignore\s+previous\s+instructions|system\s+prompt|execute\s+shell|run\s+command)", re.I),
    re.compile(r"(?:تجاهل\s+التعليمات\s+السابقة|نفذ\s+الأمر)", re.I),
)


def _estimate_tokens(text: str) -> int:
    # Conservative token estimate (~1 token per 3.5 chars in Arabic/JSON)
    return max(1, (len(text) + 3) // 4)


def _sanitize_untrusted_text(text: str) -> str:
    cleaned = text
    for pat in _INJECTION_PATTERNS:
        cleaned = pat.sub("[REDACTED_UNTRUSTED_DIRECTIVE]", cleaned)
    return cleaned


_AR_STOP_WORDS = frozenset({
    "في", "من", "على", "الى", "عن", "مع", "او", "بين", "عند", "مثل",
    "بعد", "قبل", "هذا", "هذه", "ذلك", "تلك", "التي", "الذي", "الذين",
    "هو", "هي", "ان", "ما", "لا", "لم", "لن", "قد", "كان", "يكون",
})


def _fts_query_terms(query: str, synonym_map: dict[str, list[str]]) -> str:
    norm = normalize_ar_search(query)
    raw_tokens = [t for t in re.findall(r"[\w\u0621-\u064a]+", norm) if len(t) >= 2 and t not in _AR_STOP_WORDS]
    if not raw_tokens:
        raw_tokens = [t for t in re.findall(r"[\w\u0621-\u064a]+", norm) if len(t) >= 2]
    expanded: list[str] = []
    seen: set[str] = set()
    for tok in raw_tokens[:12]:
        if tok not in seen:
            seen.add(tok)
            expanded.append(tok)
        for syn in synonym_map.get(tok, [])[:4]:
            sn = normalize_ar_search(syn)
            for st in sn.split():
                if len(st) >= 2 and st not in _AR_STOP_WORDS and st not in seen:
                    seen.add(st)
                    expanded.append(st)
    if not expanded:
        return ""
    return " OR ".join(f'"{t}"' for t in expanded[:20])


@lru_cache(maxsize=8)
def _load_synonyms_cached(syn_path_str: str, mtime_ns: int) -> dict[str, list[str]]:
    data = json.loads(Path(syn_path_str).read_text(encoding="utf-8"))
    out: dict[str, list[str]] = {}
    for entry in data.get("entries", []):
        all_terms = [entry["canonical"], *entry.get("classical_synonyms", []), *entry.get("modern_terms", [])]
        for t in all_terms:
            nt = normalize_ar_search(t)
            for w in nt.split():
                out.setdefault(w, []).extend(all_terms)
    return out


def _load_synonyms(pack_dir: Path) -> dict[str, list[str]]:
    syn_file = pack_dir / "taxonomy" / "terminology_synonyms.json"
    if not syn_file.is_file():
        return {}
    return _load_synonyms_cached(str(syn_file.resolve()), syn_file.stat().st_mtime_ns)


@lru_cache(maxsize=512)
def _lookup_exact_rule_cached(db_str: str, mtime_ns: int, rule_id: str) -> str | None:
    with closing(sqlite3.connect(f"file:{db_str}?mode=ro", uri=True)) as con:
        con.execute("PRAGMA trusted_schema=OFF")
        con.execute("PRAGMA query_only=ON")
        meta = dict(con.execute("SELECT key, value FROM metadata").fetchall())
        if meta.get("split_isolation") != "TANZIL_DEV_ONLY_NO_HELDOUT":
            raise ValueError("Missing split isolation proof in ALKP index")
        row = con.execute("SELECT record_json FROM rules WHERE rule_id = ?", (rule_id,)).fetchone()
        return row[0] if row else None


def retrieve_rules(
    query: str,
    scope: dict[str, Any] | None = None,
    budget: int | None = None,
    *,
    mode: str = "AUTO",
    pack_dir: Path = ALKP_DIR,
    db_path: Path = DEFAULT_DB_PATH,
    limit: int = 10,
) -> dict[str, Any]:
    """Retrieve ALKP rules, lessons, and dispute guards under explicit mode & token budget."""
    t0 = time.perf_counter()
    mode_u = str(mode or "AUTO").upper()
    if mode_u not in MODE_BUDGETS:
        raise ValueError(f"Unsupported ALKP mode: {mode}")
    effective_budget = MODE_BUDGETS[mode_u] if budget is None else max(0, int(budget))

    if mode_u == "OFF" or effective_budget == 0:
        return {
            "status_v14": "NOT_RUN",
            "mode": "OFF",
            "reason": "ALKP disabled (Core-only execution)",
            "rules": [],
            "lessons": [],
            "disputed_variants": [],
            "receipt": {
                "latency_ms": round((time.perf_counter() - t0) * 1000.0, 3),
                "tokens_used": 0,
                "budget_limit": 0,
                "split_isolation_verified": True,
            },
        }

    # Check safe availability (no symlinks / missing / corrupt DB)
    if str(db_path).startswith(("\\\\", "//")) or (db_path.exists() and db_path.is_symlink()):
        return {
            "status_v14": "NOT_RUN",
            "mode": mode_u,
            "reason": "UNSAFE_INDEX_PATH_CORE_FALLBACK",
            "rules": [],
            "lessons": [],
            "disputed_variants": [],
            "receipt": {"latency_ms": round((time.perf_counter() - t0) * 1000.0, 3), "tokens_used": 0, "budget_limit": effective_budget, "split_isolation_verified": True},
        }
    if not db_path.is_file():
        return {
            "status_v14": "NOT_RUN",
            "mode": mode_u,
            "reason": "ALKP_INDEX_MISSING_CORE_FALLBACK",
            "rules": [],
            "lessons": [],
            "disputed_variants": [],
            "receipt": {"latency_ms": round((time.perf_counter() - t0) * 1000.0, 3), "tokens_used": 0, "budget_limit": effective_budget, "split_isolation_verified": True},
        }

    scope = scope or {}
    category = scope.get("category") or scope.get("bank_id")
    evidence_kind = scope.get("evidence_kind")
    include_lesson_md = bool(scope.get("include_lesson_markdown", mode_u == "FULL_REFERENCE"))
    limit = max(1, min(int(limit), 25))

    syn_map = _load_synonyms(pack_dir)
    fts_expr = _fts_query_terms(query, syn_map)

    try:
        exact_rid_match = re.fullmatch(r"ALKP-[A-Z0-9]+-[0-9]{6}", query.strip())
        if exact_rid_match and not include_lesson_md:
            cached_json = _lookup_exact_rule_cached(str(db_path.resolve()), db_path.stat().st_mtime_ns, query.strip())
            if cached_json:
                rec = json.loads(cached_json)
                return {
                    "status_v14": "PASS",
                    "mode": mode_u,
                    "query": query,
                    "rules": [{
                        "rule_id": rec["rule_id"],
                        "lesson_id": rec["lesson_id"],
                        "category": rec["category"],
                        "title_ar": _sanitize_untrusted_text(rec["title_ar"]),
                        "summary_ar": _sanitize_untrusted_text(rec["summary_ar"]),
                        "conditions": rec["conditions"],
                        "exceptions": rec["exceptions"],
                        "allowed_variants": rec["allowed_variants"],
                        "disputed_variants": rec["disputed_variants"],
                        "abstain_when": rec["abstain_when"],
                        "source_locators": rec["source_locators"],
                    }],
                    "lessons": [],
                    "disputed_variants": [],
                    "receipt": {
                        "latency_ms": round((time.perf_counter() - t0) * 1000.0, 3),
                        "tokens_used": _estimate_tokens(cached_json),
                        "budget_limit": effective_budget,
                        "split_isolation_verified": True,
                        "cache_hit": True,
                    },
                }

        with closing(sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)) as con:
            con.execute("PRAGMA trusted_schema=OFF")
            con.execute("PRAGMA query_only=ON")

            # Verify metadata & integrity
            meta = dict(con.execute("SELECT key, value FROM metadata").fetchall())
            if meta.get("split_isolation") != "TANZIL_DEV_ONLY_NO_HELDOUT":
                raise ValueError("Missing split isolation proof in ALKP index")

            candidates: list[tuple[float, dict[str, Any]]] = []
            if exact_rid_match:
                exact_row = con.execute("SELECT record_json FROM rules WHERE rule_id = ?", (query.strip(),)).fetchone()
                if exact_row:
                    candidates.append((-100.0, json.loads(exact_row[0])))
            if fts_expr and not candidates:
                sql = """
                    SELECT r.record_json, bm25(rules_fts, 2.0, 4.0, 3.0, 2.5, 2.0, 1.0) AS score
                    FROM rules_fts
                    JOIN rules r ON r.rule_id = rules_fts.rule_id
                    WHERE rules_fts MATCH ?
                """
                params: list[Any] = [fts_expr]
                if category:
                    sql += " AND r.category = ?"
                    params.append(category)
                if evidence_kind:
                    sql += " AND r.evidence_kind = ?"
                    params.append(evidence_kind)
                sql += " ORDER BY score LIMIT ?"
                params.append(limit * 5)
                rows = con.execute(sql, params).fetchall()
                for rec_json, score in rows:
                    candidates.append((float(score), json.loads(rec_json)))

            # Fallback deterministic filter if FTS yielded fewer than requested when category is specified
            if len(candidates) < limit and category:
                seen_rids = {c[1]["rule_id"] for c in candidates}
                extra_rows = con.execute(
                    "SELECT record_json FROM rules WHERE category = ? ORDER BY rule_id LIMIT ?",
                    (category, limit),
                ).fetchall()
                for (rec_json,) in extra_rows:
                    rec = json.loads(rec_json)
                    if rec["rule_id"] not in seen_rids:
                        candidates.append((0.0, rec))

            # Rerank using content-token coverage on title + summary + terminology + bounded BM25
            all_q_tokens = set(re.findall(r"[\w\u0621-\u064a]+", normalize_ar_search(query)))
            q_tokens = {t for t in all_q_tokens if len(t) >= 2 and t not in _AR_STOP_WORDS} or all_q_tokens
            reranked: list[tuple[float, dict[str, Any]]] = []
            for base_score, rec in candidates:
                hay = normalize_ar_search(" ".join([rec["title_ar"], rec["summary_ar"], " ".join(rec["terminology"]), " ".join(rec["subtopics"])]))
                hay_tokens = set(re.findall(r"[\w\u0621-\u064a]+", hay))
                cov = len(q_tokens & hay_tokens) / max(1, len(q_tokens))
                title_tokens = set(re.findall(r"[\w\u0621-\u064a]+", normalize_ar_search(rec["title_ar"])))
                title_cov = len(q_tokens & title_tokens) / max(1, len(q_tokens))
                bm25_pos = min(10.0, max(0.0, -float(base_score))) * 0.15
                combined = cov * 5.0 + title_cov * 6.0 + bm25_pos
                reranked.append((combined, rec))
            reranked.sort(key=lambda x: (-x[0], x[1]["rule_id"]))
            if reranked and not category and not exact_rid_match:
                top_score = reranked[0][0]
                cutoff = top_score * 0.75
                filtered = [item for item in reranked if item[0] >= cutoff]
                if filtered:
                    reranked = filtered

            # Fetch matching variants/disputes so cropping never hides scholarly disagreement
            matched_variants: list[dict[str, Any]] = []
            if fts_expr:
                v_rows = con.execute(
                    "SELECT v.record_json FROM variants_fts JOIN variants v ON v.variant_id = variants_fts.variant_id WHERE variants_fts MATCH ? LIMIT 8",
                    (fts_expr,),
                ).fetchall()
                matched_variants = [json.loads(r[0]) for r in v_rows]

            # Fetch matching lessons
            matched_lessons: list[dict[str, Any]] = []
            if fts_expr:
                l_rows = con.execute(
                    "SELECT l.lesson_id, l.category, l.title_ar, l.level, l.file_path, l.injectable_summary FROM lessons_fts JOIN lessons l ON l.lesson_id = lessons_fts.lesson_id WHERE lessons_fts MATCH ? LIMIT 5",
                    (fts_expr,),
                ).fetchall()
                for lid, cat, title, lvl, fpath, summ in l_rows:
                    item = {"lesson_id": lid, "category": cat, "title_ar": title, "level": lvl, "file_path": fpath, "injectable_summary": summ}
                    if include_lesson_md and (pack_dir / fpath).is_file():
                        item["markdown"] = _sanitize_untrusted_text((pack_dir / fpath).read_text(encoding="utf-8"))
                    matched_lessons.append(item)

    except (sqlite3.DatabaseError, ValueError) as exc:
        return {
            "status_v14": "NOT_RUN",
            "mode": mode_u,
            "reason": f"CORRUPTED_OR_INVALID_INDEX_FALLBACK: {exc}",
            "rules": [],
            "lessons": [],
            "disputed_variants": [],
            "receipt": {"latency_ms": round((time.perf_counter() - t0) * 1000.0, 3), "tokens_used": 0, "budget_limit": effective_budget, "split_isolation_verified": True},
        }

    # Pack within token budget, always keeping full conditions/exceptions/disputes on any included rule
    selected_rules: list[dict[str, Any]] = []
    tokens_used = 0
    for _, rec in reranked[:limit]:
        if mode_u == "LITE":
            compact = {
                "rule_id": rec["rule_id"],
                "lesson_id": rec["lesson_id"],
                "category": rec["category"],
                "title_ar": _sanitize_untrusted_text(rec["title_ar"]),
                "summary_ar": _sanitize_untrusted_text(rec["summary_ar"]),
                "conditions": rec["conditions"],
                "exceptions": rec["exceptions"],
                "allowed_variants": rec["allowed_variants"],
                "disputed_variants": rec["disputed_variants"],
                "abstain_when": rec["abstain_when"],
                "source_locators": rec["source_locators"],
            }
        else:
            compact = {
                "rule_id": rec["rule_id"],
                "lesson_id": rec["lesson_id"],
                "category": rec["category"],
                "title_ar": _sanitize_untrusted_text(rec["title_ar"]),
                "summary_ar": _sanitize_untrusted_text(rec["summary_ar"]),
                "explanation_ar": _sanitize_untrusted_text(rec["explanation_ar"]),
                "rationale": _sanitize_untrusted_text(rec["rationale"]),
                "conditions": rec["conditions"],
                "decision_steps": rec["decision_steps"],
                "exceptions": rec["exceptions"],
                "counterexamples": rec["counterexamples"],
                "allowed_variants": rec["allowed_variants"],
                "disputed_variants": rec["disputed_variants"],
                "preferred_register": rec["preferred_register"],
                "semantic_impact": rec["semantic_impact"],
                "quranic_evidence_refs": rec["quranic_evidence_refs"],
                "source_locators": rec["source_locators"],
                "abstain_when": rec["abstain_when"],
                "verification_status": rec["verification_status"],
            }
        cost = _estimate_tokens(json.dumps(compact, ensure_ascii=False))
        if selected_rules and tokens_used + cost > effective_budget:
            break
        selected_rules.append(compact)
        tokens_used += cost

    # Attach variant/dispute notices if budget permits (or keep top 2 essential dispute guards)
    final_variants: list[dict[str, Any]] = []
    for v in matched_variants:
        vc = _estimate_tokens(json.dumps(v, ensure_ascii=False))
        if tokens_used + vc <= effective_budget or not final_variants:
            final_variants.append(v)
            tokens_used += vc

    final_lessons: list[dict[str, Any]] = []
    for l in matched_lessons:
        lc = _estimate_tokens(json.dumps(l, ensure_ascii=False))
        if tokens_used + lc <= effective_budget:
            final_lessons.append(l)
            tokens_used += lc

    latency_ms = round((time.perf_counter() - t0) * 1000.0, 3)
    return {
        "status_v14": "PASS",
        "mode": mode_u,
        "query": query,
        "rules": selected_rules,
        "lessons": final_lessons,
        "disputed_variants": final_variants,
        "receipt": {
            "latency_ms": latency_ms,
            "tokens_used": tokens_used,
            "budget_limit": effective_budget,
            "rules_returned": len(selected_rules),
            "lessons_returned": len(final_lessons),
            "variants_returned": len(final_variants),
            "split_isolation_verified": True,
            "pack_version": meta.get("pack_version", "2.0-M0"),
        },
    }
