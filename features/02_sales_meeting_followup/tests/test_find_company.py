from __future__ import annotations

import json

import pytest
from mcp import Client

from sales_followup.crm import initialize_database, search_companies
from sales_followup.server import mcp


@pytest.fixture
def db_path(tmp_path, monkeypatch):
    path = tmp_path / "crm.sqlite3"
    monkeypatch.setenv("SALES_CRM_DB_PATH", str(path))
    initialize_database(path)
    return path


def test_exact_legal_name_returns_one_company(db_path):
    result = search_companies("새봄정밀테크", db_path)

    assert result.status == "found"
    assert [match.company_id for match in result.matches] == ["C001"]
    assert result.matches[0].match_type == "exact_legal_name"


def test_alias_returns_linked_company(db_path):
    result = search_companies("마루온물류", db_path)

    assert result.status == "found"
    assert [match.company_id for match in result.matches] == ["C003"]
    assert result.matches[0].match_type == "exact_alias"


def test_partial_name_does_not_guess_between_two_companies(db_path):
    result = search_companies("새봄", db_path)

    assert result.status == "ambiguous"
    assert [match.company_id for match in result.matches] == ["C001", "C002"]


def test_unknown_company_returns_not_found(db_path):
    result = search_companies("없는회사", db_path)

    assert result.status == "not_found"
    assert result.matches == []


def test_blank_company_name_is_rejected(db_path):
    with pytest.raises(ValueError, match="회사명"):
        search_companies("   ", db_path)


@pytest.mark.anyio
async def test_mcp_exposes_structured_find_company_tool(db_path):
    async with Client(mcp, raise_exceptions=True) as client:
        result = await client.call_tool("find_company", {"query": "마루온"})

    assert result.is_error is False
    payload = result.structured_content
    if "result" in payload:
        payload = payload["result"]
    assert payload["status"] == "found"
    assert payload["matches"][0]["company_id"] == "C003"
    json.dumps(payload, ensure_ascii=False)
