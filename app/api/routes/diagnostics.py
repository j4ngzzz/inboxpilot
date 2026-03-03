"""Diagnostic orchestration API routes."""

from __future__ import annotations

import json
from typing import Any

import redis.asyncio as aioredis
from fastapi import APIRouter, Depends, WebSocket, WebSocketDisconnect
from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import col, select

from app.config import get_settings
from app.db.session import get_session
from app.models.domain import Domain
from app.models.health_score import HealthScore
from app.schemas.diagnostics import DiagnosticRequest, DiagnosticSummaryResponse
from app.schemas.responses import APIResponse
from app.workers.tasks import run_full_diagnostic

router = APIRouter(prefix="/api/diagnostics", tags=["diagnostics"])
ws_router = APIRouter(tags=["diagnostics"])


@router.post("/{domain}", response_model=APIResponse[dict[str, Any]])
async def trigger_diagnostic(
    domain: str,
    body: DiagnosticRequest,
    session: AsyncSession = Depends(get_session),
) -> APIResponse[dict[str, Any]]:
    """Trigger a full diagnostic run for a domain.

    Looks up the domain in DB, dispatches the Celery task, and returns
    the task ID plus a WebSocket URL for progress streaming.
    """
    normalized = domain.lower().strip()
    stmt = select(Domain).where(Domain.domain == normalized)
    result = await session.execute(stmt)
    db_domain = result.scalars().first()
    if db_domain is None:
        return APIResponse(error=f"Domain '{normalized}' not found")

    task = run_full_diagnostic.delay(
        domain_id=str(db_domain.id),
        include_inbox_test=body.include_inbox_test,
        include_spam_check=body.include_spam_check,
        from_address=body.from_address,
        subject=body.subject,
        html_body=body.html_body,
        text_body=body.text_body,
        email_content_base64=body.email_content_base64,
    )

    return APIResponse(
        data={"task_id": task.id, "status": "queued"},
        meta={"websocket_url": f"/ws/diagnostic/{task.id}"},
    )


@router.get("/{domain}/latest", response_model=APIResponse[DiagnosticSummaryResponse | None])
async def get_latest_diagnostic(
    domain: str,
    session: AsyncSession = Depends(get_session),
) -> APIResponse[DiagnosticSummaryResponse | None]:
    """Get the most recent health score for a domain."""
    normalized = domain.lower().strip()
    stmt = select(Domain).where(Domain.domain == normalized)
    result = await session.execute(stmt)
    db_domain = result.scalars().first()
    if db_domain is None:
        return APIResponse(error=f"Domain '{normalized}' not found")

    hs_stmt = (
        select(HealthScore)
        .where(HealthScore.domain_id == db_domain.id)
        .order_by(col(HealthScore.calculated_at).desc())
        .limit(1)
    )
    hs_result = await session.execute(hs_stmt)
    hs = hs_result.scalars().first()

    if hs is None:
        return APIResponse(
            data=DiagnosticSummaryResponse(
                domain=db_domain.domain,
                domain_id=db_domain.id,
            )
        )

    return APIResponse(
        data=DiagnosticSummaryResponse(
            domain=db_domain.domain,
            domain_id=db_domain.id,
            health_score={
                "overall": hs.overall_score,
                "spf": hs.spf_score,
                "dkim": hs.dkim_score,
                "dmarc": hs.dmarc_score,
                "blacklist": hs.blacklist_score,
                "inbox_placement": hs.inbox_placement_score,
                "spam": hs.spam_score,
                "factors": hs.factors,
            },
            completed_at=hs.calculated_at,
        )
    )


@ws_router.websocket("/ws/diagnostic/{task_id}")
async def diagnostic_progress_ws(websocket: WebSocket, task_id: str) -> None:
    """Stream diagnostic progress via WebSocket.

    Subscribes to Redis pubsub channel ``diagnostic:{task_id}`` and
    forwards each message to the connected client. Closes when the
    step is ``completed`` or ``failed``.
    """
    await websocket.accept()
    settings = get_settings()
    client = aioredis.Redis.from_url(settings.REDIS_URL)
    pubsub = client.pubsub()
    channel = f"diagnostic:{task_id}"

    try:
        await pubsub.subscribe(channel)

        while True:
            message = await pubsub.get_message(ignore_subscribe_messages=True, timeout=1.0)
            if message is None:
                continue

            data = message["data"]
            if isinstance(data, bytes):
                data = data.decode("utf-8")

            await websocket.send_text(data)

            try:
                parsed = json.loads(data)
                if parsed.get("step") in ("completed", "failed"):
                    break
            except (json.JSONDecodeError, TypeError):
                pass

    except WebSocketDisconnect:
        pass
    finally:
        await pubsub.unsubscribe(channel)
        await pubsub.aclose()
        await client.aclose()
