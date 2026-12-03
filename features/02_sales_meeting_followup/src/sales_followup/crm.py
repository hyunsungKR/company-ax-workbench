"""SQLite-backed read-only company lookup for the synthetic CRM."""

from __future__ import annotations

import json
import os
import re
import sqlite3
from contextlib import closing
import unicodedata
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, Field

from .models import (
    CompanyMatch,
    FindCompanyResult,
)


FEATURE_DIR = Path(__file__).resolve().parents[2]
DEFAULT_SEED_PATH = FEATURE_DIR / "data" / "crm" / "seed_companies.json"
DEFAULT_DB_PATH = FEATURE_DIR / "data" / "runtime" / "crm.sqlite3"


class ContactMatch(BaseModel):
    """One synthetic CRM contact matched within a customer account."""

    contact_id: str
    company_id: str
    full_name: str
    title: str
    department: str
    contact_status: str
    match_type: Literal["exact_name", "partial"]


class FindContactResult(BaseModel):
    """Safe contact lookup result; ambiguity is returned instead of guessed."""

    status: Literal["found", "ambiguous", "not_found"]
    company_id: str
    query: str
    matches: list[ContactMatch] = Field(default_factory=list)
    message: str


class OpenOpportunity(BaseModel):
    """An open synthetic opportunity for an account, with uncertainty retained."""

    opportunity_id: str
    company_id: str
    opportunity_name: str
    stage: str
    estimated_amount_krw: int
    expected_close_date: str | None
    budget_status: str
    pilot_scope: str | None
    pilot_start_date: str | None
    final_decision_maker_status: str


class FindOpenOpportunityResult(BaseModel):
    """Open opportunities for an account; callers must not infer missing fields."""

    status: Literal["found", "not_found"]
    company_id: str
    opportunities: list[OpenOpportunity] = Field(default_factory=list)
    message: str


def normalize_company_name(value: str) -> str:
    """Normalize spacing and common Korean corporate prefixes for lookup."""

    normalized = unicodedata.normalize("NFKC", value).strip().casefold()
    normalized = re.sub(r"^(주식회사|㈜|\(주\))\s*", "", normalized)
    return re.sub(r"[\s._,()\-]+", "", normalized)


def resolve_db_path(db_path: Path | str | None = None) -> Path:
    """Return an explicit test path, environment override, or local runtime path."""

    if db_path is not None:
        return Path(db_path)
    if configured := os.getenv("SALES_CRM_DB_PATH"):
        return Path(configured)
    return DEFAULT_DB_PATH


def _load_seed(seed_path: Path | str = DEFAULT_SEED_PATH) -> dict[str, Any]:
    payload = json.loads(Path(seed_path).read_text(encoding="utf-8"))
    if payload.get("dataset_type") != "project_authored_synthetic":
        raise ValueError("CRM seed must be marked as project-authored synthetic data.")
    return payload


def initialize_database(
    db_path: Path | str | None = None,
    seed_path: Path | str = DEFAULT_SEED_PATH,
) -> Path:
    """Create the local CRM schema and idempotently load synthetic companies."""

    resolved = resolve_db_path(db_path)
    resolved.parent.mkdir(parents=True, exist_ok=True)
    seed = _load_seed(seed_path)
    companies = seed["companies"]

    with closing(sqlite3.connect(resolved)) as connection, connection:
        connection.execute("PRAGMA foreign_keys = ON")
        connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS companies (
                company_id TEXT PRIMARY KEY,
                legal_name TEXT NOT NULL UNIQUE,
                normalized_name TEXT NOT NULL,
                industry TEXT NOT NULL,
                account_status TEXT NOT NULL,
                is_synthetic INTEGER NOT NULL CHECK (is_synthetic = 1)
            );

            CREATE TABLE IF NOT EXISTS company_aliases (
                company_id TEXT NOT NULL,
                alias TEXT NOT NULL,
                normalized_alias TEXT NOT NULL,
                PRIMARY KEY (company_id, normalized_alias),
                FOREIGN KEY (company_id) REFERENCES companies(company_id)
            );

            CREATE INDEX IF NOT EXISTS idx_companies_normalized_name
                ON companies(normalized_name);
            CREATE INDEX IF NOT EXISTS idx_company_aliases_normalized_alias
                ON company_aliases(normalized_alias);

            CREATE TABLE IF NOT EXISTS contacts (
                contact_id TEXT PRIMARY KEY,
                company_id TEXT NOT NULL,
                full_name TEXT NOT NULL,
                normalized_name TEXT NOT NULL,
                title TEXT NOT NULL,
                department TEXT NOT NULL,
                contact_status TEXT NOT NULL,
                is_synthetic INTEGER NOT NULL CHECK (is_synthetic = 1),
                FOREIGN KEY (company_id) REFERENCES companies(company_id)
            );

            CREATE INDEX IF NOT EXISTS idx_contacts_company_normalized_name
                ON contacts(company_id, normalized_name);

            CREATE TABLE IF NOT EXISTS opportunities (
                opportunity_id TEXT PRIMARY KEY,
                company_id TEXT NOT NULL,
                opportunity_name TEXT NOT NULL,
                stage TEXT NOT NULL,
                estimated_amount_krw INTEGER NOT NULL,
                expected_close_date TEXT,
                budget_status TEXT NOT NULL,
                pilot_scope TEXT,
                pilot_start_date TEXT,
                final_decision_maker_status TEXT NOT NULL,
                opportunity_status TEXT NOT NULL CHECK (opportunity_status IN ('open', 'closed')),
                is_synthetic INTEGER NOT NULL CHECK (is_synthetic = 1),
                FOREIGN KEY (company_id) REFERENCES companies(company_id)
            );

            CREATE INDEX IF NOT EXISTS idx_opportunities_company_open
                ON opportunities(company_id, opportunity_status);
            """
        )

        for company in companies:
            connection.execute(
                """
                INSERT INTO companies (
                    company_id, legal_name, normalized_name,
                    industry, account_status, is_synthetic
                ) VALUES (?, ?, ?, ?, ?, 1)
                ON CONFLICT(company_id) DO NOTHING
                """,
                (
                    company["company_id"],
                    company["legal_name"],
                    normalize_company_name(company["legal_name"]),
                    company["industry"],
                    company["account_status"],
                ),
            )
            connection.executemany(
                """
                INSERT INTO company_aliases (
                    company_id, alias, normalized_alias
                ) VALUES (?, ?, ?)
                ON CONFLICT(company_id, normalized_alias) DO NOTHING
                """,
                [
                    (
                        company["company_id"],
                        alias,
                        normalize_company_name(alias),
                    )
                    for alias in company["aliases"]
                ],
            )

        for contact in seed.get("contacts", []):
            connection.execute(
                """
                INSERT INTO contacts (
                    contact_id, company_id, full_name, normalized_name, title,
                    department, contact_status, is_synthetic
                ) VALUES (?, ?, ?, ?, ?, ?, ?, 1)
                ON CONFLICT(contact_id) DO NOTHING
                """,
                (
                    contact["contact_id"], contact["company_id"],
                    contact["full_name"], normalize_company_name(contact["full_name"]),
                    contact["title"], contact["department"], contact["contact_status"],
                ),
            )

        for opportunity in seed.get("opportunities", []):
            connection.execute(
                """
                INSERT INTO opportunities (
                    opportunity_id, company_id, opportunity_name, stage,
                    estimated_amount_krw, expected_close_date, budget_status,
                    pilot_scope, pilot_start_date, final_decision_maker_status,
                    opportunity_status, is_synthetic
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1)
                ON CONFLICT(opportunity_id) DO NOTHING
                """,
                (
                    opportunity["opportunity_id"], opportunity["company_id"],
                    opportunity["opportunity_name"], opportunity["stage"],
                    opportunity["estimated_amount_krw"], opportunity.get("expected_close_date"),
                    opportunity["budget_status"], opportunity.get("pilot_scope"),
                    opportunity.get("pilot_start_date"),
                    opportunity["final_decision_maker_status"],
                    opportunity["opportunity_status"],
                ),
            )

        connection.execute("PRAGMA user_version=1")
    return resolved


def _database_has_read_schema(db_path: Path) -> bool:
    """Return whether the database has every table required by read tools."""

    if not db_path.is_file():
        return False
    with closing(sqlite3.connect(db_path)) as connection, connection:
        if connection.execute("PRAGMA user_version").fetchone()[0] < 1:
            return False
        rows = connection.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table'"
        ).fetchall()
    return {row[0] for row in rows}.issuperset({"companies", "contacts", "opportunities"})


def _read_database_path(db_path: Path | str | None) -> Path:
    """Initialize a database once, without reseeding it during a read operation."""

    resolved = resolve_db_path(db_path)
    if not _database_has_read_schema(resolved):
        initialize_database(resolved)
    return resolved


def _company_rows(connection: sqlite3.Connection) -> list[sqlite3.Row]:
    connection.row_factory = sqlite3.Row
    return connection.execute(
        """
        SELECT
            c.company_id,
            c.legal_name,
            c.normalized_name,
            c.industry,
            c.account_status,
            a.alias,
            a.normalized_alias
        FROM companies AS c
        LEFT JOIN company_aliases AS a ON a.company_id = c.company_id
        ORDER BY c.company_id, a.alias
        """
    ).fetchall()


def search_companies(
    query: str,
    db_path: Path | str | None = None,
) -> FindCompanyResult:
    """Find a company without guessing when multiple CRM records match."""

    cleaned_query = query.strip()
    normalized_query = normalize_company_name(cleaned_query)
    if not normalized_query:
        raise ValueError("회사명 또는 회사 별칭을 한 글자 이상 입력해야 합니다.")

    resolved = _read_database_path(db_path)
    with closing(sqlite3.connect(resolved)) as connection, connection:
        rows = _company_rows(connection)

    grouped: dict[str, dict[str, Any]] = {}
    for row in rows:
        company = grouped.setdefault(
            row["company_id"],
            {
                "company_id": row["company_id"],
                "legal_name": row["legal_name"],
                "normalized_name": row["normalized_name"],
                "industry": row["industry"],
                "account_status": row["account_status"],
                "aliases": [],
            },
        )
        if row["alias"] is not None:
            company["aliases"].append(
                (row["alias"], row["normalized_alias"])
            )

    matches: list[CompanyMatch] = []
    for company in grouped.values():
        match_type: str | None = None
        matched_value = company["legal_name"]

        if normalized_query == company["normalized_name"]:
            match_type = "exact_legal_name"
        else:
            exact_alias = next(
                (
                    alias
                    for alias, normalized_alias in company["aliases"]
                    if normalized_query == normalized_alias
                ),
                None,
            )
            if exact_alias is not None:
                match_type = "exact_alias"
                matched_value = exact_alias

        if match_type is None and len(normalized_query) >= 2:
            partial_value = next(
                (
                    value
                    for value, normalized_value in [
                        (company["legal_name"], company["normalized_name"]),
                        *company["aliases"],
                    ]
                    if normalized_query in normalized_value
                ),
                None,
            )
            if partial_value is not None:
                match_type = "partial"
                matched_value = partial_value

        if match_type is not None:
            matches.append(
                CompanyMatch(
                    company_id=company["company_id"],
                    legal_name=company["legal_name"],
                    aliases=[alias for alias, _ in company["aliases"]],
                    industry=company["industry"],
                    account_status=company["account_status"],
                    match_type=match_type,
                    matched_value=matched_value,
                )
            )

    matches.sort(key=lambda item: item.company_id)
    if not matches:
        status = "not_found"
        message = "일치하는 고객사를 찾지 못했습니다. 새 고객사 생성은 별도 승인이 필요합니다."
    elif len(matches) == 1:
        status = "found"
        message = "고객사 1건을 찾았습니다."
    else:
        status = "ambiguous"
        message = "여러 고객사가 일치합니다. 법인명이나 담당자를 추가로 확인해야 합니다."

    return FindCompanyResult(
        status=status,
        query=cleaned_query,
        normalized_query=normalized_query,
        matches=matches,
        message=message,
    )


def search_contacts(
    company_id: str,
    query: str,
    db_path: Path | str | None = None,
) -> FindContactResult:
    """Find contacts in one account without selecting among multiple people."""

    cleaned_company_id = company_id.strip()
    cleaned_query = query.strip()
    normalized_query = normalize_company_name(cleaned_query)
    if not cleaned_company_id:
        raise ValueError("고객사 ID를 한 글자 이상 입력해야 합니다.")
    if not normalized_query:
        raise ValueError("담당자 이름을 한 글자 이상 입력해야 합니다.")

    resolved = _read_database_path(db_path)
    with closing(sqlite3.connect(resolved)) as connection, connection:
        connection.row_factory = sqlite3.Row
        rows = connection.execute(
            """
            SELECT contact_id, company_id, full_name, normalized_name, title,
                   department, contact_status
            FROM contacts
            WHERE company_id = ?
            ORDER BY contact_id
            """,
            (cleaned_company_id,),
        ).fetchall()

    matches = [
        ContactMatch(
            contact_id=row["contact_id"], company_id=row["company_id"],
            full_name=row["full_name"], title=row["title"],
            department=row["department"], contact_status=row["contact_status"],
            match_type=("exact_name" if normalized_query == row["normalized_name"] else "partial"),
        )
        for row in rows
        if normalized_query == row["normalized_name"]
        or (len(normalized_query) >= 2 and normalized_query in row["normalized_name"])
    ]
    if not matches:
        status, message = "not_found", "일치하는 담당자를 찾지 못했습니다. 새 담당자 생성은 별도 승인이 필요합니다."
    elif len(matches) == 1:
        status, message = "found", "담당자 1건을 찾았습니다."
    else:
        status, message = "ambiguous", "여러 담당자가 일치합니다. 이름을 더 확인해야 합니다."
    return FindContactResult(
        status=status, company_id=cleaned_company_id, query=cleaned_query,
        matches=matches, message=message,
    )


def search_open_opportunities(
    company_id: str,
    db_path: Path | str | None = None,
) -> FindOpenOpportunityResult:
    """Return all open opportunities for one account; closed records stay hidden."""

    cleaned_company_id = company_id.strip()
    if not cleaned_company_id:
        raise ValueError("고객사 ID를 한 글자 이상 입력해야 합니다.")
    resolved = _read_database_path(db_path)
    with closing(sqlite3.connect(resolved)) as connection, connection:
        connection.row_factory = sqlite3.Row
        rows = connection.execute(
            """
            SELECT opportunity_id, company_id, opportunity_name, stage,
                   estimated_amount_krw, expected_close_date, budget_status,
                   pilot_scope, pilot_start_date, final_decision_maker_status
            FROM opportunities
            WHERE company_id = ? AND opportunity_status = 'open'
            ORDER BY opportunity_id
            """,
            (cleaned_company_id,),
        ).fetchall()
    opportunities = [OpenOpportunity(**dict(row)) for row in rows]
    if opportunities:
        status, message = "found", f"열린 영업 기회 {len(opportunities)}건을 찾았습니다."
    else:
        status, message = "not_found", "열린 영업 기회를 찾지 못했습니다. 새 영업 기회 생성은 별도 승인이 필요합니다."
    return FindOpenOpportunityResult(
        status=status, company_id=cleaned_company_id,
        opportunities=opportunities, message=message,
    )
