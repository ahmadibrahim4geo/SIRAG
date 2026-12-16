"""Opt-in local ONNX adapter for character-level Arabic vocalization probabilities."""
import hashlib
import json
import math
import os
import unicodedata
from pathlib import Path
from typing import Protocol

from .unicode_contract import AR_BASE_RE, ORDINARY_DIACRITICS, SHADDA, canonicalize_marks

INPUT_NAME = "codepoints"
OUTPUT_NAME = "probabilities"
MAX_CODEPOINTS = 4096
MAX_MODEL_BYTES = 128 * 1024 * 1024
CODEPOINT_FORMAT = "sirag-codepoint-diacritizer-v1"
CATT_FORMAT = "catt-encoder-only-v2"
CATT_STITCHED_FORMAT = "catt-encoder-only-stitched-v2"
RAWI_FORMAT = "rawi-v2-vocab-v1"
LIBTASHKEEL_FORMAT = "libtashkeel-hints-v1"
CATT_MAX_TOKENS = 1024

# Arabic equivalents of the fixed character IDs and classifier labels in the
# published CATT EO tokenizer. IDs 0–2 are reserved, and token 3 is a space.
_CATT_LETTERS = {ch: index for index, ch in enumerate(" شؤءذإأاضعحصطىظبدفغهجكلمنةقرستثوخيزآئ", 3)}
_CATT_CLASSES = (None, None, None, "", "ُّ", "ٌّ", "َّ", "ًّ", "ِّ", "ٍّ", "ً", "ٍ", "ٌ", "َ", "ِ", "ْ", "ُ", "ّ")


class BackendUnavailable(Exception):
    pass


class DiacritizerBackend(Protocol):
    model_sha256: str

    def predict(self, text: str) -> dict[int, str]:
        """Return confident character-indexed Arabic harakat for the given bare text."""


def _valid_class(marks):
    return isinstance(marks, str) and all(ch in ORDINARY_DIACRITICS for ch in marks) and marks == canonicalize_marks(marks)


def _verified_graph(directory, filename, expected_digest):
    return _verified_asset(directory, filename, expected_digest, ".onnx", MAX_MODEL_BYTES)


def _verified_asset(directory, filename, expected_digest, suffix, limit):
    if Path(filename).name != filename or not filename.endswith(suffix):
        raise ValueError("Invalid model filename")
    model_path = directory / filename
    if model_path.is_symlink() or not model_path.is_file():
        raise ValueError("Expected a regular local model file")
    with model_path.open("rb") as stream:
        data = stream.read(limit + 1)
    if not data or len(data) > limit or hashlib.sha256(data).hexdigest() != expected_digest:
        raise ValueError("Model SHA-256 or size mismatch")
    return data


class OnnxDiacritizer:
    model_format = CODEPOINT_FORMAT

    def __init__(self, session, classes, min_probability, min_margin, model_sha256):
        self.session = session
        self.classes = classes
        self.min_probability = min_probability
        self.min_margin = min_margin
        self.model_sha256 = model_sha256

    @classmethod
    def from_environment(cls):
        configured = os.environ.get("SIRAG_DIA_ONNX_MANIFEST")
        if not configured:
            raise BackendUnavailable("MODEL_NOT_CONFIGURED")
        try:
            manifest = Path(configured)
            if (not manifest.is_absolute() or configured.startswith(("\\\\", "//")) or manifest.is_symlink()
                    or manifest.stat().st_size > 32768):
                raise ValueError("Expected a bounded local manifest")
            manifest = manifest.resolve(strict=True)
            spec = json.loads(manifest.read_text(encoding="utf-8-sig"))
            model_format = spec.get("format")
            if model_format not in (CODEPOINT_FORMAT, CATT_FORMAT, CATT_STITCHED_FORMAT, RAWI_FORMAT, LIBTASHKEEL_FORMAT):
                raise ValueError("Unsupported model contract")
            if not isinstance(spec.get("license"), str) or not spec["license"].strip():
                raise ValueError("Missing model license metadata")
            threshold, margin = spec["min_probability"], spec["min_margin"]
            if (type(threshold) not in (float, int) or not 0.5 <= threshold <= 1
                    or type(margin) not in (float, int) or not 0 < margin <= 1):
                raise ValueError("Invalid confidence thresholds")
            if model_format == CATT_FORMAT:
                hashes = (spec["encoder_sha256"], spec["decoder_sha256"])
                raw = _verified_graph(manifest.parent, spec["encoder_file"], hashes[0])
                decoder = _verified_graph(manifest.parent, spec["decoder_file"], hashes[1])
                digest = hashlib.sha256(b"".join(map(bytes.fromhex, hashes))).hexdigest()
            else:
                digest = spec["sha256"]
                raw = _verified_graph(manifest.parent, spec["model_file"], digest)
                if model_format == CODEPOINT_FORMAT:
                    classes = spec["classes"]
                    if (not isinstance(classes, list) or not 2 <= len(classes) <= 16
                            or not all(map(_valid_class, classes)) or len(set(classes)) != len(classes) or "" not in classes):
                        raise ValueError("Invalid output classes")
                elif model_format in (RAWI_FORMAT, LIBTASHKEEL_FORMAT):
                    vocab = json.loads(_verified_asset(manifest.parent, spec["vocab_file"], spec["vocab_sha256"],
                                                       ".json", 512 * 1024))
        except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
            raise BackendUnavailable("MODEL_MANIFEST_INVALID") from exc

        try:
            import onnxruntime as ort
        except ImportError as exc:
            raise BackendUnavailable("ONNX_RUNTIME_UNAVAILABLE") from exc
        if "CPUExecutionProvider" not in ort.get_available_providers():
            raise BackendUnavailable("ONNX_CPU_PROVIDER_UNAVAILABLE")
        try:
            # Load self-contained model bytes. Never load a custom operator library.
            options = ort.SessionOptions()
            options.intra_op_num_threads = 2
            session = ort.InferenceSession(raw, sess_options=options, providers=["CPUExecutionProvider"])
            if model_format == CATT_FORMAT:
                head = ort.InferenceSession(decoder, sess_options=options, providers=["CPUExecutionProvider"])
                return CattOnnxDiacritizer(session, head, threshold, margin, digest)
            if model_format == CATT_STITCHED_FORMAT:
                return CattOnnxDiacritizer(session, None, threshold, margin, digest)
            if model_format == RAWI_FORMAT:
                return RawiOnnxDiacritizer(session, vocab, threshold, margin, digest, spec["vocab_sha256"])
            if model_format == LIBTASHKEEL_FORMAT:
                return LibTashkeelOnnxDiacritizer(session, vocab, threshold, margin, digest, spec["vocab_sha256"])
            if ([(value.name, value.type) for value in session.get_inputs()] != [(INPUT_NAME, "tensor(int64)")]
                    or [output.name for output in session.get_outputs()] != [OUTPUT_NAME]):
                raise ValueError("Model input or output does not match the SIRAG contract")
        except Exception as exc:
            raise BackendUnavailable("ONNX_MODEL_LOAD_FAILED") from exc
        return cls(session, classes, threshold, margin, digest)

    def _confident_mark(self, scores):
        first, second = sorted(range(len(scores)), key=scores.__getitem__, reverse=True)[:2]
        marks = self.classes[first]
        if scores[first] >= self.min_probability and scores[first] - scores[second] >= self.min_margin and marks != SHADDA + "ْ":
            return marks
        return None

    def predict(self, text):
        if not 0 < len(text) <= MAX_CODEPOINTS:
            raise BackendUnavailable("MODEL_CONTEXT_LIMIT")
        try:
            import numpy as np

            inputs = {INPUT_NAME: np.array([[ord(ch) for ch in text]], dtype=np.int64)}
            (prediction,) = self.session.run([OUTPUT_NAME], inputs)
            if prediction.shape != (1, len(text), len(self.classes)):
                raise ValueError("Unexpected prediction dimensions")
            confident = {}
            for index, (letter, raw_scores) in enumerate(zip(text, prediction[0])):
                if not AR_BASE_RE.fullmatch(letter):
                    continue
                scores = [float(score) for score in raw_scores]
                if not all(math.isfinite(score) and 0 <= score <= 1 for score in scores) or not math.isclose(sum(scores), 1.0, abs_tol=0.001):
                    raise ValueError("Expected normalized probabilities")
                if marks := self._confident_mark(scores):
                    confident[index] = marks
            return confident
        except Exception as exc:
            raise BackendUnavailable("ONNX_MODEL_INFERENCE_FAILED") from exc


def _catt_tokens(text):
    """Map supported letters to contextual tokens and retain original offsets."""
    tokens, offsets = [], []
    separator = False
    for offset, char in enumerate(text):
        if char in "ـٰ\u0653\u0654\u0655":
            continue
        token = _CATT_LETTERS.get("ا" if char == "ٱ" else char)
        if token is None or token == 3:
            separator = bool(tokens)
            continue
        if separator:
            tokens.append(3)
            offsets.append(None)
        tokens.append(token)
        offsets.append(offset)
        separator = False
    return tokens, offsets


def _softmax(logits):
    import numpy as np

    weights = np.exp(logits - logits.max(axis=1, keepdims=True))
    return weights / weights.sum(axis=1, keepdims=True)


class CattOnnxDiacritizer(OnnxDiacritizer):
    def __init__(self, encoder, decoder, threshold, margin, digest):
        super().__init__(encoder, _CATT_CLASSES, threshold, margin, digest)
        self.decoder = decoder
        self.model_format = CATT_STITCHED_FORMAT if decoder is None else CATT_FORMAT
        if ({(item.name, item.type) for item in encoder.get_inputs()} !=
                {("src", "tensor(int64)"), ("src_mask", "tensor(bool)")}
                or len(encoder.get_outputs()) != 1
                or (decoder is not None and ([(item.name, item.type) for item in decoder.get_inputs()] !=
                    [("enc_src", "tensor(float)")] or len(decoder.get_outputs()) != 1))):
            raise ValueError("Unexpected CATT EO tensor interface")

    def predict(self, text):
        if len(text) > MAX_CODEPOINTS:
            raise BackendUnavailable("MODEL_CONTEXT_LIMIT")
        tokens, offsets = _catt_tokens(text)
        if not tokens:
            return {}
        if len(tokens) > CATT_MAX_TOKENS:
            raise BackendUnavailable("MODEL_CONTEXT_LIMIT")
        try:
            import numpy as np

            count = len(tokens)
            (logits,) = self.session.run(None, {"src": np.asarray([tokens], dtype=np.int64),
                                                 "src_mask": np.ones((1, 1, count, count), dtype=bool)})
            if self.decoder is not None:
                (logits,) = self.decoder.run(None, {"enc_src": logits})
            if logits.shape != (1, count, len(self.classes)) or not np.isfinite(logits).all():
                raise ValueError("Unexpected CATT logits")
            predictions = {}
            for offset, scores in zip(offsets, _softmax(logits[0])):
                if offset is not None and (marks := self._confident_mark(scores)):
                    predictions[offset] = marks
            return predictions
        except Exception as exc:
            raise BackendUnavailable("ONNX_MODEL_INFERENCE_FAILED") from exc


class RawiOnnxDiacritizer(OnnxDiacritizer):
    model_format = RAWI_FORMAT

    def __init__(self, session, vocab, threshold, margin, digest, vocab_digest):
        self.characters = vocab["char_to_idx"]
        labels = vocab["diac_to_idx"]
        if (not isinstance(self.characters, dict) or not 2 <= len(self.characters) <= 8192
                or not all(type(index) is int and index >= 0 for index in self.characters.values())
                or "<UNK>" not in self.characters or not isinstance(labels, dict) or not 2 <= len(labels) <= 256
                or not all(type(index) is int for index in labels.values())
                or set(labels.values()) != set(range(len(labels)))):
            raise ValueError("Unexpected Rawi vocabulary")
        projected = [canonicalize_marks("".join(ch for ch in label if ch in ORDINARY_DIACRITICS))
                     for label in sorted(labels, key=labels.__getitem__)]
        classes = tuple(dict.fromkeys(projected))
        self.groups = [[index for index, value in enumerate(projected) if value == label] for label in classes]
        self.vocab_sha256 = vocab_digest
        self.label_count = len(labels)
        if (len(classes) < 2 or [(item.name, item.type) for item in session.get_inputs()] != [("input", "tensor(int64)")]
                or [item.name for item in session.get_outputs()] != ["output"]):
            raise ValueError("Unexpected Rawi tensor interface")
        super().__init__(session, classes, threshold, margin, digest)

    def predict(self, text):
        if len(text) > MAX_CODEPOINTS:
            raise BackendUnavailable("MODEL_CONTEXT_LIMIT")
        tokens, offsets = [], []
        for offset, char in enumerate(text):
            for base in unicodedata.normalize("NFD", char):
                if unicodedata.category(base) not in ("Mn", "So"):
                    tokens.append(self.characters.get(base, self.characters["<UNK>"]))
                    offsets.append(offset if AR_BASE_RE.fullmatch(char) else None)
        if not tokens:
            return {}
        try:
            import numpy as np

            (logits,) = self.session.run(["output"], {"input": np.asarray([tokens], dtype=np.int64)})
            if logits.shape != (1, len(tokens), self.label_count) or not np.isfinite(logits).all():
                raise ValueError("Unexpected Rawi logits")
            probability = _softmax(logits[0])
            # Marginalize orthographic marks so the model can never rewrite hamza or dagger alef.
            sums = np.stack([probability[:, group].sum(axis=1) for group in self.groups], axis=1)
            predictions = {}
            for offset, scores in zip(offsets, sums):
                if offset is not None and (marks := self._confident_mark(scores)):
                    predictions[offset] = marks
            return predictions
        except Exception as exc:
            raise BackendUnavailable("ONNX_MODEL_INFERENCE_FAILED") from exc


class LibTashkeelOnnxDiacritizer(OnnxDiacritizer):
    model_format = LIBTASHKEEL_FORMAT

    def __init__(self, session, vocab, threshold, margin, digest, vocab_digest):
        self.characters = vocab["input"]
        targets = vocab["target"]
        self.empty_hint = vocab["hint"][""]
        self.vocab_sha256 = vocab_digest
        if (not isinstance(self.characters, dict) or not {" ", "#"} <= self.characters.keys()
                or not all(type(index) is int and index >= 0 for index in self.characters.values())
                or type(self.empty_hint) is not int or self.empty_hint < 0
                or not isinstance(targets, dict) or set(targets.values()) != set(range(15))
                or targets.get("_") != 0 or targets.get("") != 1
                or any(mark != "_" and not _valid_class(mark) for mark in targets)
                or {(item.name, item.type) for item in session.get_inputs()} !=
                {("char_inputs", "tensor(int64)"), ("diac_inputs", "tensor(int64)"), ("input_lengths", "tensor(int64)")}
                or not any(item.name == "logits" and item.type == "tensor(float)" for item in session.get_outputs())):
            raise ValueError("Unexpected libtashkeel tensor or vocabulary interface")
        labels = [None if label == "_" else label for label in sorted(targets, key=targets.__getitem__)]
        super().__init__(session, labels, threshold, margin, digest)

    def predict(self, text):
        if len(text) > MAX_CODEPOINTS:
            raise BackendUnavailable("MODEL_CONTEXT_LIMIT")
        tokens, offsets = [], []
        for offset, char in enumerate(text):
            if char in ORDINARY_DIACRITICS or unicodedata.category(char) == "Mn":
                continue
            key = "#" if char.isdecimal() else " " if char.isspace() else char
            if key in self.characters:
                tokens.append(self.characters[key])
                offsets.append(offset if AR_BASE_RE.fullmatch(char) else None)
        if not tokens:
            return {}
        try:
            import numpy as np

            size = len(tokens)
            # This export names the already normalized softmax output "logits".
            (probabilities,) = self.session.run(["logits"], {"char_inputs": np.array([tokens], dtype=np.int64),
                                                              "diac_inputs": np.full((1, size), self.empty_hint, dtype=np.int64),
                                                              "input_lengths": np.array([size], dtype=np.int64)})
            if (probabilities.shape != (1, size, len(self.classes)) or not np.isfinite(probabilities).all()
                    or np.any(probabilities < 0) or np.any(probabilities > 1)
                    or not np.allclose(probabilities.sum(axis=2), 1, atol=0.001)):
                raise ValueError("Unexpected libtashkeel probabilities")
            predictions = {}
            for offset, scores in zip(offsets, probabilities[0]):
                if offset is not None and (marks := self._confident_mark(scores)):
                    predictions[offset] = marks
            return predictions
        except Exception as exc:
            raise BackendUnavailable("ONNX_MODEL_INFERENCE_FAILED") from exc
