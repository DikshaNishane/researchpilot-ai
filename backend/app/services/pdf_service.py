import hashlib
from pathlib import Path
import re
from typing import List, Optional, Tuple
import uuid

from fastapi import UploadFile
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.exceptions import AppError
from app.models.paper import ExtractedSection, Paper, PaperAuthor, ProjectPaper, UploadedDocument
from app.rag.retriever import index_document_chunks
from app.utils.text import extract_keywords_from_text, normalize_title, safe_filename

HEADING_RE = re.compile(
    r"^(?:\d+(?:\.\d+)*[\.\s]+)?(abstract|introduction|related work|literature review|background|methodology|methods|materials and methods|experiments|experimental setup|results|evaluation|discussion|limitations|future work|conclusion|conclusions|references|bibliography|acknowledg(?:e)?ments)\s*:?\s*$",
    re.IGNORECASE,
)


def _extract_pdf_pages(file_path: Path) -> Tuple[int, List[Tuple[int, str]], int, Optional[str]]:
    """
    Extract text page-by-page using PyMuPDF (fitz) with pypdf fallback.
    Returns: (page_count, [(page_num, text)], tables_detected, inferred_title)
    """
    try:
        import pymupdf as fitz  # PyMuPDF

        doc = fitz.open(str(file_path))
        if doc.is_encrypted:
            doc.close()
            raise AppError("Encrypted/password-protected PDFs are not supported.", code="pdf_encrypted", status_code=400)

        pages: List[Tuple[int, str]] = []
        tables_count = 0
        inferred_title: Optional[str] = None
        meta_title = (doc.metadata or {}).get("title")
        if meta_title and len(meta_title.strip()) >= 5:
            inferred_title = meta_title.strip()[:300]

        for idx in range(len(doc)):
            page = doc[idx]
            text = page.get_text("text") or ""
            pages.append((idx + 1, text))
            try:
                if hasattr(page, "find_tables"):
                    found = page.find_tables()
                    if found and hasattr(found, "tables"):
                        tables_count += len(found.tables)
            except Exception:
                pass
        page_count = len(doc)
        doc.close()

        if not inferred_title and pages and pages[0][1]:
            first_lines = [ln.strip() for ln in pages[0][1].splitlines() if len(ln.strip()) >= 12]
            if first_lines:
                inferred_title = first_lines[0][:280]
        return page_count, pages, tables_count, inferred_title
    except AppError:
        raise
    except (ImportError, OSError):
        pass
    except Exception as exc:
        raise AppError(f"Could not parse PDF file: {exc}", code="corrupt_pdf", status_code=400)

    # Fallback: pypdf
    try:
        from pypdf import PdfReader

        reader = PdfReader(str(file_path))
        if reader.is_encrypted:
            raise AppError("Encrypted/password-protected PDFs are not supported.", code="pdf_encrypted", status_code=400)
        pages = []
        for idx, page in enumerate(reader.pages):
            pages.append((idx + 1, page.extract_text() or ""))
        inferred_title = None
        if reader.metadata and reader.metadata.title:
            inferred_title = str(reader.metadata.title).strip()[:300]
        if not inferred_title and pages and pages[0][1]:
            lines = [ln.strip() for ln in pages[0][1].splitlines() if len(ln.strip()) >= 12]
            if lines:
                inferred_title = lines[0][:280]
        return len(pages), pages, 0, inferred_title
    except AppError:
        raise
    except Exception as exc:
        raise AppError(f"Could not parse PDF file: {exc}", code="corrupt_pdf", status_code=400)


def _segment_sections(pages: List[Tuple[int, str]]) -> Tuple[List[dict], List[Tuple[int, str, Optional[str]]]]:
    sections: List[dict] = []
    page_section_tuples: List[Tuple[int, str, Optional[str]]] = []

    current_title = "Front Matter"
    current_start = 1
    current_lines: List[str] = []

    for page_num, text in pages:
        page_buf: List[str] = []
        active_page_section = current_title
        for raw_line in text.splitlines():
            line = raw_line.strip()
            if not line:
                continue
            match = HEADING_RE.match(line)
            if match and len(line) <= 80:
                if current_lines:
                    body = "\n".join(current_lines).strip()
                    if len(body) >= 30:
                        sections.append(
                            {
                                "section_title": current_title,
                                "content": body[:16000],
                                "page_start": current_start,
                                "page_end": page_num,
                            }
                        )
                current_title = line.title()[:120]
                active_page_section = current_title
                current_start = page_num
                current_lines = []
            else:
                current_lines.append(line)
                page_buf.append(line)
        if page_buf:
            page_section_tuples.append((page_num, "\n".join(page_buf), active_page_section))

    if current_lines:
        body = "\n".join(current_lines).strip()
        if len(body) >= 30:
            sections.append(
                {
                    "section_title": current_title,
                    "content": body[:16000],
                    "page_start": current_start,
                    "page_end": pages[-1][0] if pages else current_start,
                }
            )

    return sections, page_section_tuples


def _try_ocr_hint() -> bool:
    import shutil
    return shutil.which("tesseract") is not None


async def process_pdf_upload(
    db: Session,
    *,
    owner_id: str,
    upload: UploadFile,
    project_id: Optional[str] = None,
    existing_paper_id: Optional[str] = None,
) -> Tuple[UploadedDocument, Paper, bool]:
    """
    Validate, securely store, extract, section, chunk, and embed an uploaded PDF.
    Returns (document, paper, is_duplicate).
    """
    filename = upload.filename or "document.pdf"
    if not filename.lower().endswith(".pdf"):
        raise AppError("Only PDF files (.pdf) are allowed.", code="invalid_file_type", status_code=400)

    data = await upload.read()
    if not data:
        raise AppError("Uploaded file is empty.", code="empty_file", status_code=400)
    if len(data) > settings.max_upload_bytes:
        raise AppError(
            f"File exceeds the maximum allowed size of {settings.max_upload_mb} MB.",
            code="file_too_large",
            status_code=413,
        )
    if not data[:5].startswith(b"%PDF-"):
        raise AppError("Invalid PDF signature. The file does not appear to be a valid PDF.", code="invalid_pdf_magic", status_code=400)

    sha256 = hashlib.sha256(data).hexdigest()

    # Duplicate check scoped to the same user
    dup = (
        db.query(UploadedDocument)
        .filter(UploadedDocument.owner_id == owner_id, UploadedDocument.sha256_hash == sha256)
        .first()
    )
    if dup:
        paper = db.query(Paper).filter(Paper.id == dup.paper_id).first()
        if paper and project_id:
            link = (
                db.query(ProjectPaper)
                .filter(ProjectPaper.project_id == project_id, ProjectPaper.paper_id == paper.id)
                .first()
            )
            if not link:
                db.add(ProjectPaper(project_id=project_id, paper_id=paper.id, screening_status="included"))
                db.commit()
        return dup, paper, True

    user_dir = settings.upload_path / owner_id
    user_dir.mkdir(parents=True, exist_ok=True)
    stored_name = f"{uuid.uuid4().hex}_{safe_filename(filename)}"
    storage_path = user_dir / stored_name
    storage_path.write_bytes(data)

    page_count, pages, tables_count, inferred_title = _extract_pdf_pages(storage_path)
    full_text = "\n".join(t for _, t in pages)
    word_count = len(full_text.split())
    needs_ocr = page_count > 0 and word_count < 40

    sections, page_section_tuples = _segment_sections(pages)
    abstract_text = None
    for s in sections:
        if "abstract" in s["section_title"].lower():
            abstract_text = s["content"][:3000]
            break

    paper: Optional[Paper] = None
    if existing_paper_id:
        paper = db.query(Paper).filter(Paper.id == existing_paper_id, Paper.owner_id == owner_id).first()
    if not paper:
        title = inferred_title or Path(filename).stem.replace("_", " ").replace("-", " ").strip()
        paper = Paper(
            owner_id=owner_id,
            title=title[:500],
            normalized_title=normalize_title(title),
            abstract=abstract_text,
            source="upload",
            has_full_text=not needs_ocr,
            record_type="full_text" if not needs_ocr else "metadata",
            is_open_access=None,
            keywords=extract_keywords_from_text(full_text[:6000], top_k=6),
            raw_metadata={"uploaded_filename": filename},
        )
        db.add(paper)
        db.flush()
        db.add(PaperAuthor(paper_id=paper.id, name="Uploaded Document Author (verify metadata)", position=0))
    else:
        if not needs_ocr:
            paper.has_full_text = True
            paper.record_type = "full_text"
        if abstract_text and not paper.abstract:
            paper.abstract = abstract_text

    if project_id:
        exists_link = (
            db.query(ProjectPaper)
            .filter(ProjectPaper.project_id == project_id, ProjectPaper.paper_id == paper.id)
            .first()
        )
        if not exists_link:
            db.add(ProjectPaper(project_id=project_id, paper_id=paper.id, screening_status="included"))

    extraction_status = "needs_ocr" if needs_ocr else "completed"
    extraction_error = None
    if needs_ocr:
        ocr_avail = _try_ocr_hint()
        extraction_error = (
            "Very little selectable text detected (likely a scanned PDF). "
            + ("OCR is available via Tesseract." if ocr_avail else "Install Tesseract OCR for scanned PDF extraction.")
        )

    doc_model = UploadedDocument(
        owner_id=owner_id,
        project_id=project_id,
        paper_id=paper.id,
        original_filename=filename[:260],
        stored_filename=stored_name,
        storage_path=str(storage_path),
        mime_type="application/pdf",
        file_size_bytes=len(data),
        sha256_hash=sha256,
        page_count=page_count,
        word_count=word_count,
        extraction_status=extraction_status,
        extraction_error=extraction_error,
        detected_tables_count=tables_count,
        needs_ocr=needs_ocr,
    )
    db.add(doc_model)
    db.flush()

    for idx, sec in enumerate(sections):
        db.add(
            ExtractedSection(
                paper_id=paper.id,
                document_id=doc_model.id,
                section_title=sec["section_title"],
                content=sec["content"],
                page_start=sec["page_start"],
                page_end=sec["page_end"],
                order_index=idx,
            )
        )
    db.commit()
    db.refresh(doc_model)
    db.refresh(paper)

    if not needs_ocr and page_section_tuples:
        await index_document_chunks(
            db,
            paper=paper,
            document_id=doc_model.id,
            page_texts=page_section_tuples,
        )

    return doc_model, paper, False
