"""MCP server exposing read-only synthetic CRM tools."""

import sqlite3
from contextlib import closing
import json
from typing import Annotated

from mcp.server import MCPServer
from pydantic import Field

from sales_followup.crm import (
    FindContactResult,
    FindOpenOpportunityResult,
    search_companies,
    search_contacts,
    search_open_opportunities,
)
from sales_followup.models import FindCompanyResult


mcp = MCPServer("Sales Meeting Follow-up CRM")


@mcp.tool()
def find_company(
    query: Annotated[
        str,
        Field(
            min_length=1,
            max_length=100,
            description="찾을 고객사의 법인명 또는 현장에서 사용하는 별칭",
        ),
    ],
) -> FindCompanyResult:
    """합성 CRM에서 고객사를 조회한다. 여러 건이면 임의 선택하지 않는다."""

    return search_companies(query)


@mcp.tool()
def find_contact(
    company_id: Annotated[str, Field(min_length=1, max_length=100, description="find_company로 확인한 고객사 ID")],
    query: Annotated[str, Field(min_length=1, max_length=100, description="찾을 담당자 이름")],
) -> FindContactResult:
    """고객사 안에서 합성 CRM 담당자를 조회한다. 여러 건이면 임의 선택하지 않는다."""

    return search_contacts(company_id, query)


@mcp.tool()
def find_open_opportunity(
    company_id: Annotated[str, Field(min_length=1, max_length=100, description="find_company로 확인한 고객사 ID")],
) -> FindOpenOpportunityResult:
    """고객사의 열린 합성 CRM 영업 기회를 조회한다. 조회는 상태를 바꾸지 않는다."""

    return search_open_opportunities(company_id)


@mcp.tool()
def list_open_tasks(company_id: str) -> dict:
    """승인 후 등록된 고객사의 모의 CRM 태스크를 조회한다."""
    from sales_followup.crm import resolve_db_path

    path = resolve_db_path()
    if not path.exists():
        return {"tasks": []}
    with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)) as db, db:
        if not db.execute("SELECT 1 FROM sqlite_master WHERE name='approved_followups'").fetchone():
            return {"tasks": []}
        rows = db.execute("SELECT content FROM approved_followups WHERE company=? AND kind='task'", (company_id,))
        return {"tasks": [json.loads(row[0]) for row in rows]}


def main() -> None:
    """Run the MCP server over stdio."""

    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
