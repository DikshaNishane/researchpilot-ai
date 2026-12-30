import csv
from datetime import datetime, timezone
import io
from pathlib import Path
from typing import Dict, List, Optional, Tuple
import uuid

from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.analysis import (
    GeneratedReport,
    LiteratureReview,
    PaperComparison,
    ResearchGapSuggestion,
    ResearchSummary,
)
from app.models.paper import Paper, ProjectPaper
from app.models.project import ResearchProject
from app.services.citation_service import format_apa, format_bibtex, format_ieee, format_ris


def _get_project_papers(db: Session, project_id: str) -> List[Paper]:
    return (
        db.query(Paper)
        .join(ProjectPaper, ProjectPaper.paper_id == Paper.id)
        .filter(ProjectPaper.project_id == project_id)
        .order_by(Paper.publication_year.desc().nullslast())
        .all()
    )


def _get_summaries_map(db: Session, project_id: str) -> Dict[str, ResearchSummary]:
    rows = db.query(ResearchSummary).filter(ResearchSummary.project_id == project_id).all()
    return {s.paper_id: s for s in rows}


def _short_authors(paper: Paper) -> str:
    if not paper.authors:
        return "Unlisted"
    first = paper.authors[0].name
    if len(paper.authors) == 1:
        return f"{first}"
    return f"{first} et al."


def _build_report_payload(
    db: Session,
    project: ResearchProject,
    report_type: str,
) -> Dict:
    papers = _get_project_papers(db, project.id)
    summaries = _get_summaries_map(db, project.id)
    gaps = (
        db.query(ResearchGapSuggestion)
        .filter(ResearchGapSuggestion.project_id == project.id)
        .order_by(ResearchGapSuggestion.created_at.desc())
        .all()
    )
    comp = (
        db.query(PaperComparison)
        .filter(PaperComparison.project_id == project.id)
        .order_by(PaperComparison.created_at.desc())
        .first()
    )
    review = (
        db.query(LiteratureReview)
        .filter(LiteratureReview.project_id == project.id)
        .order_by(LiteratureReview.updated_at.desc())
        .first()
    )

    disclaimer = (
        "Scope & Transparency Notice: AI-assisted summaries, synthesis, and research gap suggestions "
        "are strictly bounded by the academic sources, date filters, and accessible text in this project. "
        "Suggested research gaps are NOT proven novel discoveries. Verify every citation before publication."
    )

    date_str = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    full_text_count = sum(1 for p in papers if p.has_full_text)
    oa_count = sum(1 for p in papers if p.is_open_access is True)

    # Numbered citation index [1]..[N]
    lit_table_rows: List[List[str]] = []
    for idx, p in enumerate(papers, start=1):
        s = summaries.get(p.id)
        method = (s.methodology if s and s.methodology else "Not extracted yet")[:160]
        findings = "; ".join(s.key_findings[:2])[:180] if s and s.key_findings else (p.abstract[:160] if p.abstract else "See source")
        lims = "; ".join(s.limitations[:2])[:140] if s and s.limitations else "Not stated"
        ident = p.doi or p.arxiv_id or p.source
        lit_table_rows.append(
            [
                f"[{idx}]",
                f"{p.title[:110]}",
                f"{_short_authors(p)} ({p.publication_year or 'n.d.'})",
                f"{p.source.upper()}\n{ident[:48]}",
                method,
                findings,
                lims,
            ]
        )

    gap_table_rows: List[List[str]] = [
        [
            g.category.title(),
            g.title[:100],
            f"{g.confidence_level.title()} ({round(g.evidence_coverage_score * 100)}%)",
            (g.literature_limitations or g.explanation)[:150],
            (g.proposed_direction or "Further empirical study")[:150],
        ]
        for g in gaps
    ]

    ieee_refs = [format_ieee(p, idx) for idx, p in enumerate(papers, start=1)]
    apa_refs = [format_apa(p) for p in papers]

    titles = {
        "literature_review": f"{project.title} — Literature Review Report",
        "comparison_matrix": f"{project.title} — Comparison Matrix Report",
        "research_gaps": f"{project.title} — Research Gap Analysis Report",
        "questions_objectives": f"{project.title} — Research Questions & Objectives",
    }

    return {
        "title": titles.get(report_type, titles["literature_review"]),
        "report_type": report_type,
        "date_str": date_str,
        "meta_rows": [
            ["Project Domain", project.domain or "General Research", "Date Generated", date_str],
            ["Total Papers", str(len(papers)), "Full-Text / Open Access", f"{full_text_count} full-text / {oa_count} OA"],
            ["Year Range", f"{project.year_from or 'Any'} – {project.year_to or 'Any'}", "Suggested Gaps", str(len(gaps))],
        ],
        "disclaimer": disclaimer,
        "papers": papers,
        "summaries": summaries,
        "review": review,
        "comp": comp,
        "gaps": gaps,
        "lit_table_rows": lit_table_rows,
        "gap_table_rows": gap_table_rows,
        "ieee_refs": ieee_refs,
        "apa_refs": apa_refs,
    }


def _esc(text: str) -> str:
    return (
        str(text or "")
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace("\n", "<br/>")
    )


def generate_pdf_bytes_rich(data: Dict) -> bytes:
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import LETTER, landscape
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.lib.units import inch
    from reportlab.platypus import (
        Paragraph,
        SimpleDocTemplate,
        Spacer,
        Table,
        TableStyle,
    )

    buf = io.BytesIO()
    # Landscape gives plenty of horizontal room for literature review & comparison tables!
    page_size = landscape(LETTER)
    doc = SimpleDocTemplate(
        buf,
        pagesize=page_size,
        leftMargin=0.55 * inch,
        rightMargin=0.55 * inch,
        topMargin=0.6 * inch,
        bottomMargin=0.55 * inch,
    )
    styles = getSampleStyleSheet()
    title_st = ParagraphStyle("RPTitle", parent=styles["Title"], fontName="Helvetica-Bold", fontSize=18, textColor=colors.HexColor("#0B1F3A"), spaceAfter=4, alignment=0)
    sub_st = ParagraphStyle("RPSub", parent=styles["Normal"], fontName="Helvetica", fontSize=9, textColor=colors.HexColor("#475569"), spaceAfter=10)
    h2_st = ParagraphStyle("RPH2", parent=styles["Heading2"], fontName="Helvetica-Bold", fontSize=12.5, textColor=colors.HexColor("#1D4ED8"), spaceBefore=14, spaceAfter=6)
    body_st = ParagraphStyle("RPBody", parent=styles["BodyText"], fontName="Helvetica", fontSize=9.2, leading=13, textColor=colors.HexColor("#1E293B"), spaceAfter=6)
    note_st = ParagraphStyle("RPNote", parent=styles["BodyText"], fontName="Helvetica-Oblique", fontSize=8.3, leading=11, textColor=colors.HexColor("#78350F"))
    th_st = ParagraphStyle("RPTh", parent=styles["Normal"], fontName="Helvetica-Bold", fontSize=7.8, leading=9.5, textColor=colors.white)
    td_st = ParagraphStyle("RPTd", parent=styles["Normal"], fontName="Helvetica", fontSize=7.4, leading=9.6, textColor=colors.HexColor("#1E293B"))
    ref_st = ParagraphStyle("RPRef", parent=styles["Normal"], fontName="Helvetica", fontSize=8.2, leading=11.5, textColor=colors.HexColor("#1E293B"), leftIndent=14, firstLineIndent=-14, spaceAfter=4)

    def _styled_table(headers: List[str], rows: List[List[str]], col_widths: List[float]) -> Table:
        table_data = [[Paragraph(_esc(h), th_st) for h in headers]]
        for r in rows:
            table_data.append([Paragraph(_esc(c), td_st) for c in r])
        t = Table(table_data, colWidths=col_widths, repeatRows=1)
        t.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0B1F3A")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
                    ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#CBD5E1")),
                    ("LEFTPADDING", (0, 0), (-1, -1), 5),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 5),
                    ("TOPPADDING", (0, 0), (-1, -1), 4),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                ]
            )
        )
        return t

    story = [
        Paragraph(_esc(data["title"]), title_st),
        Paragraph("Generated by ResearchPilot AI — Evidence-Grounded Multi-Agent Research Intelligence Platform", sub_st),
    ]

    # Metadata summary box
    meta_table = Table(
        [[Paragraph(_esc(cell), td_st) for cell in row] for row in data["meta_rows"]],
        colWidths=[1.6 * inch, 3.2 * inch, 1.8 * inch, 3.2 * inch],
    )
    meta_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#EEF2F7")),
                ("BACKGROUND", (2, 0), (2, -1), colors.HexColor("#EEF2F7")),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1")),
                ("PADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    story.append(meta_table)
    story.append(Spacer(1, 8))

    # Disclaimer callout
    disc_tbl = Table([[Paragraph(_esc(data["disclaimer"]), note_st)]], colWidths=[9.8 * inch])
    disc_tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#FFFBEB")),
                ("BOX", (0, 0), (-1, -1), 0.6, colors.HexColor("#F59E0B")),
                ("PADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    story.append(disc_tbl)

    rtype = data["report_type"]
    review: Optional[LiteratureReview] = data["review"]

    # Literature Review Narrative Sections
    if rtype in ("literature_review", "questions_objectives"):
        if rtype == "literature_review" and review and review.sections:
            story.append(Paragraph("1. Structured Literature Review", h2_st))
            for sec in review.sections:
                story.append(Paragraph(f"<b>{_esc(sec.get('heading', 'Section'))}</b>", body_st))
                story.append(Paragraph(_esc(sec.get("content", "")), body_st))

    # Literature Review Summary Table (ALWAYS included for literature_review & comparison_matrix!)
    if rtype in ("literature_review", "comparison_matrix") and data["lit_table_rows"]:
        story.append(Paragraph("Literature Review Matrix (With Numbered Citations)", h2_st))
        story.append(
            _styled_table(
                ["Ref", "Paper Title", "Authors (Year)", "Source / ID", "Methodology", "Key Findings", "Limitations"],
                data["lit_table_rows"],
                [0.42 * inch, 1.95 * inch, 1.2 * inch, 1.2 * inch, 1.55 * inch, 2.0 * inch, 1.48 * inch],
            )
        )

    # Gap Analysis Table
    if rtype in ("literature_review", "research_gaps") and data["gap_table_rows"]:
        story.append(Paragraph("Suggested Research Gaps (Evidence-Backed)", h2_st))
        story.append(
            _styled_table(
                ["Category", "Suggested Gap Title", "Confidence / Cov.", "Literature Limitation", "Proposed Direction"],
                data["gap_table_rows"],
                [1.0 * inch, 2.2 * inch, 1.2 * inch, 2.7 * inch, 2.7 * inch],
            )
        )

    # Research Questions & Objectives
    if rtype in ("literature_review", "questions_objectives"):
        rqs = review.research_questions if review else []
        objs = review.research_objectives if review else []
        if rqs:
            story.append(Paragraph("Suggested Research Questions", h2_st))
            for idx, q in enumerate(rqs, start=1):
                story.append(Paragraph(f"<b>RQ{idx}.</b> {_esc(q)}", body_st))
        if objs:
            story.append(Paragraph("Suggested Research Objectives", h2_st))
            for idx, o in enumerate(objs, start=1):
                story.append(Paragraph(f"<b>RO{idx}.</b> {_esc(o)}", body_st))

    # References (IEEE numbered + APA)
    if data["ieee_refs"]:
        story.append(Paragraph("References (IEEE Numbered Citations)", h2_st))
        for ref in data["ieee_refs"]:
            story.append(Paragraph(_esc(ref), ref_st))
        story.append(Paragraph("References (APA 7th Style)", h2_st))
        for ref in data["apa_refs"]:
            story.append(Paragraph(_esc(ref), ref_st))

    def _page_footer(canvas, _doc):
        canvas.saveState()
        canvas.setFont("Helvetica", 7.5)
        canvas.setFillColor(colors.HexColor("#64748B"))
        canvas.drawString(0.55 * inch, 0.3 * inch, f"ResearchPilot AI  |  {data['date_str']}")
        canvas.drawRightString(page_size[0] - 0.55 * inch, 0.3 * inch, f"Page {canvas.getPageNumber()}")
        canvas.restoreState()

    doc.build(story, onFirstPage=_page_footer, onLaterPages=_page_footer)
    return buf.getvalue()


def generate_docx_bytes_rich(data: Dict) -> bytes:
    from docx import Document
    from docx.oxml import parse_xml
    from docx.oxml.ns import nsdecls
    from docx.shared import Pt, RGBColor

    document = Document()
    document.add_heading(data["title"], level=0)
    document.add_paragraph(f"Generated by ResearchPilot AI on {data['date_str']}")

    disc = document.add_paragraph()
    run = disc.add_run(data["disclaimer"])
    run.italic = True
    run.font.size = Pt(9)

    def _add_table(headers: List[str], rows: List[List[str]]):
        tbl = document.add_table(rows=1, cols=len(headers))
        tbl.style = "Table Grid"
        hdr_cells = tbl.rows[0].cells
        for i, h in enumerate(headers):
            hdr_cells[i].text = h
            shading = parse_xml(f'<w:shd {nsdecls("w")} w:fill="0B1F3A"/>')
            hdr_cells[i]._tc.get_or_add_tcPr().append(shading)
            for p in hdr_cells[i].paragraphs:
                for r in p.runs:
                    r.bold = True
                    r.font.size = Pt(8.5)
                    r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
        for row_vals in rows:
            cells = tbl.add_row().cells
            for i, val in enumerate(row_vals):
                cells[i].text = str(val)
                for p in cells[i].paragraphs:
                    for r in p.runs:
                        r.font.size = Pt(8)

    review: Optional[LiteratureReview] = data["review"]
    rtype = data["report_type"]

    if rtype == "literature_review" and review and review.sections:
        document.add_heading("1. Structured Literature Review", level=1)
        for sec in review.sections:
            document.add_heading(sec.get("heading", "Section"), level=2)
            document.add_paragraph(sec.get("content", ""))

    if rtype in ("literature_review", "comparison_matrix") and data["lit_table_rows"]:
        document.add_heading("Literature Review Matrix (With Numbered Citations)", level=1)
        _add_table(
            ["Ref", "Paper Title", "Authors (Year)", "Source / ID", "Methodology", "Key Findings", "Limitations"],
            data["lit_table_rows"],
        )

    if rtype in ("literature_review", "research_gaps") and data["gap_table_rows"]:
        document.add_heading("Suggested Research Gaps", level=1)
        _add_table(
            ["Category", "Gap Title", "Confidence / Cov.", "Limitation", "Proposed Direction"],
            data["gap_table_rows"],
        )

    if rtype in ("literature_review", "questions_objectives") and review:
        if review.research_questions:
            document.add_heading("Suggested Research Questions", level=1)
            for i, q in enumerate(review.research_questions, start=1):
                document.add_paragraph(f"RQ{i}. {q}")
        if review.research_objectives:
            document.add_heading("Suggested Research Objectives", level=1)
            for i, o in enumerate(review.research_objectives, start=1):
                document.add_paragraph(f"RO{i}. {o}")

    if data["ieee_refs"]:
        document.add_heading("References (IEEE Numbered Citations)", level=1)
        for ref in data["ieee_refs"]:
            document.add_paragraph(ref)
        document.add_heading("References (APA 7th Style)", level=1)
        for ref in data["apa_refs"]:
            document.add_paragraph(ref)

    buf = io.BytesIO()
    document.save(buf)
    return buf.getvalue()


def generate_export_file(
    db: Session,
    *,
    project: ResearchProject,
    owner_id: str,
    report_type: str,
    export_format: str,
    human_approved: bool,
) -> Tuple[GeneratedReport, Path]:
    fmt = export_format.lower().strip()
    data = _build_report_payload(db, project, report_type)
    papers: List[Paper] = data["papers"]
    title: str = data["title"]

    if fmt == "bibtex":
        content = "\n\n".join(format_bibtex(p) for p in papers).encode("utf-8")
        ext = "bib"
        title = f"{project.title} — BibTeX References"
    elif fmt == "ris":
        content = "\n\n".join(format_ris(p) for p in papers).encode("utf-8")
        ext = "ris"
        title = f"{project.title} — RIS References"
    elif fmt == "csv":
        sio = io.StringIO()
        writer = csv.writer(sio)
        writer.writerow(["Ref", "Paper Title", "Authors (Year)", "Source / ID", "Methodology", "Key Findings", "Limitations"])
        for row in data["lit_table_rows"]:
            writer.writerow(row)
        content = sio.getvalue().encode("utf-8")
        ext = "csv"
        title = f"{project.title} — Literature Review Table CSV"
    elif fmt == "docx":
        content = generate_docx_bytes_rich(data)
        ext = "docx"
    else:
        fmt = "pdf"
        content = generate_pdf_bytes_rich(data)
        ext = "pdf"

    out_dir = settings.upload_path / owner_id / "reports"
    out_dir.mkdir(parents=True, exist_ok=True)
    file_path = out_dir / f"{uuid.uuid4().hex}_{report_type}.{ext}"
    file_path.write_bytes(content)

    report = GeneratedReport(
        project_id=project.id,
        owner_id=owner_id,
        report_type=report_type,
        export_format=fmt,
        title=title[:280],
        file_path=str(file_path),
        file_size_bytes=len(content),
        human_approved=human_approved,
    )
    db.add(report)
    db.commit()
    db.refresh(report)
    return report, file_path
