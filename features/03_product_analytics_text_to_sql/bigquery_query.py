"""Validate and run a single read-only query against the public GA4 sample."""

from datetime import date
from decimal import Decimal
import os

import google.auth
from google.api_core.exceptions import BadRequest, Forbidden, GoogleAPIError, NotFound
from google.auth.exceptions import DefaultCredentialsError, GoogleAuthError
from google.cloud import bigquery
from sqlglot import exp, parse
from sqlglot.errors import SqlglotError
from sqlglot.optimizer.scope import traverse_scope

SOURCE = ("bigquery-public-data", "ga4_obfuscated_sample_ecommerce", "events_*")
MAX_BYTES = 1024 ** 3
MAX_ROWS = 100


def validate(sql: str) -> None:
    try:
        statements = parse(sql, read="bigquery")
    except SqlglotError as exc:
        raise ValueError("GoogleSQL 초안을 읽을 수 없어요. 쿼리를 다시 생성해 주세요.") from exc
    if len(statements) != 1 or not isinstance(statements[0], exp.Select):
        raise ValueError("읽기 전용 SELECT 한 문장만 실행할 수 있어요.")
    statement = statements[0]
    if statement.find(exp.Into, exp.Anonymous, exp.Command):
        raise ValueError("이 실습에서 지원하지 않는 쿼리 구문이 있어요.")

    tables = {
        (source.catalog, source.db, source.name)
        for scope in traverse_scope(statement)
        for _, source in scope.selected_sources.values()
        if isinstance(source, exp.Table)
    }
    if tables != {SOURCE}:
        raise ValueError("이 화면에서는 지정된 GA4 샘플 이벤트 테이블만 조회할 수 있어요.")

    date_filter = any(
        col.name.lower() == "_table_suffix"
        for where in statement.find_all(exp.Where)
        for col in where.find_all(exp.Column)
    )
    if not date_filter:
        raise ValueError("조회할 날짜를 지정한 뒤 SQL 초안을 다시 만들어 주세요.")

    protected = {"user_pseudo_id", "user_id", "ga_session_id", "event_params", "items"}
    for select in statement.find_all(exp.Select):
        for projection in select.expressions:
            for star in projection.find_all(exp.Star):
                if not isinstance(star.parent, exp.Count):
                    raise ValueError("결과로 보여줄 컬럼이나 집계를 지정해 주세요.")
            for column in projection.find_all(exp.Column):
                if column.name.lower() in protected and not column.find_ancestor(exp.AggFunc):
                    raise ValueError("원본 식별자나 중첩 레코드 대신 집계 결과를 요청해 주세요.")


def query_bigquery(sql: str) -> dict:
    validate(sql)
    try:
        credentials, default_project = google.auth.default()
    except DefaultCredentialsError as exc:
        raise RuntimeError(
            "BigQuery 앱 인증이 필요해요. PowerShell에서 gcloud auth application-default login을 실행해 주세요."
        ) from exc
    project = os.getenv("GOOGLE_CLOUD_PROJECT") or default_project
    if not project:
        raise RuntimeError("BigQuery 쿼리를 실행할 Google Cloud 프로젝트를 설정해 주세요.")

    client = bigquery.Client(project=project, credentials=credentials, location="US")
    try:
        estimate = client.query(
            sql, job_config=bigquery.QueryJobConfig(dry_run=True, use_query_cache=False), timeout=15,
        )
        if estimate.statement_type != "SELECT" or estimate.total_bytes_processed is None:
            raise ValueError("BigQuery에서 읽기 전용 조회와 예상 처리량을 확인할 수 없어요.")
        if estimate.total_bytes_processed > MAX_BYTES:
            raise ValueError("예상 처리량이 1 GiB를 넘어요. 기간을 좁혀 다시 요청해 주세요.")
        job = client.query(
            sql, job_config=bigquery.QueryJobConfig(maximum_bytes_billed=MAX_BYTES), timeout=15,
        )
        page = job.result(max_results=MAX_ROWS, timeout=40, job_retry=None)
        columns = [field.name for field in page.schema]
        rows = [
            [str(value) if isinstance(value, (date, Decimal)) else value for value in row]
            for row in page
        ]
    except BadRequest as exc:
        raise ValueError("BigQuery가 쿼리를 검증하지 못했어요. 날짜, 컬럼과 SQL 문법을 확인해 주세요.") from exc
    except (Forbidden, NotFound, GoogleAuthError) as exc:
        raise RuntimeError("BigQuery 프로젝트 ID, 로그인, 쿼리 실행 권한을 확인해 주세요.") from exc
    except (GoogleAPIError, TimeoutError) as exc:
        raise RuntimeError("BigQuery 응답을 가져오지 못했어요. 잠시 후 다시 시도해 주세요.") from exc
    return {
        "columns": columns, "rows": rows, "total_rows": page.total_rows,
        "bytes_processed": job.total_bytes_processed, "source": "BigQuery · GA4 공개 샘플",
    }
