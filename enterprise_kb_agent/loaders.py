from __future__ import annotations

from pathlib import Path
from typing import Any

from dataclasses import dataclass

from enterprise_kb_agent.security import prepare_metadata, redact_sensitive_text


SUPPORTED_SUFFIXES = {".txt", ".md", ".pdf", ".docx"}


@dataclass(frozen=True)
class RawDocument:
    page_content: str
    metadata: dict[str, Any]


def load_documents(source_dir: Path) -> list[RawDocument]:
    if not source_dir.exists():
        raise FileNotFoundError(f"知识库目录不存在: {source_dir}")

    documents: list[RawDocument] = []
    for path in sorted(source_dir.rglob("*")):
        if path.is_file() and path.suffix.lower() in SUPPORTED_SUFFIXES:
            documents.extend(load_document(path))
    return documents


def load_document(path: Path) -> list[RawDocument]:
    suffix = path.suffix.lower()
    if suffix in {".txt", ".md"}:
        return [_load_text(path)]
    if suffix == ".pdf":
        return _load_pdf(path)
    if suffix == ".docx":
        return _load_docx(path)
    raise ValueError(f"不支持的文档类型: {path.suffix}")


def _load_text(path: Path) -> RawDocument:
    raw_text = path.read_text(encoding="utf-8")
    redacted = redact_sensitive_text(raw_text)
    metadata = prepare_metadata(
        path,
        raw_text,
        {"source": str(path), "file_name": path.name, "type": path.suffix.lower()},
    )
    metadata["redaction_count"] = redacted.count
    return RawDocument(
        page_content=redacted.text,
        metadata=metadata,
    )


def _load_pdf(path: Path) -> list[RawDocument]:
    from pypdf import PdfReader

    reader = PdfReader(str(path))
    documents: list[RawDocument] = []
    for page_number, page in enumerate(reader.pages, start=1):
        text = page.extract_text() or ""
        if text.strip():
            redacted = redact_sensitive_text(text)
            metadata = prepare_metadata(
                path,
                text,
                {
                    "source": str(path),
                    "file_name": path.name,
                    "type": ".pdf",
                    "page": page_number,
                },
            )
            metadata["redaction_count"] = redacted.count
            documents.append(
                RawDocument(
                    page_content=redacted.text,
                    metadata=metadata,
                )
            )
    return documents


def _load_docx(path: Path) -> list[RawDocument]:
    from docx import Document as DocxDocument

    doc = DocxDocument(str(path))
    text = "\n".join(paragraph.text for paragraph in doc.paragraphs if paragraph.text.strip())
    if not text.strip():
        return []
    redacted = redact_sensitive_text(text)
    metadata = prepare_metadata(
        path,
        text,
        {"source": str(path), "file_name": path.name, "type": ".docx"},
    )
    metadata["redaction_count"] = redacted.count
    return [
        RawDocument(
            page_content=redacted.text,
            metadata=metadata,
        )
    ]
