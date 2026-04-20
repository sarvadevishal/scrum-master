"""Export route — PDF/DOCX/MD/JSON/Slack for a report."""
from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.core.errors import BadRequest, NotFound
from app.deps import CurrentUser, get_current_user, get_db
from app.services import export_service
from app.services.report_service import get_report

router = APIRouter(prefix="/api/export", tags=["export"])


@router.get("/{report_id}")
def export(report_id: int, fmt: str = Query("md", pattern="^(md|json|pdf|docx|slack)$"),
           db: Session = Depends(get_db),
           user: CurrentUser = Depends(get_current_user)) -> Response:
    r = get_report(db, user.tenant_id, report_id)
    if not r:
        raise NotFound("Report not found")

    if fmt == "md":
        return Response(content=export_service.as_markdown(r), media_type="text/markdown",
                        headers={"Content-Disposition": f'attachment; filename="report-{r.id}.md"'})
    if fmt == "json":
        return Response(content=export_service.as_json(r), media_type="application/json",
                        headers={"Content-Disposition": f'attachment; filename="report-{r.id}.json"'})
    if fmt == "slack":
        return Response(content=export_service.as_slack(r), media_type="text/plain")
    if fmt == "pdf":
        try:
            data = export_service.as_pdf(r)
        except RuntimeError as e:
            raise BadRequest(str(e))
        return Response(content=data, media_type="application/pdf",
                        headers={"Content-Disposition": f'attachment; filename="report-{r.id}.pdf"'})
    if fmt == "docx":
        try:
            data = export_service.as_docx(r)
        except RuntimeError as e:
            raise BadRequest(str(e))
        return Response(content=data,
                        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                        headers={"Content-Disposition": f'attachment; filename="report-{r.id}.docx"'})
    raise BadRequest(f"Unknown format: {fmt}")
