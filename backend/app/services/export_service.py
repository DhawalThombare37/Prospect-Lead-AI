"""CSV and Excel (XLSX) lead export utilities."""

import csv
import io
from typing import List

from openpyxl import Workbook

from app.models.lead import Lead

EXPORT_COLUMNS = [
    "id",
    "full_name",
    "job_title",
    "company",
    "company_size",
    "industry",
    "location",
    "email",
    "phone",
    "linkedin_url",
    "score",
    "score_reason",
    "fit_analysis",
    "conversation_angle",
    "outreach_opener",
    "company_summary",
    "source",
    "status",
    "created_at",
]


def _lead_row(lead: Lead) -> List[str]:
    return [
        str(lead.id),
        lead.full_name or "",
        lead.job_title or "",
        lead.company or "",
        lead.company_size or "",
        lead.industry or "",
        lead.location or "",
        lead.email or "",
        lead.phone or "",
        lead.linkedin_url or "",
        str(lead.score),
        lead.score_reason or "",
        lead.fit_analysis or "",
        lead.conversation_angle or "",
        lead.outreach_opener or "",
        lead.company_summary or "",
        lead.source or "",
        lead.status.value if hasattr(lead.status, "value") else str(lead.status),
        lead.created_at.isoformat() if lead.created_at else "",
    ]


def leads_to_csv_bytes(leads: List[Lead]) -> bytes:
    """Serialize leads to UTF-8 CSV bytes."""
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(EXPORT_COLUMNS)
    for lead in leads:
        writer.writerow(_lead_row(lead))
    return buffer.getvalue().encode("utf-8")


def leads_to_xlsx_bytes(leads: List[Lead]) -> bytes:
    """Serialize leads to an Excel (.xlsx) workbook in memory."""
    wb = Workbook()
    ws = wb.active
    ws.title = "Leads"
    ws.append(EXPORT_COLUMNS)
    for lead in leads:
        ws.append(_lead_row(lead))

    out = io.BytesIO()
    wb.save(out)
    out.seek(0)
    return out.getvalue()
