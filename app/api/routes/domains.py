import asyncio
from typing import cast

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import col, select

from app.db.session import get_session
from app.models.dns_check import DnsCheck
from app.models.domain import Domain
from app.schemas.dns import DnsCheckRequest, DnsCheckResponse
from app.schemas.domains import DnsCheckHistoryItem, DomainCreate, DomainResponse
from app.schemas.responses import APIResponse
from app.services.dns_checker import check_domain

router = APIRouter(prefix="/api/domains", tags=["domains"])


@router.post("", response_model=APIResponse[DomainResponse])
async def add_domain(
    body: DomainCreate,
    session: AsyncSession = Depends(get_session),
) -> APIResponse[DomainResponse]:
    normalized = body.domain.lower().strip()

    stmt = select(Domain).where(Domain.domain == normalized)
    result = await session.execute(stmt)
    if result.scalars().first() is not None:
        return APIResponse(error=f"Domain '{normalized}' already exists")

    domain = Domain(
        domain=normalized,
        user_id=body.user_id,
        sending_ips=body.sending_ips,
        dkim_selectors=body.dkim_selectors,
        monitoring_enabled=body.monitoring_enabled,
    )
    session.add(domain)
    await session.commit()
    await session.refresh(domain)

    return APIResponse(
        data=DomainResponse(
            id=domain.id,
            domain=domain.domain,
            user_id=domain.user_id,
            sending_ips=domain.sending_ips,
            dkim_selectors=domain.dkim_selectors,
            monitoring_enabled=domain.monitoring_enabled,
            created_at=domain.created_at,
        )
    )


@router.get("/{domain}/health", response_model=APIResponse[DnsCheckResponse])
async def get_domain_health(
    domain: str,
    session: AsyncSession = Depends(get_session),
) -> APIResponse[DnsCheckResponse]:
    normalized = domain.lower().strip()

    stmt = select(Domain).where(Domain.domain == normalized)
    result = await session.execute(stmt)
    db_domain = result.scalars().first()
    if db_domain is None:
        return APIResponse(error=f"Domain '{normalized}' not found")

    req = DnsCheckRequest(
        domain=db_domain.domain,
        dkim_selectors=db_domain.dkim_selectors,
    )
    loop = asyncio.get_running_loop()
    try:
        check_result = cast(
            DnsCheckResponse,
            await loop.run_in_executor(None, check_domain, req),
        )
    except Exception as exc:
        return APIResponse(error=str(exc))

    dns_check = DnsCheck(
        domain_id=db_domain.id,
        spf_record=check_result.spf.record,
        spf_valid=check_result.spf.valid,
        spf_dns_lookups=check_result.spf.dns_lookups,
        spf_warnings=check_result.spf.warnings,
        dkim_records=check_result.dkim.records,
        dkim_valid=check_result.dkim.valid,
        dmarc_record=check_result.dmarc.record,
        dmarc_valid=check_result.dmarc.valid,
        dmarc_policy=check_result.dmarc.policy,
        dmarc_subdomain_policy=check_result.dmarc.subdomain_policy,
        dmarc_pct=check_result.dmarc.pct,
        dmarc_rua=check_result.dmarc.rua,
        mx_hosts=[h.model_dump() for h in check_result.mx_hosts],
        has_starttls=check_result.has_starttls,
        reverse_dns_valid=check_result.reverse_dns_valid,
        dnssec_enabled=check_result.dnssec_enabled,
    )
    session.add(dns_check)
    await session.commit()

    return APIResponse(data=check_result)


@router.get(
    "/{domain}/health/history",
    response_model=APIResponse[list[DnsCheckHistoryItem]],
)
async def get_health_history(
    domain: str,
    session: AsyncSession = Depends(get_session),
) -> APIResponse[list[DnsCheckHistoryItem]]:
    normalized = domain.lower().strip()

    stmt = select(Domain).where(Domain.domain == normalized)
    result = await session.execute(stmt)
    db_domain = result.scalars().first()
    if db_domain is None:
        return APIResponse(error=f"Domain '{normalized}' not found")

    hist_stmt = (
        select(DnsCheck)
        .where(DnsCheck.domain_id == db_domain.id)
        .order_by(col(DnsCheck.checked_at).desc())
    )
    hist_result = await session.execute(hist_stmt)
    checks = hist_result.scalars().all()

    items = [
        DnsCheckHistoryItem(
            id=c.id,
            domain_id=c.domain_id,
            checked_at=c.checked_at,
            spf_valid=c.spf_valid,
            dkim_valid=c.dkim_valid,
            dmarc_valid=c.dmarc_valid,
            dmarc_policy=c.dmarc_policy,
            has_starttls=c.has_starttls,
            reverse_dns_valid=c.reverse_dns_valid,
            dnssec_enabled=c.dnssec_enabled,
        )
        for c in checks
    ]
    return APIResponse(data=items)
