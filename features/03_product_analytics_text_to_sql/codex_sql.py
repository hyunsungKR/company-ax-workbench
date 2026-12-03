"""Ask the locally signed-in Codex CLI for one read-only GoogleSQL draft."""

import json
import os
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory

from langchain_core.prompts import PromptTemplate

MODEL = "gpt-5.6-luna"
TABLE = "bigquery-public-data.ga4_obfuscated_sample_ecommerce.events_*"
SCHEMA = {
    "type": "object",
    "properties": {"sql": {"type": "string"}, "explanation": {"type": "string"}},
    "required": ["sql", "explanation"],
    "additionalProperties": False,
}
PROMPT = PromptTemplate.from_template("""GoogleSQL 초안을 한 개만 작성하세요. 도구, 파일, 셸, 웹, 쿼리 실행은 사용하지 마세요.
조회 대상: `{table}`만 사용합니다.
필드: event_name은 이벤트 종류, user_pseudo_id는 가명 사용자 ID, _TABLE_SUFFIX는 YYYYMMDD 형식의 일별 테이블 날짜입니다.
집계: {period_start}부터 {period_end}까지 양끝 포함. purchase 이벤트만 세며 빈 ID와 NULL ID는 빼고 구매자 ID 중복을 제거하세요.
출력: 집계 열 하나 unique_buyer_ids를 반환하는 읽기 전용 SELECT. _TABLE_SUFFIX는 YYYYMMDD 문자열로 제한하세요.
요청: {request}
SQL과 짧은 한국어 집계 설명만 응답 스키마에 맞춰 주세요.""")


def codex_executable() -> str:
    exe = shutil.which("codex.exe") or shutil.which("codex")
    if exe:
        return exe
    if os.name == "nt":
        result = subprocess.run(
            [
                "powershell.exe", "-NoProfile", "-NonInteractive", "-Command",
                "(Get-AppxPackage -Name OpenAI.Codex | Select-Object -First 1).InstallLocation",
            ],
            capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=10,
        )
        if result.returncode == 0 and result.stdout.strip():
            candidate = Path(result.stdout.strip()) / "app" / "resources" / "codex.exe"
            if candidate.is_file():
                return str(candidate)
    raise RuntimeError("Codex CLI를 찾지 못했어요. Codex 앱이나 CLI 설치를 확인해 주세요.")


def generate_sql(request: str, period_start: str, period_end: str) -> dict:
    exe = codex_executable()
    env = {key: value for key, value in os.environ.items()
           if key.upper() not in {"OPENAI_API_KEY", "CODEX_API_KEY"}}
    auth = subprocess.run([exe, "login", "status"], env=env, capture_output=True,
                          text=True, encoding="utf-8", errors="replace", timeout=10)
    if auth.returncode or "logged in using chatgpt" not in (auth.stdout + auth.stderr).lower():
        raise RuntimeError("Codex CLI에서 ChatGPT 로그인 상태를 확인해 주세요.")

    prompt = PROMPT.format(table=TABLE, request=request, period_start=period_start, period_end=period_end)
    with TemporaryDirectory(prefix="ga4-codex-draft-") as directory:
        scratch = Path(directory)
        schema = scratch / "schema.json"
        final = scratch / "output.json"
        schema.write_text(json.dumps(SCHEMA), encoding="utf-8")
        result = subprocess.run(
            [
                exe, "exec", "--ignore-user-config", "--ephemeral", "--sandbox", "read-only",
                "--skip-git-repo-check", "--json", "--output-schema", str(schema), "-o", str(final),
                "-m", MODEL, "-c", 'model_reasoning_effort="low"', "-",
            ],
            input=prompt, cwd=scratch, env=env, capture_output=True, text=True,
            encoding="utf-8", errors="replace", timeout=90,
        )
        if result.returncode or not final.is_file():
            raise RuntimeError("Codex가 SQL 초안을 반환하지 않았어요. Codex 앱의 사용량과 로그인 상태를 확인한 뒤 다시 시도해 주세요.")
        for line in result.stdout.splitlines():
            if not line.startswith("{"):
                continue
            event = json.loads(line)
            if event.get("type") == "item.completed" and event.get("item", {}).get("type") in {
                "command_execution", "mcp_tool_call", "web_search", "file_change",
            }:
                raise RuntimeError("SQL 작성 외의 작업이 보고되어 초안 표시를 보류했어요.")
        draft = json.loads(final.read_text(encoding="utf-8-sig"))

    sql = draft.get("sql", "").strip()
    explanation = draft.get("explanation", "").strip()
    if not sql or not explanation or len(sql) > 6000 or len(explanation) > 1500:
        raise RuntimeError("Codex가 반환한 초안 형식을 확인할 수 없어요.")
    return {"sql": sql, "explanation": explanation}
