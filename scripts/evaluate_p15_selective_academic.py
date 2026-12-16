"""Reproducible Phase 15 benchmark for Full (D4/D5) and Selective Academic (D1/D2) Arabic diacritization."""

from __future__ import annotations

import argparse
import bz2
import hashlib
import json
import os
import re
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from .diacritization.neural_backend import BackendUnavailable, OnnxDiacritizer
from .diacritization.selective_engine import apply_mode_diacritization
from .diacritization.unicode_contract import ORDINARY_DIACRITICS, split_grapheme_clusters, strip_word_marks

ROOT = Path(__file__).resolve().parents[1]


def score_full_reference_paragraphs(
    paragraphs: list[str], *, mode: str = "D4", backend: str = "hybrid_neural_guarded", neural_backend: Any = None
) -> dict[str, Any]:
    """Evaluate exact diacritic placement against fully vocalized reference paragraphs."""
    counts = Counter()
    for idx, ref in enumerate(paragraphs):
        bare = strip_word_marks(ref)
        brief = {"mode": mode, "backend": backend}
        res = apply_mode_diacritization(bare, brief, neural_backend=neural_backend)
        out = res["output_text"]
        if strip_word_marks(out) != bare:
            counts["base_character_errors"] += 1
            continue
        for rt, ot in zip(ref.split(), out.split()):
            if strip_word_marks(rt) != strip_word_marks(ot):
                continue
            rc = [frozenset(x) & ORDINARY_DIACRITICS for x in split_grapheme_clusters(rt)]
            oc = [frozenset(x) & ORDINARY_DIACRITICS for x in split_grapheme_clusters(ot)]
            counts["words"] += 1
            if rc != oc:
                counts["word_errors"] += 1
            for pos_i, (r_m, o_m) in enumerate(zip(rc, oc)):
                is_fin = pos_i == len(rc) - 1
                pfx = "fin_" if is_fin else "int_"
                counts[pfx + "ref"] += bool(r_m)
                counts[pfx + "pred"] += bool(o_m)
                counts[pfx + "cov"] += bool(r_m and o_m)
                counts[pfx + "ok"] += bool(o_m and o_m == r_m)
                if not is_fin:
                    counts["letters_nocase"] += 1
                    if r_m != o_m:
                        counts["err_nocase"] += 1
    return {
        "paragraphs": len(paragraphs),
        "words": counts["words"],
        "base_character_errors": counts["base_character_errors"],
        "internal_precision": round(counts["int_ok"] / max(1, counts["int_pred"]), 4),
        "internal_coverage": round(counts["int_cov"] / max(1, counts["int_ref"]), 4),
        "final_precision": round(counts["fin_ok"] / max(1, counts["fin_pred"]), 4),
        "final_coverage": round(counts["fin_cov"] / max(1, counts["fin_ref"]), 4),
        "der_no_case": round(counts["err_nocase"] / max(1, counts["letters_nocase"]), 4),
    }


def score_selective_academic_paragraphs(paragraphs: list[str], *, mode: str = "D1") -> dict[str, Any]:
    """Evaluate selective academic mode (base invariance, existing-mark preservation, and selective vocalization)."""
    counts = Counter()
    for para in paragraphs:
        res = apply_mode_diacritization(para, {"mode": mode, "backend": "selective_safe", "preserve_existing_marks": True})
        out = res["output_text"]
        counts["paragraphs"] += 1
        if strip_word_marks(out) != strip_word_marks(para):
            counts["base_character_errors"] += 1
        for orig_tok, new_tok in zip(para.split(), out.split()):
            if strip_word_marks(orig_tok) != strip_word_marks(new_tok):
                continue
            counts["words"] += 1
            had_marks = any(ch in ORDINARY_DIACRITICS for ch in orig_tok)
            has_marks_now = any(ch in ORDINARY_DIACRITICS for ch in new_tok)
            if had_marks:
                counts["previously_marked_words"] += 1
                if orig_tok == new_tok:
                    counts["preserved_existing_exact"] += 1
            elif has_marks_now:
                counts["newly_disambiguated_words"] += 1
        counts["abstained_tokens"] += len(res.get("abstained_tokens", []))
    return {
        "mode": mode,
        "paragraphs": counts["paragraphs"],
        "words": counts["words"],
        "base_character_errors": counts["base_character_errors"],
        "previously_marked_words": counts["previously_marked_words"],
        "existing_mark_exact_preservation_rate": round(
            counts["preserved_existing_exact"] / max(1, counts["previously_marked_words"]), 4
        )
        if counts["previously_marked_words"]
        else 1.0,
        "newly_disambiguated_words": counts["newly_disambiguated_words"],
        "abstained_tokens": counts["abstained_tokens"],
    }


def inspect_tx05_bz2_sample(bz2_path: Path, *, max_sentences: int = 500) -> dict[str, Any]:
    """Read bounded prefix sentences directly from external Sprakbanken TX05 XML.bz2 without decompressing full corpus."""
    if not bz2_path.is_file():
        return {"status": "CACHE_ABSENT", "sentences": []}
    sentences: list[str] = []
    texts_seen = 0
    buf = ""
    s_re = re.compile(r"<sentence\b[^>]*>(.*?)</sentence>", re.S)
    w_re = re.compile(r"<(?:w|token)\b[^>]*>([^<]+)</(?:w|token)>")
    meta: dict[str, Any] = {"file_bytes_on_disk": bz2_path.stat().st_size}
    text_samples = 0
    dec = bz2.BZ2Decompressor()
    with bz2_path.open("rb") as stream:
        while len(sentences) < max_sentences:
            raw_chunk = stream.read(131072)
            if not raw_chunk:
                break
            try:
                buf += dec.decompress(raw_chunk).decode("utf-8", errors="replace")
            except EOFError:
                break
            texts_seen += buf.count("<text")
            while m := s_re.search(buf):
                block = m.group(1)
                buf = buf[m.end():]
                words = [w.strip() for w in w_re.findall(block) if w.strip()]
                if not words:
                    plain = " ".join(re.sub(r"<[^>]+>", " ", block).split())
                    sent = plain
                else:
                    sent = " ".join(words)
                if sent:
                    sentences.append(sent)
                    if any(ch in ORDINARY_DIACRITICS for ch in sent):
                        text_samples += 1
                    if len(sentences) >= max_sentences:
                        break
            if len(buf) > 1_000_000:
                buf = buf[-200_000:]
    return {
        "status": "SAMPLED_FROM_PREFIX",
        "license": "CC-BY-4.0 (Sprakbanken / The Arabic E-Book Corpus TX05)",
        **meta,
        "sampled_sentences": len(sentences),
        "sentences_with_natural_diacritics": text_samples,
        "natural_diacritic_sentence_ratio": round(text_samples / max(1, len(sentences)), 4),
        "sentences": sentences,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--amazon-docx", type=Path, help="Path to full-diacritized geographic DOCX")
    parser.add_argument("--tx05-bz2", type=Path, help="Path to external TX05 arabic-ebooks XML.bz2 cache")
    parser.add_argument("--tx05-max-sentences", type=int, default=400)
    parser.add_argument("--use-onnx", action="store_true", help="Include CATT D4 hybrid ONNX run")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()

    result: dict[str, Any] = {
        "schema_version": 1,
        "observed_at": datetime.now(UTC).isoformat(),
        "status_v14": "PARTIAL",
    }
    neural = None
    if args.use_onnx:
        try:
            neural = OnnxDiacritizer.from_environment()
        except BackendUnavailable as exc:
            result["onnx_status"] = f"UNAVAILABLE:{exc}"

    if args.amazon_docx:
        import docx

        docx_path = args.amazon_docx.resolve(strict=True)
        d = docx.Document(docx_path)
        paras = [p.text.strip() for p in d.paragraphs if p.text.strip()]
        bare_paras = [strip_word_marks(p) for p in paras]
        result["amazon_basin_diagnostic"] = {
            "source_file": docx_path.name,
            "source_sha256": hashlib.sha256(docx_path.read_bytes()).hexdigest(),
            "rules_d5_full": score_full_reference_paragraphs(paras, mode="D5_FULL", backend="morph_rule_enhanced"),
            "selective_d1_preserve": score_selective_academic_paragraphs(paras, mode="D1"),
            "selective_d1_from_bare": score_selective_academic_paragraphs(bare_paras, mode="D1"),
        }
        if neural is not None:
            result["amazon_basin_diagnostic"]["hybrid_d4_catt"] = score_full_reference_paragraphs(
                paras, mode="D4", backend="hybrid_neural_guarded", neural_backend=neural
            )
    if args.tx05_bz2:
        sample = inspect_tx05_bz2_sample(args.tx05_bz2.resolve(strict=True), max_sentences=args.tx05_max_sentences)
        sents = sample.pop("sentences", [])
        result["tx05_arabic_ebooks_diagnostic"] = {
            **sample,
            "selective_d1": score_selective_academic_paragraphs(sents, mode="D1"),
        }
    args.out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"written": str(args.out), "keys": list(result.keys())}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
