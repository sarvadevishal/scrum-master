"""Export service — Markdown (native), JSON, PDF (reportlab), DOCX (python-docx).

PDF/DOCX are optional — if libs aren't installed, return clear error.
"""
from __future__ import annotations

import io
import json

from app.db.models import Report


def as_markdown(report: Report) -> bytes:
    return report.body_md.encode("utf-8")


def as_json(report: Report) -> bytes:
    payload = {
        "id": report.id,
        "period": report.period,
        "period_start": report.period_start.isoformat(),
        "period_end": report.period_end.isoformat(),
        "title": report.title,
        "body_md": report.body_md,
        "body_json": json.loads(report.body_json) if report.body_json else None,
        "generated_at": report.generated_at.isoformat(),
        "generation_mode": report.generation_mode,
    }
    return json.dumps(payload, indent=2).encode("utf-8")


def as_slack(report: Report) -> bytes:
    """Slack-flavored markdown: headings → bold lines, bullets preserved."""
    lines = report.body_md.splitlines()
    out = []
    for line in lines:
        if line.startswith("### "):
            out.append(f"*{line[4:]}*")
        elif line.startswith("## "):
            out.append(f"*{line[3:].upper()}*")
        elif line.startswith("# "):
            out.append(f"*{line[2:].upper()}*")
        else:
            out.append(line)
    return "\n".join(out).encode("utf-8")


def as_pdf(report: Report) -> bytes:
    try:
        from reportlab.lib.pagesizes import letter
        from reportlab.lib.styles import getSampleStyleSheet
        from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer
    except ImportError as e:
        raise RuntimeError("reportlab not installed; run: pip install reportlab") from e

    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=letter, title=report.title)
    styles = getSampleStyleSheet()
    flow = []
    for line in report.body_md.splitlines():
        if not line.strip():
            flow.append(Spacer(1, 8))
            continue
        if line.startswith("# "):
            flow.append(Paragraph(line[2:], styles["Title"]))
        elif line.startswith("## "):
            flow.append(Paragraph(line[3:], styles["Heading2"]))
        elif line.startswith("### "):
            flow.append(Paragraph(line[4:], styles["Heading3"]))
        elif line.strip().startswith("- "):
            flow.append(Paragraph("• " + line.strip()[2:], styles["BodyText"]))
        else:
            flow.append(Paragraph(line, styles["BodyText"]))
    doc.build(flow)
    return buf.getvalue()


def as_docx(report: Report) -> bytes:
    try:
        from docx import Document
    except ImportError as e:
        raise RuntimeError("python-docx not installed; run: pip install python-docx") from e
    doc = Document()
    for line in report.body_md.splitlines():
        if line.startswith("# "):
            doc.add_heading(line[2:], level=0)
        elif line.startswith("## "):
            doc.add_heading(line[3:], level=1)
        elif line.startswith("### "):
            doc.add_heading(line[4:], level=2)
        elif line.strip().startswith("- "):
            doc.add_paragraph(line.strip()[2:], style="List Bullet")
        elif line.strip():
            doc.add_paragraph(line)
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()
