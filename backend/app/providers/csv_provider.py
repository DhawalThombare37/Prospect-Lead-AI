"""Compliant CSV import provider for Sales Navigator / LinkedIn / spreadsheet exports."""

import csv
import io
from typing import Dict, List, Optional

from app.providers.base import LeadSourceProvider, RawLead
from app.providers.registry import register_provider
from app.schemas.search import SearchFilters

# Flexible column header mapping for LinkedIn / Sales Navigator / generic B2B CSV exports
HEADER_ALIASES: Dict[str, str] = {
    "full name": "full_name",
    "full_name": "full_name",
    "name": "full_name",
    "title": "job_title",
    "job title": "job_title",
    "job_title": "job_title",
    "position": "job_title",
    "company": "company",
    "company name": "company",
    "company_name": "company",
    "company size": "company_size",
    "company_size": "company_size",
    "employees": "company_size",
    "industry": "industry",
    "location": "location",
    "geography": "location",
    "linkedin": "linkedin_url",
    "linkedin url": "linkedin_url",
    "linkedin_url": "linkedin_url",
    "profile url": "linkedin_url",
    "profile_url": "linkedin_url",
    "email": "email",
    "email address": "email",
    "work email": "email",
    "phone": "phone",
    "phone number": "phone",
    "company summary": "company_summary",
    "company_summary": "company_summary",
    "summary": "company_summary",
}


def parse_csv_leads(csv_content: str, source_name: str = "csv") -> List[RawLead]:
    """Parse uploaded CSV content into normalized RawLead objects."""
    reader = csv.DictReader(io.StringIO(csv_content.strip()))
    if not reader.fieldnames:
        return []

    leads: List[RawLead] = []
    for row in reader:
        normalized: Dict[str, Optional[str]] = {}
        first_name = ""
        last_name = ""

        for raw_key, raw_val in row.items():
            if raw_key is None:
                continue
            key_clean = raw_key.strip().lower()
            val_clean = (raw_val or "").strip() or None
            if key_clean in {"first name", "first_name", "firstname"}:
                first_name = val_clean or ""
            elif key_clean in {"last name", "last_name", "lastname"}:
                last_name = val_clean or ""
            elif key_clean in HEADER_ALIASES:
                target_field = HEADER_ALIASES[key_clean]
                if val_clean and not normalized.get(target_field):
                    normalized[target_field] = val_clean

        full_name = normalized.get("full_name") or f"{first_name} {last_name}".strip()
        if not full_name:
            continue

        leads.append(
            RawLead(
                full_name=full_name,
                job_title=normalized.get("job_title"),
                company=normalized.get("company"),
                company_size=normalized.get("company_size"),
                industry=normalized.get("industry"),
                location=normalized.get("location"),
                linkedin_url=normalized.get("linkedin_url"),
                email=normalized.get("email"),
                phone=normalized.get("phone"),
                company_summary=normalized.get("company_summary"),
                source=source_name,
            )
        )
    return leads


@register_provider
class CSVImportProvider(LeadSourceProvider):
    """Compliant CSV upload provider (Sales Navigator / LinkedIn / CRM exports)."""

    name = "csv"
    display_name = "CSV Import (Free Upload)"
    description = "Upload exported CSV files from CRM, Sales Navigator, or spreadsheets."
    requires_api_key = False
    is_free = True

    def __init__(self, api_key: Optional[str] = None, csv_content: str = "") -> None:
        super().__init__(api_key=api_key)
        self.csv_content = csv_content

    async def search(
        self, filters: SearchFilters, page: int = 1, page_size: int = 25
    ) -> List[RawLead]:
        if page > 1 or not self.csv_content:
            return []
        leads = parse_csv_leads(self.csv_content, source_name=self.name)
        return leads[: filters.limit]
