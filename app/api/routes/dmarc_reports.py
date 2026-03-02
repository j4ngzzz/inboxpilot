import uuid
from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, Query, UploadFile
from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import select

from app.db.session import get_session
from app.models.dmarc import DmarcReport
from app.schemas.dmarc import DmarcSummaryResponse, DmarcUploadResponse
from app.schemas.responses import APIResponse
from app.services.dmarc_parser import ingest_report

router = APIRouter(prefix="/api/dmarc-reports", tags=["dmarc-reports"])

_ALLOWED_EXTENSIONS = frozenset({".xml", ".gz", ".zip"})


@router.post("/upload", response_model=APIResponse[DmarcUploadResponse])
async def upload_dmarc_report(
    file: UploadFile,
    domain_id: uuid.UUID = Query(..., description="UUID of the domain this report belongs to"),
    session: AsyncSession = Depends(get_session),
) -> APIResponse[DmarcUploadResponse]:
    filename = file.filename or "report.xml"
    # Extract the last extension (handles .xml.gz correctly as .gz)
    ext = "." + filename.rsplit(".", 1)[-1].lower() if "." in filename else ""

    if ext not in _ALLOWED_EXTENSIONS:
        return APIResponse(error=f"Unsupported file type '{ext}'. Must be .xml, .gz, or .zip")

    data = await file.read()
    try:
        result = await ingest_report(data, filename, domain_id, session)
    except Exception as exc:
        return APIResponse(error=str(exc))

    return APIResponse(data=DmarcUploadResponse(**result))


@router.get("/{domain_id}/summary", response_model=APIResponse[DmarcSummaryResponse])
async def get_dmarc_summary(
    domain_id: uuid.UUID,
    days: int = Query(default=30, ge=1, le=365, description="Look-back window in days"),
    session: AsyncSession = Depends(get_session),
) -> APIResponse[DmarcSummaryResponse]:
    since = datetime.utcnow() - timedelta(days=days)

    stmt = select(DmarcReport).where(
        DmarcReport.domain_id == domain_id,
        DmarcReport.begin_date >= since,
    )
    result = await session.execute(stmt)
    reports = result.scalars().all()

    if not reports:
        return APIResponse(
            data=DmarcSummaryResponse(
                domain_id=domain_id,
                days=days,
                total_reports=0,
                total_messages=0,
                pass_count=0,
                fail_count=0,
                pass_rate=0.0,
            )
        )

    total_messages = sum(r.total_messages for r in reports)
    pass_count = sum(r.pass_count for r in reports)
    fail_count = sum(r.fail_count for r in reports)
    pass_rate = round(pass_count / total_messages * 100, 2) if total_messages > 0 else 0.0

    return APIResponse(
        data=DmarcSummaryResponse(
            domain_id=domain_id,
            days=days,
            total_reports=len(reports),
            total_messages=total_messages,
            pass_count=pass_count,
            fail_count=fail_count,
            pass_rate=pass_rate,
        )
    )
