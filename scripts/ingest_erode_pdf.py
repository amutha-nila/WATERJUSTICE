from __future__ import annotations

import hashlib
import json
from pathlib import Path

from pypdf import PdfReader


ROOT = Path(__file__).resolve().parents[1]
PDF = ROOT / "data" / "documents" / "erode_ddmp_2025_26.pdf"
OUTPUT = ROOT / "data" / "documents" / "erode_ddmp_2025_26_pages"
URL = "https://cdn.s3waas.gov.in/s3bca82e41ee7b0833588399b1fcd177c7/uploads/2025/06/2025061993.pdf"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def ingest():
    if not PDF.exists():
        raise FileNotFoundError(PDF)
    reader = PdfReader(str(PDF))
    OUTPUT.mkdir(parents=True, exist_ok=True)
    records = []
    for page_number, page in enumerate(reader.pages, 1):
        text = page.extract_text() or ""
        (OUTPUT / f"page_{page_number:03d}.txt").write_text(text, encoding="utf-8")
        records.append({
            "pdf_page": page_number,
            "text_chars": len(text),
            "text": text,
        })
    report = {
        "document_title": "Erode District Disaster Management Plan 2025-2026",
        "publication_year": 2025,
        "source_url": URL,
        "local_file": str(PDF),
        "sha256": sha256(PDF),
        "bytes": PDF.stat().st_size,
        "pages": len(reader.pages),
        "metadata": {str(k): str(v) for k, v in (reader.metadata or {}).items()},
        "page_character_counts": [{"pdf_page": r["pdf_page"], "text_chars": r["text_chars"]} for r in records],
    }
    (OUTPUT / "ingestion_metadata.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


if __name__ == "__main__":
    print(json.dumps(ingest(), indent=2)[:4000])
