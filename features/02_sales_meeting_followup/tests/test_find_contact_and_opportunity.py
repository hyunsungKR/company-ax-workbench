from __future__ import annotations

import json
import sqlite3

import pytest
from mcp import Client

from sales_followup.crm import (
    initialize_database,
    search_companies,
    search_contacts,
    search_open_opportunities,
)
from sales_followup.server import mcp


@pytest.fixture
def db_path(tmp_path, monkeypatch):
    path = tmp_path / "crm.sqlite3"
    monkeypatch.setenv("SALES_CRM_DB_PATH", str(path))
    initialize_database(path)
    return path


def test_contact_lookup_returns_m02_attendee_for_matched_company(db_path):
    company = search_companies("새봄정밀테크", db_path)
    result = search_contacts(company.matches[0].company_id, "박준호", db_path)

    assert result.status == "found"
    assert result.matches[0].contact_id == "CT001"
    assert result.matches[0].title == "생산기술팀장"


def test_contact_lookup_does_not_search_other_company_records(db_path):
    result = search_contacts("C002", "박준호", db_path)

    assert result.status == "not_found"
    assert result.matches == []


def test_open_opportunity_preserves_m02_uncertainty_and_current_values(db_path):
    result = search_open_opportunities("C001", db_path)

    assert result.status == "found"
    assert len(result.opportunities) == 1
    opportunity = result.opportunities[0]
    assert opportunity.stage == "초기 상담"
    assert opportunity.estimated_amount_krw == 180_000_000
    assert opportunity.expected_close_date is None
    assert opportunity.budget_status == "미확정"
    assert opportunity.pilot_scope == "2번 생산라인 후보"
    assert opportunity.pilot_start_date is None
    assert opportunity.final_decision_maker_status == "확인 중"


def test_search_reads_existing_database_without_reseeding(db_path):
    with sqlite3.connect(db_path) as connection:
        connection.execute(
            "UPDATE opportunities SET stage = '검토 보류' WHERE opportunity_id = 'OPP001'"
        )

    result = search_open_opportunities("C001", db_path)

    assert result.opportunities[0].stage == "검토 보류"


def test_legacy_company_only_database_is_upgraded_before_contact_read(tmp_path, monkeypatch):
    path = tmp_path / "legacy.sqlite3"
    monkeypatch.setenv("SALES_CRM_DB_PATH", str(path))
    with sqlite3.connect(path) as connection:
        connection.executescript(
            """
            CREATE TABLE companies (
                company_id TEXT PRIMARY KEY,
                legal_name TEXT NOT NULL UNIQUE,
                normalized_name TEXT NOT NULL,
                industry TEXT NOT NULL,
                account_status TEXT NOT NULL,
                is_synthetic INTEGER NOT NULL CHECK (is_synthetic = 1)
            );
            CREATE TABLE company_aliases (
                company_id TEXT NOT NULL,
                alias TEXT NOT NULL,
                normalized_alias TEXT NOT NULL,
                PRIMARY KEY (company_id, normalized_alias)
            );
            """
        )

    result = search_contacts("C001", "박준호", path)

    assert result.status == "found"
    with sqlite3.connect(path) as connection:
        table_names = {
            row[0]
            for row in connection.execute("SELECT name FROM sqlite_master WHERE type = 'table'")
        }
    assert {"companies", "contacts", "opportunities"}.issubset(table_names)


def test_unknown_company_has_no_open_opportunity(db_path):
    result = search_open_opportunities("C999", db_path)

    assert result.status == "not_found"
    assert result.opportunities == []


@pytest.mark.parametrize(
    ("company_id", "contact_name", "opportunity_id"),
    [
        ("C003", "한소라", "OPP003"),
        ("C006", "문하린", "OPP005"),
        ("C005", "임도윤", "OPP006"),
    ],
)
def test_m03_to_m08_companies_have_participant_and_open_opportunity(
    db_path, company_id, contact_name, opportunity_id
):
    contact = search_contacts(company_id, contact_name, db_path)
    opportunity = search_open_opportunities(company_id, db_path)

    assert contact.status == "found"
    assert [item.opportunity_id for item in opportunity.opportunities] == [opportunity_id]


def test_initialize_database_adds_missing_seed_records_without_overwriting_existing(db_path):
    with sqlite3.connect(db_path) as connection:
        connection.execute(
            "UPDATE opportunities SET stage = '검토 보류' WHERE opportunity_id = 'OPP001'"
        )
        connection.execute("DELETE FROM contacts WHERE contact_id = 'CT012'")

    initialize_database(db_path)

    result = search_open_opportunities("C001", db_path)
    restored_contact = search_contacts("C005", "임도윤", db_path)
    assert result.opportunities[0].stage == "검토 보류"
    assert restored_contact.status == "found"


@pytest.mark.anyio
async def test_mcp_exposes_structured_contact_and_open_opportunity_tools(db_path):
    async with Client(mcp, raise_exceptions=True) as client:
        contact = await client.call_tool(
            "find_contact", {"company_id": "C001", "query": "이수민"}
        )
        opportunity = await client.call_tool(
            "find_open_opportunity", {"company_id": "C001"}
        )

    assert contact.is_error is False
    assert opportunity.is_error is False
    contact_payload = contact.structured_content.get("result", contact.structured_content)
    opportunity_payload = opportunity.structured_content.get(
        "result", opportunity.structured_content
    )
    assert contact_payload["matches"][0]["contact_id"] == "CT002"
    assert opportunity_payload["opportunities"][0]["opportunity_id"] == "OPP001"
    json.dumps({"contact": contact_payload, "opportunity": opportunity_payload}, ensure_ascii=False)
