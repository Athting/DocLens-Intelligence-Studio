# Limitations

- Visual interpretation requires a compatible vision model. Local mode handles labelled bars and some explicit relationships.
- Reading order uses whitespace gutters. Rotated pages, irregular layouts and nested tables can still need manual review.
- Merged cells are represented as spans and logical grids. Continuation detection uses page position and column counts, so unusual tables can be linked incorrectly or missed.
- OCR requires Tesseract and defaults to English. Handwriting and low-resolution scans can fail.
- Chart values inferred from geometry are estimates. Model transcriptions and verification can still be wrong.
- Retrieval uses lexical overlap and hashed vectors and can miss paraphrases. It ranks elements in memory.
- Evaluation uses authored fixtures and keyword scoring. Broader human-reviewed testing remains useful.
- Streaming reports tool events and the final result. Model calls emit their next event when the call completes.
- Large documents require more disk and processing time. Upload and page limits are configurable.
- Existing documents need **Reprocess** in the library to apply newer extraction logic. Reprocessing keeps the PDF and replaces extracted pages and saved answers.
