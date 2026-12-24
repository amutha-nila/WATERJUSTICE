# PDF Ingestion Report

## Source

- URL: https://cdn.s3waas.gov.in/s3bca82e41ee7b0833588399b1fcd177c7/uploads/2025/06/2025061993.pdf
- Local file: `data/documents/erode_ddmp_2025_26.pdf`
- Size: 8,154,834 bytes
- SHA-256: `9a6a5b4a1e1ff70246c6fd1701d042a64b5b9b73c1205fea25b85535b18cc2df`

Download SHA in current ingestion metadata should be authoritative; prior
reported checksum is retained in prose only if it matches metadata.

## Extraction

- 417 PDF pages detected.
- Page-by-page text written to `data/documents/erode_ddmp_2025_26_pages/page_NNN.txt`.
- Metadata written to `ingestion_metadata.json`.
- PDF metadata available: iLovePDF producer and modification timestamp.
- The PDF title/author metadata was not embedded in the PDF metadata, so title
  and year are supplied from the official document identity rather than
  inferred from PDF metadata.

Relevant extraction included PDF page 184 text for 46 Pudur/Parisalthurai and
page 185 text for Muthampalayam/MS Mangalam. Table layout and line wrapping
require manual/source verification; extraction is not treated as flawless OCR.

The existing TXT summary remains supplementary and is not a substitute for the
PDF.
