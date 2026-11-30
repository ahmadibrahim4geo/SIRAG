# Local PDF corpus coverage / جرد الوثائق العلمية

Plan §4.5, T15/T49/T50: inspect an explicitly authorized directory, record blocked/uninspected files, physical pages, source hashes, text availability and bounded optional text. Encrypted PDFs blocked; symlinks excluded; source text untrusted.

```sh
python scripts/pdf_corpus.py "authorized research folder" --max-files 200 --max-total-pages 2000
python scripts/pdf_corpus.py "authorized research folder" --include-text --max-chars 500000
python scripts/pdf_corpus.py "authorized research folder" --include-text --ocr-authorized --ocr-language ara --max-ocr-pages 10
```

OCR only on image-only pages, with explicit approval and existing local Tesseract executable/language data. No automatic installation, network or OCR on extracted text. Review text visually especially Arabic, numbers and formulas. Missing language, timeout or pixel cap BLOCKED. Actual OCR recognition quality remains untested. The 100-PDF synthetic fixture exercises image-only and encrypted cases, bounds, Arabic paths, untrusted text and original integrity. Structural contract tests check ten schemas and 101 draft cards. Neither structural validation nor extraction is scientific review.
