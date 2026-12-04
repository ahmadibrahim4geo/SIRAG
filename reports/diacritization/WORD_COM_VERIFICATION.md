# Word COM & Multi-Format Document Verification Report

- **Verification Date:** `2026-12-04`
- **Microsoft Word 16 COM (`C:\Program Files\Microsoft Office\root\Office16\WINWORD.EXE`):** `PASS` (`test_microsoft_word_com_opens_and_exports_diacritized_docx` exported diacritized Arabic + `EPSG:32636` DOCX -> PDF via `ExportAsFixedFormat(..., 17)` and verified extracted text via `pymupdf`).
- **DOCX OOXML Structural Integrity:** `PASS` (`test_docx_preserves_original_hyperlinks_fields_equations_and_tables` verified `SHA-256` immutability of input, preservation of `w:hyperlink`, `$NDVI=(NIR-R)/(NIR+R)$`, and `EPSG:32636`).
- **PDF & Image-Only Scanned Warning:** `PASS` (`extract_pdf_for_dia` read text PDFs cleanly and flagged image-only page `[1]` with explicit OCR warning).
- **TXT / MD / HTML / CSV / XLSX:** `PASS` (`process_markdown`, `process_html_text`, `process_csv_file`, `process_xlsx_copy` verified formula `=SUM(C1:C5)` and `EPSG:32636` preservation).
- **LibreOffice (`soffice`):** `NOT_RUN` (binary absent from PATH on validation Windows host).
- **Tesseract OCR:** `NOT_RUN` (OCR engine not installed; scanned PDFs emit explicit warning).
