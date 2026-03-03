import gzip
import io
import uuid
import zipfile
from datetime import datetime
from typing import Any, TypedDict

import parsedmarc
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.dmarc import DmarcReport, DmarcReportRecord


class ParsedRecord(TypedDict):
    source_ip: str
    count: int
    disposition: str
    dkim_aligned: bool
    spf_aligned: bool
    dkim_result: str
    spf_result: str
    header_from: str
    envelope_from: str | None
    reverse_dns: str | None
    country: str | None


class IngestResult(TypedDict):
    report_id: str
    org_name: str
    domain: str
    total_messages: int
    pass_count: int
    fail_count: int
    record_count: int


def parse_dmarc_bytes(data: bytes, filename: str) -> dict[str, Any]:
    """Decompress (if needed) and parse a DMARC aggregate report to a dict.

    Supports .xml, .gz, and .zip input formats.
    """
    filename_lower = filename.lower()

    if filename_lower.endswith(".xml"):
        xml_str = data.decode("utf-8")
    elif filename_lower.endswith(".gz"):
        with gzip.open(io.BytesIO(data), "rt", encoding="utf-8") as fh:
            xml_str = fh.read()
    elif filename_lower.endswith(".zip"):
        with zipfile.ZipFile(io.BytesIO(data)) as zf:
            xml_names = [n for n in zf.namelist() if n.endswith(".xml")]
            if not xml_names:
                raise ValueError("No .xml file found inside the ZIP archive")
            xml_str = zf.read(xml_names[0]).decode("utf-8")
    else:
        raise ValueError(f"Unsupported file format '{filename}'. Expected .xml, .gz, or .zip")

    return parsedmarc.parse_aggregate_report_xml(xml_str, offline=True)  # type: ignore[no-any-return]


def _to_datetime(val: object) -> datetime:
    """Coerce parsedmarc date values (datetime / int / str) to naive UTC datetime."""
    if isinstance(val, datetime):
        return val.replace(tzinfo=None) if val.tzinfo is not None else val
    if isinstance(val, (int, float)):
        return datetime.utcfromtimestamp(val)
    if isinstance(val, str):
        try:
            dt = datetime.fromisoformat(val)
            return dt.replace(tzinfo=None) if dt.tzinfo is not None else dt
        except ValueError:
            pass
    return datetime.utcnow()


def _extract_records(report: dict[str, Any]) -> list[ParsedRecord]:
    """Map parsedmarc record dicts to ParsedRecord TypedDicts."""
    records: list[ParsedRecord] = []

    for rec in report.get("records", []):
        source: dict[str, Any] = rec.get("source", {})
        alignment: dict[str, Any] = rec.get("alignment", {})
        auth: dict[str, Any] = rec.get("auth_results", {})

        dkim_list: list[dict[str, Any]] = auth.get("dkim", [])
        spf_list: list[dict[str, Any]] = auth.get("spf", [])

        dkim_result = dkim_list[0].get("result", "none") if dkim_list else "none"
        spf_result = spf_list[0].get("result", "none") if spf_list else "none"

        identifiers: dict[str, Any] = rec.get("identifiers", {})

        records.append(
            ParsedRecord(
                source_ip=str(source.get("ip_address", "")),
                count=int(rec.get("count", 0)),
                disposition=str(rec.get("policy_evaluated", {}).get("disposition", "none")),
                dkim_aligned=bool(alignment.get("dkim", False)),
                spf_aligned=bool(alignment.get("spf", False)),
                dkim_result=str(dkim_result),
                spf_result=str(spf_result),
                header_from=str(identifiers.get("header_from", "")),
                envelope_from=identifiers.get("envelope_from"),
                reverse_dns=source.get("reverse_dns"),
                country=source.get("country"),
            )
        )

    return records


async def ingest_report(
    data: bytes,
    filename: str,
    domain_id: uuid.UUID,
    session: AsyncSession,
) -> IngestResult:
    """Parse a DMARC report file and persist it to the database.

    Returns a summary dict. Raises on parse or DB errors.
    """
    report = parse_dmarc_bytes(data, filename)

    metadata: dict[str, Any] = report.get("report_metadata", {})
    policy: dict[str, Any] = report.get("policy_published", {})
    raw_records = _extract_records(report)

    total_messages = sum(r["count"] for r in raw_records)
    pass_count = sum(r["count"] for r in raw_records if r["dkim_aligned"] or r["spf_aligned"])
    fail_count = total_messages - pass_count

    db_report = DmarcReport(
        domain_id=domain_id,
        report_id=str(metadata.get("report_id", "")),
        org_name=str(metadata.get("org_name", "")),
        begin_date=_to_datetime(metadata.get("begin_date")),
        end_date=_to_datetime(metadata.get("end_date")),
        policy_domain=str(policy.get("domain", "")),
        policy_published=str(policy.get("p", "none")),
        total_messages=total_messages,
        pass_count=pass_count,
        fail_count=fail_count,
    )
    session.add(db_report)
    await session.flush()  # populate db_report.id before inserting records

    for rec in raw_records:
        session.add(DmarcReportRecord(report_id=db_report.id, **rec))

    await session.commit()

    return IngestResult(
        report_id=str(db_report.id),
        org_name=db_report.org_name,
        domain=db_report.policy_domain,
        total_messages=total_messages,
        pass_count=pass_count,
        fail_count=fail_count,
        record_count=len(raw_records),
    )
