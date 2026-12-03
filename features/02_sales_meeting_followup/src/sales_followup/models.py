"""Structured input and output models for CRM tools."""

from typing import Literal

from pydantic import BaseModel, Field


class CompanyMatch(BaseModel):
    """One synthetic CRM company matched by the query."""

    company_id: str
    legal_name: str
    aliases: list[str]
    industry: str
    account_status: str
    match_type: Literal["exact_legal_name", "exact_alias", "partial"]
    matched_value: str


class FindCompanyResult(BaseModel):
    """Safe company lookup result returned to an Agent."""

    status: Literal["found", "ambiguous", "not_found"]
    query: str
    normalized_query: str
    matches: list[CompanyMatch] = Field(default_factory=list)
    message: str
